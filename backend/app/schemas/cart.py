
from pydantic import BaseModel, Field, ConfigDict


class AddCartItemRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=50)


class UpdateCartItemRequest(BaseModel):
    quantity: int = Field(ge=1, le=50)


class CartItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    dish_id: str
    quantity: int
    dish_name: str
    unit_price: int
    total_price: int


class CartResponse(BaseModel):
    items: list[CartItemResponse]
    subtotal: int
    item_count: int
