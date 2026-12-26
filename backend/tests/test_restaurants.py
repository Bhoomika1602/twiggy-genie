
from app.models import Restaurant, Dish, User
from app.models import User

def create_test_restaurants(test_db):
    with test_db() as db:
        restaurants = [
            Restaurant(
                id="R_REST_1",
                name="Bengaluru Biryani House",
                city="Bengaluru",
                cuisine="Indian",
                description="Biryani restaurant",
                lat=12.9716,
                lng=77.5946,
                rating=4.5,
                open_hours="09:00-23:00",
                is_open=True,
                price_band=2,
            ),
            Restaurant(
                id="R_REST_2",
                name="Delhi Pizza Corner",
                city="Delhi",
                cuisine="Italian",
                description="Pizza restaurant",
                lat=28.6139,
                lng=77.2090,
                rating=4.0,
                open_hours="10:00-22:00",
                is_open=True,
                price_band=3,
            ),
            Restaurant(
                id="R_REST_3",
                name="Bengaluru Dosa Point",
                city="Bengaluru",
                cuisine="South Indian",
                description="Dosa restaurant",
                lat=12.9352,
                lng=77.6245,
                rating=3.5,
                open_hours="08:00-21:00",
                is_open=False,
                price_band=1,
            ),
        ]

        db.add_all(restaurants)

        dishes = [
            Dish(
                id="D_REST_1",
                restaurant_id="R_REST_1",
                name="Veg Biryani",
                veg_type="veg",
                jain_friendly=True,
                spice_level=2,
                allergens=[],
                price=250,
                prep_minutes=20,
                rating=4.5,
            ),
            Dish(
                id="D_REST_2",
                restaurant_id="R_REST_1",
                name="Paneer Biryani",
                veg_type="veg",
                jain_friendly=False,
                spice_level=3,
                allergens=["dairy"],
                price=300,
                prep_minutes=25,
                rating=4.2,
            ),
            Dish(
                id="D_REST_3",
                restaurant_id="R_REST_2",
                name="Margherita Pizza",
                veg_type="veg",
                jain_friendly=False,
                spice_level=1,
                allergens=["gluten", "dairy"],
                price=350,
                prep_minutes=20,
                rating=4.6,
            ),
        ]

        db.add_all(dishes)
        db.commit()


def test_search_restaurants_returns_open_restaurants(client, test_db):
    create_test_restaurants(test_db)

    response = client.get("/api/restaurants")

    assert response.status_code == 200

    data = response.json()
    assert len(data) == 2
    assert all(restaurant["is_open"] for restaurant in data)


def test_search_restaurants_by_city(client, test_db):
    create_test_restaurants(test_db)

    response = client.get(
        "/api/restaurants",
        params={"city": "Bengaluru"},
    )

    assert response.status_code == 200
    data = response.json()

    assert len(data) == 1
    assert data[0]["city"] == "Bengaluru"
    assert data[0]["name"] == "Bengaluru Biryani House"


def test_search_restaurants_by_cuisine(client, test_db):
    create_test_restaurants(test_db)

    response = client.get(
        "/api/restaurants",
        params={"cuisine": "Italian"},
    )

    assert response.status_code == 200
    data = response.json()

    assert len(data) == 1
    assert data[0]["cuisine"] == "Italian"


def test_search_restaurants_by_name(client, test_db):
    create_test_restaurants(test_db)

    response = client.get(
        "/api/restaurants",
        params={"q": "Biryani"},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["name"] == "Bengaluru Biryani House"


def test_search_restaurants_by_minimum_rating(client, test_db):
    create_test_restaurants(test_db)

    response = client.get(
        "/api/restaurants",
        params={"min_rating": 4.2},
    )

    assert response.status_code == 200
    data = response.json()

    assert len(data) == 1
    assert data[0]["rating"] >= 4.2


def test_search_restaurants_include_closed(client, test_db):
    create_test_restaurants(test_db)

    response = client.get(
        "/api/restaurants",
        params={"is_open": "false"},
    )

    assert response.status_code == 200
    data = response.json()

    assert len(data) == 1
    assert data[0]["is_open"] is False


def test_search_restaurants_respects_limit(client, test_db):
    create_test_restaurants(test_db)

    response = client.get(
        "/api/restaurants",
        params={"is_open": "true", "limit": 1},
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_search_restaurants_rejects_invalid_limit(client):
    response = client.get(
        "/api/restaurants",
        params={"limit": 101},
    )

    assert response.status_code == 422


def test_search_restaurants_rejects_invalid_min_rating(client):
    response = client.get(
        "/api/restaurants",
        params={"min_rating": 6},
    )

    assert response.status_code == 422


def test_get_restaurant_menu(client, test_db):
    create_test_restaurants(test_db)

    response = client.get("/api/restaurants/R_REST_1/menu")

    assert response.status_code == 200
    data = response.json()

    assert len(data) == 2
    assert all(
        dish["restaurant_id"] == "R_REST_1"
        for dish in data
    )
    assert data[0]["id"] == "D_REST_1"
    assert data[1]["id"] == "D_REST_2"


def test_get_menu_rejects_unknown_restaurant(client):
    response = client.get("/api/restaurants/R_UNKNOWN/menu")

    assert response.status_code == 404
    assert response.json()["detail"] == "Restaurant not found"


def test_search_restaurants_returns_empty_for_no_match(client, test_db):
    create_test_restaurants(test_db)

    response = client.get(
        "/api/restaurants",
        params={"city": "Mumbai"},
    )

    assert response.status_code == 200
    assert response.json() == []


def test_search_restaurants_orders_by_rating(client, test_db):
    create_test_restaurants(test_db)

    response = client.get("/api/restaurants")

    assert response.status_code == 200
    ratings = [r["rating"] for r in response.json()]

    assert ratings == sorted(ratings, reverse=True)

def test_search_restaurants_by_vegetarian_dishes(client, test_db):
    create_test_restaurants(test_db)

    response = client.get(
        "/api/restaurants",
        params={"veg_only": True},
    )

    assert response.status_code == 200

    ids = {item["id"] for item in response.json()}
    assert ids == {"R_REST_1", "R_REST_2"}


def test_search_restaurants_by_max_price(client, test_db):
    create_test_restaurants(test_db)

    response = client.get(
        "/api/restaurants",
        params={"max_price": 260},
    )

    assert response.status_code == 200

    ids = {item["id"] for item in response.json()}
    assert ids == {"R_REST_1"}


def test_search_restaurants_combines_veg_and_price(client, test_db):
    create_test_restaurants(test_db)

    response = client.get(
        "/api/restaurants",
        params={
            "veg_only": True,
            "max_price": 260,
        },
    )

    assert response.status_code == 200

    ids = {item["id"] for item in response.json()}
    assert ids == {"R_REST_1"}


def test_search_restaurants_by_max_eta(client, test_db):
    create_test_restaurants(test_db)

    # Bengaluru test user's saved delivery coordinates.
    with test_db() as db:
        user = db.query(User).first()
        user.address = "Test delivery address, Bengaluru"
        user.address_lat = 12.9716
        user.address_lng = 77.5946
        db.commit()

    response = client.get(
        "/api/restaurants",
        params={
            "city": "Bengaluru",
            "max_eta": 25,
        },
    )

    assert response.status_code == 200

    ids = {item["id"] for item in response.json()}
    assert ids == {"R_REST_1"}


def test_eta_filter_requires_saved_location(client):
    response = client.get(
        "/api/restaurants",
        params={"max_eta": 30},
    )

    assert response.status_code == 400