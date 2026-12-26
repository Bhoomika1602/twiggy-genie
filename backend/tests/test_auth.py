def test_create_token_successfully(auth_client):
    response = auth_client.post(
        "/api/eval/token",
        json={
            "diet": "veg",
            "allergens": ["peanuts"],
            "city": "Bengaluru",
            "budget": 1000,
        },
    )

    assert response.status_code == 200

    data = response.json()
    assert data["access_token"]
    assert data["token_type"] == "bearer"
    assert data["user_id"]


def test_get_profile_with_valid_token(auth_client):
    token_response = auth_client.post(
        "/api/eval/token",
        json={
            "diet": "veg",
            "allergens": ["peanuts"],
            "city": "Bengaluru",
            "budget": 1000,
        },
    )

    token = token_response.json()["access_token"]

    response = auth_client.get(
        "/api/eval/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200

    profile = response.json()
    assert profile["diet"] == "veg"
    assert profile["allergens"] == ["peanuts"]
    assert profile["city"] == "Bengaluru"
    assert profile["budget"] == 1000


def test_profile_rejects_missing_token(auth_client):
    response = auth_client.get("/api/eval/me")

    assert response.status_code == 401


def test_profile_rejects_invalid_token(auth_client):
    response = auth_client.get(
        "/api/eval/me",
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == 401


def test_each_token_belongs_to_a_different_user(auth_client):
    payload = {
        "diet": "veg",
        "allergens": [],
        "city": "Bengaluru",
        "budget": None,
    }

    first = auth_client.post("/api/eval/token", json=payload).json()
    second = auth_client.post("/api/eval/token", json=payload).json()

    assert first["user_id"] != second["user_id"]