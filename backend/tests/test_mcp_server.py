
import asyncio
import pytest

import mcp_server.server as server


def run(coro):
    return asyncio.run(coro)


def mock_api_request(monkeypatch):
    calls = []

    async def fake_request(ctx, method, endpoint, params=None, payload=None):
        calls.append({
            "method": method,
            "endpoint": endpoint,
            "params": params,
            "payload": payload,
        })
        return {"success": True}

    monkeypatch.setattr(server, "api_request", fake_request)
    return calls


def test_api_request_requires_authentication():
    token = server.auth_context.set(None)

    try:
        with pytest.raises(ValueError, match="Authentication required"):
            run(server.api_request(None, "GET", "/api/cart"))
    finally:
        server.auth_context.reset(token)


def test_api_request_rejects_non_bearer_authentication():
    token = server.auth_context.set("Basic invalid-token")

    try:
        with pytest.raises(ValueError, match="Authentication required"):
            run(server.api_request(None, "GET", "/api/cart"))
    finally:
        server.auth_context.reset(token)


def test_api_request_forwards_bearer_token(monkeypatch):
    captured = {}

    class FakeResponse:
        is_error = False

        def json(self):
            return {"items": [], "subtotal": 0}

    class FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def request(self, **kwargs):
            captured.update(kwargs)
            return FakeResponse()

    monkeypatch.setattr(
        server.httpx,
        "AsyncClient",
        lambda **kwargs: FakeClient(),
    )

    token = server.auth_context.set("Bearer test-jwt")

    try:
        result = run(
            server.api_request(None, "GET", "/api/cart")
        )
    finally:
        server.auth_context.reset(token)

    assert result["subtotal"] == 0
    assert captured["headers"]["Authorization"] == "Bearer test-jwt"
    assert captured["method"] == "GET"
    assert captured["url"].endswith("/api/cart")


def test_api_request_handles_commerce_api_error(monkeypatch):
    class FakeResponse:
        is_error = True
        status_code = 404

        def json(self):
            return {"detail": "Dish not found"}

    class FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def request(self, **kwargs):
            return FakeResponse()

    monkeypatch.setattr(
        server.httpx,
        "AsyncClient",
        lambda **kwargs: FakeClient(),
    )

    token = server.auth_context.set("Bearer test-jwt")

    try:
        with pytest.raises(RuntimeError, match="404"):
            run(server.api_request(None, "GET", "/api/cart"))
    finally:
        server.auth_context.reset(token)


def test_api_request_handles_non_json_response(monkeypatch):
    class FakeResponse:
        is_error = False
        text = "Plain text response"

        def json(self):
            raise ValueError("Invalid JSON")

    class FakeClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def request(self, **kwargs):
            return FakeResponse()

    monkeypatch.setattr(
        server.httpx,
        "AsyncClient",
        lambda **kwargs: FakeClient(),
    )

    token = server.auth_context.set("Bearer test-jwt")

    try:
        result = run(
            server.api_request(None, "GET", "/api/cart")
        )
    finally:
        server.auth_context.reset(token)

    assert result == {"detail": "Plain text response"}


def test_search_restaurants_forwards_filters(monkeypatch):
    calls = mock_api_request(monkeypatch)

    run(server.search_restaurants(
        None,
        city="Bengaluru",
        cuisine="Indian",
        query="Biryani",
        min_rating=4.0,
        is_open=True,
        limit=10,
    ))

    assert calls[0]["method"] == "GET"
    assert calls[0]["endpoint"] == "/api/restaurants"
    assert calls[0]["params"]["city"] == "Bengaluru"
    assert calls[0]["params"]["q"] == "Biryani"
    assert calls[0]["params"]["limit"] == 10


