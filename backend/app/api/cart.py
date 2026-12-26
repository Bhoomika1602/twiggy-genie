
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.core.guardrails import check_diet_and_allergens
from app.database import get_db
from app.models import Cart, CartItem, Dish, User
from app.schemas.cart import (
    AddCartItemRequest,
    UpdateCartItemRequest,
    CartItemResponse,
    CartResponse,
)

router = APIRouter(prefix="/api/cart", tags=["Cart"])


def get_or_create_cart(db: Session, user: User) -> Cart:
    cart = db.scalar(
        select(Cart).where(Cart.user_id == user.id)
    )

    if cart is None:
        cart = Cart(
            id=str(uuid.uuid4()),
            user_id=user.id,
        )
        db.add(cart)
        db.commit()
        db.refresh(cart)

    return cart


def build_cart_response(db: Session, cart: Cart) -> CartResponse:
    cart_items = db.scalars(
        select(CartItem).where(CartItem.cart_id == cart.id)
    ).all()

    response_items = []
    subtotal = 0
    item_count = 0

    for item in cart_items:
        dish = db.get(Dish, item.dish_id)

        if dish is None:
            continue

        total_price = dish.price * item.quantity
        subtotal += total_price
        item_count += item.quantity

        response_items.append(
            CartItemResponse(
                id=item.id,
                dish_id=dish.id,
                quantity=item.quantity,
                dish_name=dish.name,
                unit_price=dish.price,
                total_price=total_price,
            )
        )

    return CartResponse(
        items=response_items,
        subtotal=subtotal,
        item_count=item_count,
    )


@router.post("/items", response_model=CartResponse,
             status_code=status.HTTP_200_OK)
def add_cart_item(
    request: AddCartItemRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    dish = db.get(Dish, request.dish_id)

    if dish is None:
        raise HTTPException(status_code=404, detail="Dish not found")

    check_diet_and_allergens(dish, current_user)

    cart = get_or_create_cart(db, current_user)
    existing_restaurant_ids = db.scalars(
        select(Dish.restaurant_id)
        .join(CartItem, CartItem.dish_id == Dish.id)
        .where(CartItem.cart_id == cart.id)
        .distinct()
    ).all()

    if len(existing_restaurant_ids) > 1:
        raise HTTPException(
            status_code=400,
            detail="Your cart contains dishes from multiple restaurants. "
                    "Remove items until only one restaurant remains."
        )

    if existing_restaurant_ids and dish.restaurant_id != existing_restaurant_ids[0]:
        raise HTTPException(
            status_code=400,
            detail="Your cart can contain dishes from only one restaurant. "
                    "Remove the existing items before switching restaurants."
        )

    item = db.scalar(
        select(CartItem).where(
            CartItem.cart_id == cart.id,
            CartItem.dish_id == dish.id,
        )
    )

    if item:
        item.quantity += request.quantity
        if item.quantity > 50:
            raise HTTPException(
                status_code=400,
                detail="Maximum quantity per dish is 50",
            )
    else:
        item = CartItem(
            id=str(uuid.uuid4()),
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=request.quantity,
        )
        db.add(item)

    db.commit()

    return build_cart_response(db, cart)


@router.get("", response_model=CartResponse)
def view_cart(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cart = get_or_create_cart(db, current_user)
    return build_cart_response(db, cart)


@router.patch("/items/{item_id}", response_model=CartResponse)
def update_cart_item(
    item_id: str,
    request: UpdateCartItemRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cart = get_or_create_cart(db, current_user)

    item = db.scalar(
        select(CartItem).where(
            CartItem.id == item_id,
            CartItem.cart_id == cart.id,
        )
    )

    if item is None:
        raise HTTPException(status_code=404, detail="Cart item not found")

    item.quantity = request.quantity
    db.commit()

    return build_cart_response(db, cart)


@router.delete("/items/{item_id}", response_model=CartResponse)
def remove_cart_item(
    item_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cart = get_or_create_cart(db, current_user)

    item = db.scalar(
        select(CartItem).where(
            CartItem.id == item_id,
            CartItem.cart_id == cart.id,
        )
    )

    if item is None:
        raise HTTPException(status_code=404, detail="Cart item not found")

    db.delete(item)
    db.commit()

    return build_cart_response(db, cart)
