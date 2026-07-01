from pydantic import BaseModel

class CartItemSchema(BaseModel):
    product_id: int
    quantity: int = 1

class CartItemDetailSchema(BaseModel):
    product_id: int
    title: str
    price: float
    image_url: str | None
    quantity: int
    item_total_price: float

class DetailedCartResponseSchema(BaseModel):
    total_cart_price: float
    items: list[CartItemDetailSchema]
