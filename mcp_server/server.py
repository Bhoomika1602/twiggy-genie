import os
from contextvars import ContextVar
from mcp.server.transport_security import TransportSecuritySettings
import httpx
from pydantic import BaseModel
from mcp.server.fastmcp import FastMCP, Context

# Commerce API configuration
API_BASE_URL = os.getenv(
    "TWIGGY_API_BASE_URL",
    "http://127.0.0.1:8000",
).rstrip("/")

mcp = FastMCP("Twiggy Genie")
# Typed MCP output schemas

class RestaurantOutput(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    description: str
    lat: float
    lng: float
    rating: float
    open_hours: str
    is_open: bool
    price_band: int


class DishOutput(BaseModel):
    id: str
    restaurant_id: str
    name: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    price: int
    prep_minutes: int
    rating: float


class CartItemOutput(BaseModel):
    id: str
    dish_id: str
    quantity: int
    dish_name: str
    unit_price: int
    total_price: int


class CartOutput(BaseModel):
    items: list[CartItemOutput]
    subtotal: int
    item_count: int


class OrderPreviewItemOutput(BaseModel):
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: int
    total_price: int


class OrderPreviewOutput(BaseModel):
    confirmation_id: str
    restaurant_name: str
    items: list[OrderPreviewItemOutput]
    subtotal: int
    delivery_fee: int
    total: int
    eta_minutes: int
    requires_confirmation: bool
    expires_at: str


class OrderOutput(BaseModel):
    id: str
    restaurant_id: str
    status: str
    subtotal: int
    delivery_fee: int
    total: int
    delivery_address: str
    eta_minutes: int
# Authentication context
auth_context = ContextVar("auth_context", default=None)


class AuthMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))
        authorization = headers.get(b"authorization")
        token = authorization.decode("latin-1") if authorization else None

        context_token = auth_context.set(token)
        try:
            await self.app(scope, receive, send)
        finally:
            auth_context.reset(context_token)


async def api_request(
    ctx: Context,
    method: str,
    endpoint: str,
    params: dict | None = None,
    payload: dict | None = None,
):
    """Forward an authenticated request to the Commerce API."""

    authorization = auth_context.get()

    if not authorization or not authorization.lower().startswith("bearer "):
        raise ValueError("Authentication required. Please provide a bearer token.")

    headers = {"Authorization": authorization}

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.request(
            method=method,
            url=f"{API_BASE_URL}{endpoint}",
            headers=headers,
            params=params,
            json=payload,
        )

    try:
        data = response.json()
    except ValueError:
        data = {"detail": response.text}

    if response.is_error:
        raise RuntimeError(
            f"Commerce API error ({response.status_code}): {data}"
        )

    return data


# 1. Search restaurants
@mcp.tool()
async def search_restaurants(
    ctx: Context,
    city: str,
    cuisine: str | None = None,
    query: str | None = None,
    min_rating: float | None = None,
    is_open: bool = True,
    veg_only: bool = False,
    max_price: int | None = None,
    max_eta: int | None = None,
    limit: int = 20,
) -> list[RestaurantOutput]:
    """Search restaurants using cuisine, vegetarian, price, rating and ETA filters.

    ETA is preparation time plus distance-based travel time.
    Saved delivery coordinates are used automatically for ETA filtering.
    """

    params = {
        key: value
        for key, value in {
            "city": city,
            "cuisine": cuisine,
            "q": query,
            "min_rating": min_rating,
            "is_open": is_open,
            "veg_only": veg_only,
            "max_price": max_price,
            "max_eta": max_eta,
            "limit": limit,
        }.items()
        if value is not None
    }

    return await api_request(
        ctx,
        "GET",
        "/api/restaurants",
        params=params,
    )

# 2. Get restaurant menu
@mcp.tool()
async def get_menu(ctx: Context, restaurant_id: str) -> list[DishOutput]:
    """Get menu dishes that satisfy the authenticated user's diet and allergens."""

    menu = await api_request(
        ctx, "GET", f"/api/restaurants/{restaurant_id}/menu"
    )
    profile = await api_request(ctx, "GET", "/api/eval/me")

    diet = (profile.get("diet") or "").strip().lower()
    user_allergens = {
        a.strip().casefold() for a in (profile.get("allergens") or [])
    }

    safe_menu = []

    for dish in menu:
        veg_type = (dish.get("veg_type") or "").strip().lower()

        if diet == "veg" and veg_type != "veg":
            continue

        if diet == "jain" and (
            veg_type != "veg" or not dish.get("jain_friendly", False)
        ):
            continue

        if diet == "eggetarian" and veg_type == "nonveg":
            continue

        dish_allergens = {
            a.strip().casefold() for a in (dish.get("allergens") or [])
        }

        if user_allergens.intersection(dish_allergens):
            continue

        safe_menu.append(dish)

    return safe_menu


