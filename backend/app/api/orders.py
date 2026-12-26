
import math
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.core.guardrails import check_diet_and_allergens
from app.database import get_db
from app.models import (
    Cart,
    CartItem,
    Dish,
    Restaurant,
    OrderConfirmation,
    User,
)
from app.schemas.order import (
    OrderPreviewRequest,
    OrderPreviewResponse,
)

from app.models import Order, OrderItem
from app.schemas.order import PlaceOrderRequest, OrderResponse
router = APIRouter(prefix="/api/orders", tags=["Orders"])

DELIVERY_FEE = 40
CONFIRMATION_EXPIRY_MINUTES = 10


def calculate_distance_km(lat1, lng1, lat2, lng2):
    """Calculate distance between two coordinates using Haversine formula."""
    radius = 6371

    lat1, lng1, lat2, lng2 = map(
        math.radians, [lat1, lng1, lat2, lng2]
    )

    dlat = lat2 - lat1
    dlng = lng2 - lng1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2)
        * math.sin(dlng / 2) ** 2
    )

    return 2 * radius * math.asin(math.sqrt(a))


@router.post("/preview", response_model=OrderPreviewResponse)
def preview_order(
    request: OrderPreviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Use the saved delivery location when the agent does not supply one.
    supplied_values = [
        request.delivery_address,
        request.delivery_lat,
        request.delivery_lng,
    ]

    if all(value is None for value in supplied_values):
        delivery_address = current_user.address
        delivery_lat = current_user.address_lat
        delivery_lng = current_user.address_lng
    elif all(value is not None for value in supplied_values):
        delivery_address = request.delivery_address.strip()
        delivery_lat = request.delivery_lat
        delivery_lng = request.delivery_lng
    else:
        raise HTTPException(
            status_code=400,
            detail="Delivery address, latitude and longitude must be supplied together.",
        )

    if not delivery_address or delivery_lat is None or delivery_lng is None:
        raise HTTPException(
            status_code=400,
            detail="Please save your delivery address and select its location on the map in your profile before checkout.",
        )

    cart = db.scalar(
        select(Cart).where(Cart.user_id == current_user.id)
    )

    if cart is None:
        raise HTTPException(status_code=400, detail="Your cart is empty")

    cart_items = db.scalars(
        select(CartItem).where(CartItem.cart_id == cart.id)
    ).all()

    if not cart_items:
        raise HTTPException(status_code=400, detail="Your cart is empty")

    dishes = []
    for item in cart_items:
        dish = db.get(Dish, item.dish_id)
        if dish is None:
            raise HTTPException(
                status_code=400,
                detail=f"Dish {item.dish_id} is no longer available",
            )
        check_diet_and_allergens(dish, current_user)
        dishes.append((item, dish))

    restaurant_ids = {dish.restaurant_id for _, dish in dishes}

    if len(restaurant_ids) != 1:
        raise HTTPException(
            status_code=400,
            detail="Your cart contains dishes from multiple restaurants. "
                   "Please order from one restaurant at a time.",
        )

    restaurant_id = next(iter(restaurant_ids))
    restaurant = db.get(Restaurant, restaurant_id)

    if restaurant is None:
        raise HTTPException(status_code=404, detail="Restaurant not found")

    if not restaurant.is_open:
        raise HTTPException(
            status_code=400,
            detail="This restaurant is currently closed and cannot accept orders",
        )

    subtotal = sum(
        dish.price * item.quantity for item, dish in dishes
    )
    total = subtotal + DELIVERY_FEE

    if current_user.budget is not None and total > current_user.budget:
        raise HTTPException(
            status_code=400,
            detail=f"Order total ₹{total} exceeds your budget "
                   f"of ₹{current_user.budget}",
        )

    distance_km = calculate_distance_km(
        restaurant.lat,
        restaurant.lng,
        delivery_lat,
        delivery_lng,
    )

    travel_minutes = math.ceil((distance_km / 25) * 60)
    prep_minutes = max(dish.prep_minutes for _, dish in dishes)
    eta_minutes = prep_minutes + travel_minutes

    items_response = []
    snapshot_items = []

    for item, dish in dishes:
        line_total = dish.price * item.quantity

        items_response.append({
            "dish_id": dish.id,
            "dish_name": dish.name,
            "quantity": item.quantity,
            "unit_price": dish.price,
            "total_price": line_total,
        })

        snapshot_items.append({
            "cart_item_id": item.id,
            "dish_id": dish.id,
            "quantity": item.quantity,
            "unit_price": dish.price,
        })

    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(
        minutes=CONFIRMATION_EXPIRY_MINUTES
    )

    confirmation_id = str(uuid.uuid4())

    snapshot = {
        "restaurant_id": restaurant.id,
        "items": snapshot_items,
        "subtotal": subtotal,
        "delivery_fee": DELIVERY_FEE,
        "total": total,
        "delivery_address": delivery_address,
        "delivery_lat": delivery_lat,
        "delivery_lng": delivery_lng,
        "eta_minutes": eta_minutes,
    }

    confirmation = OrderConfirmation(
        id=confirmation_id,
        user_id=current_user.id,
        cart_id=cart.id,
        cart_snapshot=snapshot,
        expires_at=expires_at,
    )

    db.add(confirmation)
    db.commit()

    return OrderPreviewResponse(
        confirmation_id=confirmation_id,
        restaurant_name=restaurant.name,
        items=items_response,
        subtotal=subtotal,
        delivery_fee=DELIVERY_FEE,
        total=total,
        eta_minutes=eta_minutes,
        requires_confirmation=total > 2000,
        expires_at=expires_at.isoformat(),
    )


@router.post("/place", response_model=OrderResponse)
def place_order(
    request: PlaceOrderRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Lock the confirmation row to prevent simultaneous reuse.
    confirmation = db.scalar(
        select(OrderConfirmation)
        .where(OrderConfirmation.id == request.confirmation_id)
        .with_for_update()
    )

    if confirmation is None or confirmation.user_id != current_user.id:
        raise HTTPException(
            status_code=404,
            detail="Confirmation not found",
        )

    if confirmation.used_at is not None:
        raise HTTPException(
            status_code=409,
            detail="This confirmation has already been used",
        )

    now = datetime.now(timezone.utc)

    expires_at = confirmation.expires_at

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at <= now:
        raise HTTPException(
            status_code=409,
            detail="Confirmation has expired. Please preview your order again.",
        )

    if not request.confirmed:
        raise HTTPException(
            status_code=400,
            detail="Explicit order confirmation is required",
        )

    snapshot = confirmation.cart_snapshot

    if (
        snapshot["total"] > 2000
        and not request.high_value_confirmed
    ):
        raise HTTPException(
            status_code=400,
            detail="This order exceeds ₹2,000. Additional confirmation is required.",
        )

    # Verify that the original cart still exists and belongs to this user.
    cart = db.scalar(
        select(Cart)
        .where(
            Cart.id == confirmation.cart_id,
            Cart.user_id == current_user.id,
        )
        .with_for_update()
    )

    if cart is None:
        raise HTTPException(
            status_code=409,
            detail="Cart no longer exists. Please preview your order again.",
        )

    cart_items = db.scalars(
        select(CartItem)
        .where(CartItem.cart_id == cart.id)
        .order_by(CartItem.dish_id)
        .with_for_update()
    ).all()

    current_snapshot_items = []

    for item in cart_items:
        dish = db.get(Dish, item.dish_id)

        if dish is None:
            raise HTTPException(
                status_code=409,
                detail="A dish in your cart is no longer available.",
            )

        current_snapshot_items.append({
            "cart_item_id": item.id,
            "dish_id": dish.id,
            "quantity": item.quantity,
            "unit_price": dish.price,
        })

    expected_items = sorted(
        snapshot["items"],
        key=lambda item: item["dish_id"],
    )

    actual_items = sorted(
        current_snapshot_items,
        key=lambda item: item["dish_id"],
    )

    if expected_items != actual_items:
        raise HTTPException(
            status_code=409,
            detail="Your cart has changed. Please preview your order again.",
        )

    restaurant = db.get(Restaurant, snapshot["restaurant_id"])

    if restaurant is None or not restaurant.is_open:
        raise HTTPException(
            status_code=400,
            detail="Restaurant is unavailable or closed.",
        )

    # Create the order from the verified snapshot.
    order = Order(
        user_id=current_user.id,
        restaurant_id=restaurant.id,
        status="placed",
        subtotal=snapshot["subtotal"],
        delivery_fee=snapshot["delivery_fee"],
        total=snapshot["total"],
        delivery_address=snapshot["delivery_address"],
        delivery_lat=snapshot["delivery_lat"],
        delivery_lng=snapshot["delivery_lng"],
        eta_minutes=snapshot["eta_minutes"],
    )

    db.add(order)
    db.flush()

    for item in cart_items:
        dish = db.get(Dish, item.dish_id)

        order_item = OrderItem(
            order_id=order.id,
            dish_id=dish.id,
            dish_name=dish.name,
            quantity=item.quantity,
            unit_price=dish.price,
        )
        db.add(order_item)

    # Consume confirmation and clear cart in the same transaction.
    confirmation.used_at = now

    for item in cart_items:
        db.delete(item)

    db.commit()
    db.refresh(order)

    return order

from app.models import Order


@router.get("/{order_id}", response_model=OrderResponse)
def track_order(
    order_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    order = db.scalar(
        select(Order).where(
            Order.id == order_id,
            Order.user_id == current_user.id,
        )
    )

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found",
        )

    return order


@router.post("/{order_id}/cancel", response_model=OrderResponse)
def cancel_order(
    order_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    order = db.scalar(
        select(Order).where(
            Order.id == order_id,
            Order.user_id == current_user.id,
        ).with_for_update()
    )

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found",
        )

    if order.status not in {"placed", "accepted"}:
        raise HTTPException(
            status_code=400,
            detail=f"Order cannot be cancelled. Current status: {order.status}",
        )

    order.status = "cancelled"

    db.commit()
    db.refresh(order)

    return order

from datetime import datetime, timezone

ORDER_STATUSES = [
    "placed",
    "accepted",
    "preparing",
    "out_for_delivery",
    "delivered",
]


@router.post("/{order_id}/simulate-status", response_model=OrderResponse)
def simulate_order_status(
    order_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    order = db.scalar(
        select(Order)
        .where(
            Order.id == order_id,
            Order.user_id == current_user.id,
        )
        .with_for_update()
    )

    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")

    if order.status in {"cancelled", "delivered"}:
        raise HTTPException(
            status_code=400,
            detail=f"Order cannot progress. Current status: {order.status}",
        )

    current_index = ORDER_STATUSES.index(order.status)
    order.status = ORDER_STATUSES[current_index + 1]

    db.commit()
    db.refresh(order)

    return order