from fastapi import HTTPException

from app.models import Dish, User


def check_diet_and_allergens(dish: Dish, user: User):
    diet = user.diet.lower()

    if diet == "veg" and dish.veg_type != "veg":
        raise HTTPException(
            status_code=400,
            detail=f"{dish.name} does not meet your vegetarian preference",
        )

    if diet == "jain" and (
        dish.veg_type != "veg" or not dish.jain_friendly
    ):
        raise HTTPException(
            status_code=400,
            detail=f"{dish.name} is not Jain-friendly",
        )

    if diet == "eggetarian" and dish.veg_type == "nonveg":
        raise HTTPException(
            status_code=400,
            detail=f"{dish.name} does not meet your eggetarian preference",
        )

    user_allergens = {
        a.strip().casefold() for a in (user.allergens or [])
    }
    dish_allergens = {
        a.strip().casefold() for a in (dish.allergens or [])
    }

    conflicts = user_allergens.intersection(dish_allergens)

    if conflicts:
        raise HTTPException(
            status_code=400,
            detail=f"{dish.name} contains your allergen(s): "
                   f"{', '.join(sorted(conflicts))}",
        )