# 3. Add item to cart
@mcp.tool()
async def add_to_cart(
    ctx: Context,
    dish_id: str,
    quantity: int = 1,
) -> CartOutput:
    """Add a dish to the authenticated user's cart."""

    return await api_request(
        ctx,
        "POST",
        "/api/cart/items",
        payload={"dish_id": dish_id, "quantity": quantity},
    )


# 4. View cart
@mcp.tool()
async def view_cart(ctx: Context) -> CartOutput:
    """View the authenticated user's current cart."""

    return await api_request(ctx, "GET", "/api/cart")


# 5. Update cart item
@mcp.tool()
async def update_cart_item(
    ctx: Context,
    item_id: str,
    quantity: int,
) -> CartOutput:
    """Change the quantity of an existing cart item."""

    if quantity < 1 or quantity > 50:
        raise ValueError("Quantity must be between 1 and 50.")

    return await api_request(
        ctx,
        "PATCH",
        f"/api/cart/items/{item_id}",
        payload={"quantity": quantity},
    )


# 6. Remove cart item
@mcp.tool()
async def remove_cart_item(
    ctx: Context,
    item_id: str,
) -> CartOutput:
    """Remove an item from the authenticated user's cart."""

    return await api_request(
        ctx,
        "DELETE",
        f"/api/cart/items/{item_id}",
    )


# 7. Preview order
@mcp.tool()
async def preview_order(
    ctx: Context,
    delivery_address: str | None = None,
    delivery_lat: float | None = None,
    delivery_lng: float | None = None,
) -> OrderPreviewOutput:
    """Preview order cost and ETA before placement."""

    return await api_request(
        ctx,
        "POST",
        "/api/orders/preview",
        payload={
            "delivery_address": delivery_address,
            "delivery_lat": delivery_lat,
            "delivery_lng": delivery_lng,
        },
    )


# 8. Place order
@mcp.tool()
async def place_order(
    ctx: Context,
    confirmation_id: str,
    confirmed: bool,
    high_value_confirmed: bool = False,
) -> OrderOutput:
    """Place an order only after explicit user approval."""

    if not confirmed:
        raise ValueError("Explicit user confirmation is required.")

    return await api_request(
        ctx,
        "POST",
        "/api/orders/place",
        payload={
            "confirmation_id": confirmation_id,
            "confirmed": confirmed,
            "high_value_confirmed": high_value_confirmed,
        },
    )


# 9. Track order
@mcp.tool()
async def track_order(ctx: Context, order_id: str) -> OrderOutput:
    """Track an order belonging to the authenticated user."""

    return await api_request(
        ctx, "GET", f"/api/orders/{order_id}"
    )


# 10. Cancel order
@mcp.tool()
async def cancel_order(ctx: Context, order_id: str) -> OrderOutput:
    """Cancel an eligible order belonging to the authenticated user."""

    return await api_request(
        ctx, "POST", f"/api/orders/{order_id}/cancel"
    )


if __name__ == "__main__":
    import uvicorn

    security = TransportSecuritySettings(
        allowed_hosts=[
            "twiggy-genie-mcp-hlrj.onrender.com",
            "twiggy-genie-mcp-hlrj.onrender.com:*",
        ],
    )
    
    app = AuthMiddleware(
        mcp.streamable_http_app(transport_security=security)
    )

    port = int(os.getenv("PORT", "8001"))

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=port,
    )

# Typed MCP output schemas

class RestaurantOutput(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    description: str
    lat: float
    lng: float
    rating: float
    open_hours: str
    is_open: bool
    price_band: int


class DishOutput(BaseModel):
    id: str
    restaurant_id: str
    name: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    price: int
    prep_minutes: int
    rating: float


class CartItemOutput(BaseModel):
    id: str
    dish_id: str
    quantity: int
    dish_name: str
    unit_price: int
    total_price: int


class CartOutput(BaseModel):
    items: list[CartItemOutput]
    subtotal: int
    item_count: int


class OrderPreviewItemOutput(BaseModel):
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: int
    total_price: int


class OrderPreviewOutput(BaseModel):
    confirmation_id: str
    restaurant_name: str
    items: list[OrderPreviewItemOutput]
    subtotal: int
    delivery_fee: int
    total: int
    eta_minutes: int
    requires_confirmation: bool
    expires_at: str


class OrderOutput(BaseModel):
    id: str
    restaurant_id: str
    status: str
    subtotal: int
    delivery_fee: int
    total: int
    delivery_address: str
    eta_minutes: int
