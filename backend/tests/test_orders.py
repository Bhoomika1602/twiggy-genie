
import uuid

from app.models import Cart, CartItem, Dish, Restaurant, User, OrderConfirmation, Order


PREVIEW_PAYLOAD = {
    "delivery_address": "MG Road, Bengaluru",
    "delivery_lat": 12.9750,
    "delivery_lng": 77.6060,
}


def test_preview_rejects_empty_cart(client):
    response = client.post(
        "/api/orders/preview",
        json=PREVIEW_PAYLOAD,
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Your cart is empty"


def test_preview_calculates_order_total(client, test_db):
    with test_db() as db:
        user = db.query(User).first()

        restaurant = Restaurant(
            id="R_TEST",
            name="Test Restaurant",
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
            id="D_TEST",
            restaurant_id="R_TEST",
            name="Test Paneer Dish",
            veg_type="veg",
            jain_friendly=True,
            spice_level=2,
            allergens=[],
            price=300,
            prep_minutes=20,
            rating=4.5,
        )
        db.add(dish)

        cart = Cart(
            id=str(uuid.uuid4()),
            user_id=user.id,
        )
        db.add(cart)
        db.flush()

        cart_item = CartItem(
            id=str(uuid.uuid4()),
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=2,
        )
        db.add(cart_item)
        db.commit()

    response = client.post(
        "/api/orders/preview",
        json=PREVIEW_PAYLOAD,
    )
    

    assert response.status_code == 200

    data = response.json()

    assert data["restaurant_name"] == "Test Restaurant"
    assert data["subtotal"] == 600
    assert data["delivery_fee"] == 40
    assert data["total"] == 640
    assert data["requires_confirmation"] is False
    assert data["items"][0]["quantity"] == 2


def test_preview_rejects_nonveg_for_vegetarian_user(client, test_db):
    with test_db() as db:
        user = db.query(User).first()

        restaurant = Restaurant(
            id="R_TEST2",
            name="Nonveg Restaurant",
            city="Bengaluru",
            cuisine="Indian",
            description="Test restaurant",
            lat=12.9716,
            lng=77.5946,
            rating=4.2,
            open_hours="09:00-23:00",
            is_open=True,
            price_band=2,
        )
        db.add(restaurant)

        dish = Dish(
            id="D_TEST2",
            restaurant_id="R_TEST2",
            name="Chicken Curry",
            veg_type="nonveg",
            jain_friendly=False,
            spice_level=3,
            allergens=[],
            price=250,
            prep_minutes=25,
            rating=4.2,
        )
        db.add(dish)

        cart = Cart(id=str(uuid.uuid4()), user_id=user.id)
        db.add(cart)
        db.flush()

        db.add(CartItem(
            id=str(uuid.uuid4()),
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=1,
        ))
        db.commit()

    response = client.post("/api/orders/preview", json=PREVIEW_PAYLOAD)

    assert response.status_code == 400
    assert "vegetarian preference" in response.json()["detail"]


def test_preview_rejects_user_allergen(client, test_db):
    with test_db() as db:
        user = db.query(User).first()
        user.allergens = ["peanuts"]

        restaurant = Restaurant(
            id="R_TEST3",
            name="Allergen Restaurant",
            city="Bengaluru",
            cuisine="Indian",
            description="Test restaurant",
            lat=12.9716,
            lng=77.5946,
            rating=4.2,
            open_hours="09:00-23:00",
            is_open=True,
            price_band=2,
        )
        db.add(restaurant)

        dish = Dish(
            id="D_TEST3",
            restaurant_id="R_TEST3",
            name="Peanut Curry",
            veg_type="veg",
            jain_friendly=True,
            spice_level=2,
            allergens=["Peanuts"],
            price=250,
            prep_minutes=20,
            rating=4.2,
        )
        db.add(dish)

        cart = Cart(id=str(uuid.uuid4()), user_id=user.id)
        db.add(cart)
        db.flush()

        db.add(CartItem(
            id=str(uuid.uuid4()),
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=1,
        ))
        db.commit()

    response = client.post("/api/orders/preview", json=PREVIEW_PAYLOAD)

    assert response.status_code == 400
    assert "allergen" in response.json()["detail"].lower()


def test_preview_rejects_closed_restaurant(client, test_db):
    with test_db() as db:
        user = db.query(User).first()

        restaurant = Restaurant(
            id="R_TEST4",
            name="Closed Restaurant",
            city="Bengaluru",
            cuisine="Indian",
            description="Closed test restaurant",
            lat=12.9716,
            lng=77.5946,
            rating=4.0,
            open_hours="09:00-23:00",
            is_open=False,
            price_band=2,
        )
        db.add(restaurant)

        dish = Dish(
            id="D_TEST4",
            restaurant_id="R_TEST4",
            name="Paneer Curry",
            veg_type="veg",
            jain_friendly=True,
            spice_level=2,
            allergens=[],
            price=250,
            prep_minutes=20,
            rating=4.0,
        )
        db.add(dish)

        cart = Cart(id=str(uuid.uuid4()), user_id=user.id)
        db.add(cart)
        db.flush()

        db.add(CartItem(
            id=str(uuid.uuid4()),
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=1,
        ))
        db.commit()

    response = client.post("/api/orders/preview", json=PREVIEW_PAYLOAD)

    assert response.status_code == 400
    assert "currently closed" in response.json()["detail"]


def test_place_order_requires_explicit_confirmation(client, test_db):
    with test_db() as db:
        user = db.query(User).first()

        restaurant = Restaurant(
            id="R_TEST5",
            name="Confirmation Test Restaurant",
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
            id="D_TEST5",
            restaurant_id="R_TEST5",
            name="Paneer Tikka",
            veg_type="veg",
            jain_friendly=True,
            spice_level=2,
            allergens=[],
            price=300,
            prep_minutes=20,
            rating=4.5,
        )
        db.add(dish)

        cart = Cart(id=str(uuid.uuid4()), user_id=user.id)
        db.add(cart)
        db.flush()

        db.add(CartItem(
            id=str(uuid.uuid4()),
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=1,
        ))
        db.commit()

    preview = client.post(
        "/api/orders/preview",
        json=PREVIEW_PAYLOAD,
    )
    assert preview.status_code == 200

    confirmation_id = preview.json()["confirmation_id"]

    response = client.post(
        "/api/orders/place",
        json={
            "confirmation_id": confirmation_id,
            "confirmed": False,
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Explicit order confirmation is required"


def test_place_order_successfully(client, test_db):
    with test_db() as db:
        user = db.query(User).first()

        restaurant = Restaurant(
            id="R_TEST6",
            name="Successful Order Restaurant",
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
            id="D_TEST6",
            restaurant_id="R_TEST6",
            name="Paneer Butter Masala",
            veg_type="veg",
            jain_friendly=True,
            spice_level=2,
            allergens=[],
            price=350,
            prep_minutes=25,
            rating=4.5,
        )
        db.add(dish)

        cart = Cart(id=str(uuid.uuid4()), user_id=user.id)
        db.add(cart)
        db.flush()

        db.add(CartItem(
            id=str(uuid.uuid4()),
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=2,
        ))
        db.commit()

    preview = client.post(
        "/api/orders/preview",
        json=PREVIEW_PAYLOAD,
    )
    assert preview.status_code == 200

    confirmation_id = preview.json()["confirmation_id"]

    response = client.post(
        "/api/orders/place",
        json={
            "confirmation_id": confirmation_id,
            "confirmed": True,
        },
    )

    assert response.status_code == 200

    order = response.json()
    assert order["restaurant_id"] == "R_TEST6"
    assert order["subtotal"] == 700
    assert order["delivery_fee"] == 40
    assert order["total"] == 740
    assert order["status"] == "placed"

    cart_response = client.get("/api/cart")
    assert cart_response.status_code == 200
    assert cart_response.json()["items"] == []


def test_place_order_rejects_reused_confirmation(client, test_db):
    with test_db() as db:
        user = db.query(User).first()

        restaurant = Restaurant(
            id="R_TEST7",
            name="Confirmation Test Restaurant",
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
            id="D_TEST7",
            restaurant_id="R_TEST7",
            name="Paneer Tikka",
            veg_type="veg",
            jain_friendly=True,
            spice_level=2,
            allergens=[],
            price=300,
            prep_minutes=20,
            rating=4.5,
        )
        db.add(dish)

        cart = Cart(id=str(uuid.uuid4()), user_id=user.id)
        db.add(cart)
        db.flush()

        db.add(CartItem(
            id=str(uuid.uuid4()),
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=1,
        ))
        db.commit()

    preview = client.post(
        "/api/orders/preview",
        json=PREVIEW_PAYLOAD,
    )
    assert preview.status_code == 200

    confirmation_id = preview.json()["confirmation_id"]

    first_order = client.post(
        "/api/orders/place",
        json={
            "confirmation_id": confirmation_id,
            "confirmed": True,
        },
    )
    assert first_order.status_code == 200

    second_order = client.post(
        "/api/orders/place",
        json={
            "confirmation_id": confirmation_id,
            "confirmed": True,
        },
    )
    assert second_order.status_code == 409

def test_place_order_rejects_changed_cart(client, test_db):
    with test_db() as db:
        user = db.query(User).first()

        restaurant = Restaurant(
            id="R_TEST8",
            name="Cart Change Test Restaurant",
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
            id="D_TEST8",
            restaurant_id="R_TEST8",
            name="Paneer Tikka",
            veg_type="veg",
            jain_friendly=True,
            spice_level=2,
            allergens=[],
            price=300,
            prep_minutes=20,
            rating=4.5,
        )
        db.add(dish)

        cart = Cart(id=str(uuid.uuid4()), user_id=user.id)
        db.add(cart)
        db.flush()

        cart_item = CartItem(
            id=str(uuid.uuid4()),
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=1,
        )
        db.add(cart_item)
        db.commit()

        cart_item_id = cart_item.id

    preview = client.post(
        "/api/orders/preview",
        json=PREVIEW_PAYLOAD,
    )
    assert preview.status_code == 200

    confirmation_id = preview.json()["confirmation_id"]

    # Change quantity after generating the preview.
    with test_db() as db:
        item = db.query(CartItem).filter(
            CartItem.id == cart_item_id
        ).first()
        item.quantity = 2
        db.commit()

    response = client.post(
        "/api/orders/place",
        json={
            "confirmation_id": confirmation_id,
            "confirmed": True,
        },
    )

    assert response.status_code == 409



from datetime import datetime, timedelta, timezone


def test_place_order_rejects_expired_confirmation(client, test_db):
    with test_db() as db:
        user = db.query(User).first()

        restaurant = Restaurant(
            id="R_TEST9",
            name="Expiry Test Restaurant",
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
            id="D_TEST9",
            restaurant_id="R_TEST9",
            name="Paneer Tikka",
            veg_type="veg",
            jain_friendly=True,
            spice_level=2,
            allergens=[],
            price=300,
            prep_minutes=20,
            rating=4.5,
        )
        db.add(dish)

        cart = Cart(id=str(uuid.uuid4()), user_id=user.id)
        db.add(cart)
        db.flush()

        db.add(CartItem(
            id=str(uuid.uuid4()),
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=1,
        ))
        db.commit()

    preview = client.post(
        "/api/orders/preview",
        json=PREVIEW_PAYLOAD,
    )
    assert preview.status_code == 200

    confirmation_id = preview.json()["confirmation_id"]

    # Expire the confirmation manually.
    with test_db() as db:
        confirmation = db.query(OrderConfirmation).filter(
            OrderConfirmation.id == confirmation_id
        ).first()

        confirmation.expires_at = (
            datetime.now(timezone.utc) - timedelta(minutes=1)
        )
        db.commit()

    response = client.post(
        "/api/orders/place",
        json={
            "confirmation_id": confirmation_id,
            "confirmed": True,
        },
    )
    

    assert response.status_code == 409

def test_high_value_order_requires_additional_confirmation(client, test_db):
    with test_db() as db:
        user = db.query(User).first()

        restaurant = Restaurant(
            id="R_TEST10",
            name="High Value Test Restaurant",
            city="Bengaluru",
            cuisine="Indian",
            description="Test restaurant",
            lat=12.9716,
            lng=77.5946,
            rating=4.5,
            open_hours="09:00-23:00",
            is_open=True,
            price_band=3,
        )
        db.add(restaurant)

        dish = Dish(
            id="D_TEST10",
            restaurant_id="R_TEST10",
            name="Premium Thali",
            veg_type="veg",
            jain_friendly=True,
            spice_level=2,
            allergens=[],
            price=2100,
            prep_minutes=30,
            rating=4.5,
        )
        db.add(dish)

        cart = Cart(id=str(uuid.uuid4()), user_id=user.id)
        db.add(cart)
        db.flush()

        db.add(CartItem(
            id=str(uuid.uuid4()),
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=1,
        ))
        db.commit()

    preview = client.post(
        "/api/orders/preview",
        json=PREVIEW_PAYLOAD,
    )
    assert preview.status_code == 200
    assert preview.json()["total"] > 2000

    response = client.post(
        "/api/orders/place",
        json={
            "confirmation_id": preview.json()["confirmation_id"],
            "confirmed": True,
            "high_value_confirmed": False,
        },
    )

    assert response.status_code == 400
    assert "Additional confirmation is required" in response.json()["detail"]

def create_order_test_cart(test_db, restaurant_id, dish_id, price):
    """Create a restaurant, dish and cart for checkout tests."""
    with test_db() as db:
        user = db.query(User).first()

        restaurant = Restaurant(
            id=restaurant_id,
            name="Checkout Test Restaurant",
            city="Bengaluru",
            cuisine="Indian",
            description="Test restaurant",
            lat=12.9716,
            lng=77.5946,
            rating=4.5,
            open_hours="09:00-23:00",
            is_open=True,
            price_band=3,
        )
        db.add(restaurant)

        dish = Dish(
            id=dish_id,
            restaurant_id=restaurant_id,
            name="Test Paneer Dish",
            veg_type="veg",
            jain_friendly=True,
            spice_level=2,
            allergens=[],
            price=price,
            prep_minutes=25,
            rating=4.5,
        )
        db.add(dish)

        cart = Cart(id=str(uuid.uuid4()), user_id=user.id)
        db.add(cart)
        db.flush()

        cart_item = CartItem(
            id=str(uuid.uuid4()),
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=1,
        )
        db.add(cart_item)
        db.commit()

        return cart.id, cart_item.id


def test_high_value_order_succeeds_with_extra_confirmation(client, test_db):
    create_order_test_cart(test_db, "R_TEST11", "D_TEST11", 2100)

    preview = client.post("/api/orders/preview", json=PREVIEW_PAYLOAD)
    assert preview.status_code == 200

    response = client.post(
        "/api/orders/place",
        json={
            "confirmation_id": preview.json()["confirmation_id"],
            "confirmed": True,
            "high_value_confirmed": True,
        },
    )

    assert response.status_code == 200
    assert response.json()["total"] > 2000


def test_confirmation_cannot_be_used_by_another_user(client, test_db):
    create_order_test_cart(test_db, "R_TEST12", "D_TEST12", 300)

    preview = client.post("/api/orders/preview", json=PREVIEW_PAYLOAD)
    assert preview.status_code == 200

    confirmation_id = preview.json()["confirmation_id"]

    # Change the confirmation owner to another user.
    with test_db() as db:
        another_user = User(
            diet="veg",
            allergens=[],
            city="Bengaluru",
            budget=None,
        )
        db.add(another_user)
        db.flush()

        confirmation = db.query(OrderConfirmation).filter(
            OrderConfirmation.id == confirmation_id
        ).first()
        confirmation.user_id = another_user.id
        db.commit()

    response = client.post(
        "/api/orders/place",
        json={
            "confirmation_id": confirmation_id,
            "confirmed": True,
        },
    )

    assert response.status_code == 404


def test_place_order_rejects_invalid_confirmation_id(client):
    response = client.post(
        "/api/orders/place",
        json={
            "confirmation_id": str(uuid.uuid4()),
            "confirmed": True,
        },
    )

    assert response.status_code == 404


def test_place_order_rejects_deleted_cart(client, test_db):
    cart_id, _ = create_order_test_cart(
        test_db, "R_TEST13", "D_TEST13", 300
    )

    preview = client.post("/api/orders/preview", json=PREVIEW_PAYLOAD)
    assert preview.status_code == 200

    with test_db() as db:
        db.query(CartItem).filter(
            CartItem.cart_id == cart_id
        ).delete()
        cart = db.query(Cart).filter(Cart.id == cart_id).first()
        db.delete(cart)
        db.commit()

    response = client.post(
        "/api/orders/place",
        json={
            "confirmation_id": preview.json()["confirmation_id"],
            "confirmed": True,
        },
    )

    assert response.status_code == 409


def test_place_order_rejects_restaurant_closed_after_preview(client, test_db):
    create_order_test_cart(test_db, "R_TEST14", "D_TEST14", 300)

    preview = client.post("/api/orders/preview", json=PREVIEW_PAYLOAD)
    assert preview.status_code == 200

    with test_db() as db:
        restaurant = db.query(Restaurant).filter(
            Restaurant.id == "R_TEST14"
        ).first()
        restaurant.is_open = False
        db.commit()

    response = client.post(
        "/api/orders/place",
        json={
            "confirmation_id": preview.json()["confirmation_id"],
            "confirmed": True,
        },
    )

    assert response.status_code == 400


def test_exactly_2000_does_not_require_extra_confirmation(client, test_db):
    # ₹1,960 dish + ₹40 delivery = exactly ₹2,000.
    create_order_test_cart(test_db, "R_TEST15", "D_TEST15", 1960)

    preview = client.post("/api/orders/preview", json=PREVIEW_PAYLOAD)
    assert preview.status_code == 200
    assert preview.json()["total"] == 2000

    response = client.post(
        "/api/orders/place",
        json={
            "confirmation_id": preview.json()["confirmation_id"],
            "confirmed": True,
            "high_value_confirmed": False,
        },
    )

    assert response.status_code == 200
    assert response.json()["total"] == 2000


def test_placed_order_can_be_tracked_by_its_owner(client, test_db):
    create_order_test_cart(test_db, "R_TEST16", "D_TEST16", 500)

    preview = client.post("/api/orders/preview", json=PREVIEW_PAYLOAD)
    assert preview.status_code == 200

    placement = client.post(
        "/api/orders/place",
        json={
            "confirmation_id": preview.json()["confirmation_id"],
            "confirmed": True,
        },
    )
    assert placement.status_code == 200

    order_id = placement.json()["id"]

    tracking = client.get(f"/api/orders/{order_id}")

    assert tracking.status_code == 200
    assert tracking.json()["id"] == order_id
    assert tracking.json()["restaurant_id"] == "R_TEST16"
    assert tracking.json()["status"] == "placed"
    assert tracking.json()["total"] == 540
def test_preview_uses_saved_delivery_address(client, test_db):
    create_order_test_cart(test_db, "R_TEST17", "D_TEST17", 300)

    saved_address = "Flat 204, Green View Apartments, Bengaluru"

    with test_db() as db:
        user = db.query(User).first()
        user.address = saved_address
        user.address_lat = 12.9260
        user.address_lng = 77.6762
        db.commit()

    response = client.post("/api/orders/preview", json={})

    assert response.status_code == 200

    confirmation_id = response.json()["confirmation_id"]

    with test_db() as db:
        confirmation = db.query(OrderConfirmation).filter_by(
            id=confirmation_id
        ).first()

        snapshot = confirmation.cart_snapshot

        assert snapshot["delivery_address"] == saved_address
        assert snapshot["delivery_lat"] == 12.9260
        assert snapshot["delivery_lng"] == 77.6762


def test_user_cannot_track_another_users_order(client, test_db):
    create_order_test_cart(test_db, "R_TEST18", "D_TEST18", 300)

    preview = client.post("/api/orders/preview", json=PREVIEW_PAYLOAD)
    assert preview.status_code == 200

    placement = client.post(
        "/api/orders/place",
        json={
            "confirmation_id": preview.json()["confirmation_id"],
            "confirmed": True,
        },
    )
    assert placement.status_code == 200

    order_id = placement.json()["id"]

    with test_db() as db:
        another_user = User(
            diet="veg",
            allergens=[],
            city="Bengaluru",
            budget=5000,
        )
        db.add(another_user)
        db.flush()

        order = db.query(Order).filter_by(id=order_id).first()
        order.user_id = another_user.id
        db.commit()

    response = client.get(f"/api/orders/{order_id}")

    assert response.status_code == 404
    assert response.json()["detail"] == "Order not found"
    
def test_order_simulator_follows_required_lifecycle(client, test_db):
    create_order_test_cart(test_db, "R_TEST19", "D_TEST19", 300)

    preview = client.post("/api/orders/preview", json=PREVIEW_PAYLOAD)
    assert preview.status_code == 200

    placement = client.post(
        "/api/orders/place",
        json={
            "confirmation_id": preview.json()["confirmation_id"],
            "confirmed": True,
        },
    )
    assert placement.status_code == 200

    order_id = placement.json()["id"]

    expected_statuses = [
        "accepted",
        "preparing",
        "out_for_delivery",
        "delivered",
    ]

    for expected in expected_statuses:
        response = client.post(
            f"/api/orders/{order_id}/simulate-status"
        )

        assert response.status_code == 200
        assert response.json()["status"] == expected