from pydantic import BaseModel

class ProductCreateSchema(BaseModel):
    title: str
    description: str | None = None
    price: float
    stock: int = 0
    image_url: str | None = None

class ProductResponseSchema(ProductCreateSchema):
    id: int

    class Config:
        from_attributes = True