def test_get_menu_calls_correct_endpoint(monkeypatch):
    calls = []

    async def fake_request(ctx, method, endpoint, params=None, payload=None):
        calls.append({
            "method": method,
            "endpoint": endpoint,
            "params": params,
            "payload": payload,
        })

        if endpoint.endswith("/menu"):
            return []

        if endpoint == "/api/eval/me":
            return {"diet": "veg", "allergens": []}

        raise AssertionError(f"Unexpected endpoint: {endpoint}")

    monkeypatch.setattr(server, "api_request", fake_request)

    run(server.get_menu(None, "R001"))

    assert calls[0]["endpoint"] == "/api/restaurants/R001/menu"
    assert calls[1]["endpoint"] == "/api/eval/me"

def test_add_to_cart_sends_dish_and_quantity(monkeypatch):
    calls = mock_api_request(monkeypatch)

    run(server.add_to_cart(None, "D0001", 2))

    assert calls[0]["method"] == "POST"
    assert calls[0]["endpoint"] == "/api/cart/items"
    assert calls[0]["payload"] == {
        "dish_id": "D0001",
        "quantity": 2,
    }


def test_view_cart_calls_correct_endpoint(monkeypatch):
    calls = mock_api_request(monkeypatch)

    run(server.view_cart(None))

    assert calls[0]["method"] == "GET"
    assert calls[0]["endpoint"] == "/api/cart"


def test_update_cart_item_sends_quantity(monkeypatch):
    calls = mock_api_request(monkeypatch)

    run(server.update_cart_item(None, "ITEM123", 3))

    assert calls[0]["method"] == "PATCH"
    assert calls[0]["endpoint"] == "/api/cart/items/ITEM123"
    assert calls[0]["payload"]["quantity"] == 3


def test_update_cart_item_rejects_invalid_quantity(monkeypatch):
    calls = mock_api_request(monkeypatch)

    with pytest.raises(ValueError, match="between 1 and 50"):
        run(server.update_cart_item(None, "ITEM123", 51))

    assert calls == []


def test_remove_cart_item_calls_correct_endpoint(monkeypatch):
    calls = mock_api_request(monkeypatch)

    run(server.remove_cart_item(None, "ITEM123"))

    assert calls[0]["method"] == "DELETE"
    assert calls[0]["endpoint"] == "/api/cart/items/ITEM123"


def test_preview_order_sends_delivery_details(monkeypatch):
    calls = mock_api_request(monkeypatch)

    run(server.preview_order(
        None,
        "MG Road, Bengaluru",
        12.9750,
        77.6060,
    ))

    assert calls[0]["method"] == "POST"
    assert calls[0]["endpoint"] == "/api/orders/preview"
    assert calls[0]["payload"]["delivery_address"] == "MG Road, Bengaluru"


def test_place_order_requires_confirmation(monkeypatch):
    calls = mock_api_request(monkeypatch)

    with pytest.raises(ValueError, match="Explicit user confirmation"):
        run(server.place_order(
            None,
            "CONFIRM123",
            False,
        ))

    assert calls == []


def test_place_order_sends_confirmation(monkeypatch):
    calls = mock_api_request(monkeypatch)

    run(server.place_order(
        None,
        "CONFIRM123",
        True,
        True,
    ))

    assert calls[0]["method"] == "POST"
    assert calls[0]["endpoint"] == "/api/orders/place"
    assert calls[0]["payload"] == {
        "confirmation_id": "CONFIRM123",
        "confirmed": True,
        "high_value_confirmed": True,
    }


def test_track_order_calls_correct_endpoint(monkeypatch):
    calls = mock_api_request(monkeypatch)

    run(server.track_order(None, "ORDER123"))

    assert calls[0]["method"] == "GET"
    assert calls[0]["endpoint"] == "/api/orders/ORDER123"


def test_cancel_order_calls_correct_endpoint(monkeypatch):
    calls = mock_api_request(monkeypatch)

    run(server.cancel_order(None, "ORDER123"))

    assert calls[0]["method"] == "POST"
    assert calls[0]["endpoint"] == "/api/orders/ORDER123/cancel"
