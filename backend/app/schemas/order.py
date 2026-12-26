
from pydantic import BaseModel, Field, ConfigDict

class OrderPreviewItemResponse(BaseModel):
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: int
    total_price: int


class OrderPreviewRequest(BaseModel):
    delivery_address: str | None = Field(
        default=None,
        min_length=5,
        max_length=500,
    )
    delivery_lat: float | None = Field(
        default=None,
        ge=-90,
        le=90,
    )
    delivery_lng: float | None = Field(
        default=None,
        ge=-180,
        le=180,
    )


class OrderPreviewResponse(BaseModel):
    confirmation_id: str
    restaurant_name: str
    items: list[OrderPreviewItemResponse]
    subtotal: int
    delivery_fee: int
    total: int
    eta_minutes: int
    requires_confirmation: bool
    expires_at: str


class PlaceOrderRequest(BaseModel):
    confirmation_id: str
    confirmed: bool = False
    high_value_confirmed: bool = False


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    restaurant_id: str
    status: str
    subtotal: int
    delivery_fee: int
    total: int
    delivery_address: str
    eta_minutes: int
