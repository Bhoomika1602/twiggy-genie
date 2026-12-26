
import uuid

from app.models import Cart, CartItem, Dish, Restaurant, User


def create_test_dish(test_db, price=200):
    """Create a restaurant and dish for cart tests."""
    with test_db() as db:
        restaurant = Restaurant(
            id="R_CART_TEST",
            name="Cart Test Restaurant",
            city="Bengaluru",
            cuisine="Indian",
            description="Test restaurant",
            lat=12.9716,
            lng=77.5946,
            rating=4.5,
            open_hours="09:00-23:00",
            is_open=True,
            price_band=2,
        )
        db.add(restaurant)

        dish = Dish(
            id="D_CART_TEST",
            restaurant_id="R_CART_TEST",
            name="Test Paneer Dish",
            veg_type="veg",
            jain_friendly=True,
            spice_level=2,
            allergens=[],
            price=price,
            prep_minutes=20,
            rating=4.5,
        )
        db.add(dish)
        db.commit()


def test_add_item_to_cart(client, test_db):
    create_test_dish(test_db)

    response = client.post(
        "/api/cart/items",
        json={"dish_id": "D_CART_TEST", "quantity": 2},
    )

    assert response.status_code == 200
    data = response.json()

    assert data["item_count"] == 2
    assert data["subtotal"] == 400
    assert len(data["items"]) == 1
    assert data["items"][0]["quantity"] == 2


def test_adding_same_dish_increments_quantity(client, test_db):
    create_test_dish(test_db)

    for _ in range(2):
        response = client.post(
            "/api/cart/items",
            json={"dish_id": "D_CART_TEST", "quantity": 2},
        )

    assert response.status_code == 200
    assert response.json()["items"][0]["quantity"] == 4
    assert response.json()["subtotal"] == 800


def test_view_empty_cart(client):
    response = client.get("/api/cart")

    assert response.status_code == 200
    assert response.json()["items"] == []
    assert response.json()["subtotal"] == 0
    assert response.json()["item_count"] == 0


def test_update_cart_item_quantity(client, test_db):
    create_test_dish(test_db)

    added = client.post(
        "/api/cart/items",
        json={"dish_id": "D_CART_TEST", "quantity": 2},
    )
    item_id = added.json()["items"][0]["id"]

    response = client.patch(
        f"/api/cart/items/{item_id}",
        json={"quantity": 5},
    )

    assert response.status_code == 200
    assert response.json()["items"][0]["quantity"] == 5
    assert response.json()["subtotal"] == 1000


def test_remove_cart_item(client, test_db):
    create_test_dish(test_db)

    added = client.post(
        "/api/cart/items",
        json={"dish_id": "D_CART_TEST", "quantity": 2},
    )
    item_id = added.json()["items"][0]["id"]

    response = client.delete(f"/api/cart/items/{item_id}")

    assert response.status_code == 200
    assert response.json()["items"] == []
    assert response.json()["subtotal"] == 0


def test_add_item_rejects_quantity_over_50(client, test_db):
    create_test_dish(test_db)

    response = client.post(
        "/api/cart/items",
        json={"dish_id": "D_CART_TEST", "quantity": 51},
    )

    assert response.status_code == 422


def test_update_item_rejects_zero_quantity(client, test_db):
    create_test_dish(test_db)

    added = client.post(
        "/api/cart/items",
        json={"dish_id": "D_CART_TEST", "quantity": 2},
    )
    item_id = added.json()["items"][0]["id"]

    response = client.patch(
        f"/api/cart/items/{item_id}",
        json={"quantity": 0},
    )

    assert response.status_code == 422


def test_cart_rejects_quantity_over_50_after_increment(client, test_db):
    create_test_dish(test_db)

    client.post(
        "/api/cart/items",
        json={"dish_id": "D_CART_TEST", "quantity": 50},
    )

    response = client.post(
        "/api/cart/items",
        json={"dish_id": "D_CART_TEST", "quantity": 1},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Maximum quantity per dish is 50"


def test_add_item_rejects_unknown_dish(client):
    response = client.post(
        "/api/cart/items",
        json={"dish_id": "D_UNKNOWN", "quantity": 1},
    )

    assert response.status_code == 404


def test_user_cannot_access_another_users_cart_item(client, test_db):
    create_test_dish(test_db)

    with test_db() as db:
        owner = User(
            diet="veg",
            allergens=[],
            city="Bengaluru",
            budget=None,
        )
        db.add(owner)
        db.flush()

        other_cart = Cart(
            id=str(uuid.uuid4()),
            user_id=owner.id,
        )
        db.add(other_cart)
        db.flush()

        other_item = CartItem(
            id=str(uuid.uuid4()),
            cart_id=other_cart.id,
            dish_id="D_CART_TEST",
            quantity=2,
        )
        db.add(other_item)
        db.commit()

        other_item_id = other_item.id

    response = client.patch(
        f"/api/cart/items/{other_item_id}",
        json={"quantity": 5},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Cart item not found"


def test_user_cannot_delete_another_users_cart_item(client, test_db):
    create_test_dish(test_db)

    with test_db() as db:
        owner = User(
            diet="veg",
            allergens=[],
            city="Bengaluru",
            budget=None,
        )
        db.add(owner)
        db.flush()

        other_cart = Cart(
            id=str(uuid.uuid4()),
            user_id=owner.id,
        )
        db.add(other_cart)
        db.flush()

        other_item = CartItem(
            id=str(uuid.uuid4()),
            cart_id=other_cart.id,
            dish_id="D_CART_TEST",
            quantity=2,
        )
        db.add(other_item)
        db.commit()

        other_item_id = other_item.id

    response = client.delete(
        f"/api/cart/items/{other_item_id}"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Cart item not found"

def test_add_item_rejects_user_allergen(client, test_db):
    create_test_dish(test_db)

    with test_db() as db:
        user = db.query(User).first()
        user.allergens = ["peanuts"]

        dish = db.get(Dish, "D_CART_TEST")
        dish.allergens = ["Peanuts"]
        db.commit()

    response = client.post(
        "/api/cart/items",
        json={"dish_id": "D_CART_TEST", "quantity": 1},
    )

    assert response.status_code == 400
    assert "allergen" in response.json()["detail"].lower()


def test_add_item_rejects_nonvegetarian_dish(client, test_db):
    create_test_dish(test_db)

    with test_db() as db:
        dish = db.get(Dish, "D_CART_TEST")
        dish.veg_type = "nonveg"
        db.commit()

    response = client.post(
        "/api/cart/items",
        json={"dish_id": "D_CART_TEST", "quantity": 1},
    )

    assert response.status_code == 400
    assert "vegetarian" in response.json()["detail"].lower()
