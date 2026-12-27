import math

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, exists
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database import get_db
from app.models import Restaurant, Dish, User
from app.schemas.restaurant import RestaurantResponse
from app.schemas.dish import DishResponse

router = APIRouter(prefix="/api/restaurants", tags=["Restaurants"])


def calculate_travel_minutes(
    restaurant_lat: float,
    restaurant_lng: float,
    delivery_lat: float,
    delivery_lng: float,
) -> int:
    radius = 6371

    lat1, lng1, lat2, lng2 = map(
        math.radians,
        [restaurant_lat, restaurant_lng, delivery_lat, delivery_lng],
    )

    dlat = lat2 - lat1
    dlng = lng2 - lng1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2)
        * math.sin(dlng / 2) ** 2
    )

    distance = 2 * radius * math.asin(math.sqrt(a))

    return math.ceil((distance / 25) * 60)


@router.get("", response_model=list[RestaurantResponse])
def search_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    q: str | None = None,
    min_rating: float | None = Query(default=None, ge=0, le=5),
    is_open: bool | None = True,
    veg_only: bool = False,
    max_price: int | None = Query(default=None, ge=1),
    max_eta: int | None = Query(default=None, ge=1),
    delivery_lat: float | None = Query(default=None, ge=-90, le=90),
    delivery_lng: float | None = Query(default=None, ge=-180, le=180),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if (delivery_lat is None) != (delivery_lng is None):
        raise HTTPException(
            status_code=400,
            detail="Delivery latitude and longitude must be supplied together.",
        )

    if max_eta is not None:
        if delivery_lat is None:
            delivery_lat = current_user.address_lat
            delivery_lng = current_user.address_lng

        if delivery_lat is None or delivery_lng is None:
            raise HTTPException(
                status_code=400,
                detail="Save your delivery location in your profile to filter by ETA.",
            )

    statement = select(Restaurant)

    if city:
        statement = statement.where(Restaurant.city.ilike(f"%{city}%"))

    if cuisine:
        statement = statement.where(
            Restaurant.cuisine.ilike(f"%{cuisine}%")
        )

    if q:
        statement = statement.where(Restaurant.name.ilike(f"%{q}%"))

    if min_rating is not None:
        statement = statement.where(Restaurant.rating >= min_rating)

    if is_open is not None:
        statement = statement.where(Restaurant.is_open == is_open)

    # A matching dish must satisfy both vegetarian and price filters.
    
    # Apply the authenticated user's dietary and allergen restrictions.
    restaurants = db.scalars(
        statement.order_by(Restaurant.rating.desc())
    ).all()

    restaurant_ids = [r.id for r in restaurants]
    dishes = db.scalars(
        select(Dish).where(Dish.restaurant_id.in_(restaurant_ids))
    ).all() if restaurant_ids else []

    diet = (current_user.diet or "").strip().lower()
    user_allergens = {
        str(a).strip().casefold()
        for a in (current_user.allergens or [])
    }

    eligible_dishes = {}

    for dish in dishes:
        veg_type = (dish.veg_type or "").strip().lower()

        if diet == "veg" and veg_type != "veg":
            continue

        if diet == "jain" and (
            veg_type != "veg" or not dish.jain_friendly
        ):
            continue

        if diet == "eggetarian" and veg_type == "nonveg":
            continue

        if veg_only and veg_type != "veg":
            continue

        if max_price is not None and dish.price > max_price:
            continue

        dish_allergens = {
            str(a).strip().casefold()
            for a in (dish.allergens or [])
        }

        if user_allergens.intersection(dish_allergens):
            continue

        eligible_dishes.setdefault(dish.restaurant_id, []).append(dish)

    restaurants = [
        restaurant
        for restaurant in restaurants
        if eligible_dishes.get(restaurant.id)
    ]

    # ETA = fastest eligible dish preparation time + travel time.
    if max_eta is not None:
        matching_restaurants = []

        for restaurant in restaurants:
            prep_time = min(
                dish.prep_minutes
                for dish in eligible_dishes[restaurant.id]
            )

            travel_time = calculate_travel_minutes(
                restaurant.lat,
                restaurant.lng,
                delivery_lat,
                delivery_lng,
            )

            restaurant.travel_minutes = travel_time

            if prep_time + travel_time <= max_eta:
                matching_restaurants.append(restaurant)

        restaurants = matching_restaurants

    return restaurants[:limit]


@router.get("/{restaurant_id}/menu", response_model=list[DishResponse])
def get_restaurant_menu(
    restaurant_id: str,
    db: Session = Depends(get_db),
):
    restaurant = db.get(Restaurant, restaurant_id)

    if restaurant is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found",
        )

    statement = (
        select(Dish)
        .where(Dish.restaurant_id == restaurant_id)
        .order_by(Dish.id)
    )

    return db.scalars(statement).all()