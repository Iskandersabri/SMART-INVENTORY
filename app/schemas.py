from pydantic import BaseModel, EmailStr, model_validator, AwareDatetime, Field
from typing import Self
from datetime import datetime, timezone

class CategoryCreate(BaseModel):
    name: str

class CategoryResponse(BaseModel):
    id: int
    name: str

    class Config: 
        from_attributes = True

class ProductCreate(BaseModel):
    name: str
    sku: str
    price: float
    description: str
    category_id: int

class ProductResponse(BaseModel):
    id: int
    name: str
    sku: str
    price: float
    description: str
    category_id: int

    class Config: 
        from_attributes = True

class InventoryCreate(BaseModel):
    product_id: int
    quantity: int
    min_stock: int
    max_stock: int

class InventoryResponse(BaseModel): 
    id: int
    product_id: int
    quantity: int
    min_stock: int
    max_stock: int

    class Config:  
        from_attributes = True

class UserCreate(BaseModel):
    first_name: str
    last_name: str
    email: EmailStr
    phone: str
    password: str = Field(..., min_length=8)

class ClientCreate(UserCreate):
    shipping_address: str

class ClientRespond(BaseModel):
    id : int
    first_name: str
    last_name: str
    email: EmailStr
    phone: str
    shipping_address : str | None = None

    class config:
        from_attributes = True

class SellerCreate( UserCreate ):
    store_name: str
    store_logo: str | None = None

class SellerRespond (UserCreate):
    id: int
    first_name: str
    last_name: str
    email: EmailStr
    phone: str
    store_name: str
    store_logo: str | None = None

    class config:
        from_attributes = True

class LoginRequest(BaseModel):
    email: EmailStr | None = None
    phone: str | None = Field(default=None, min_length=7, max_length=20)
    password: str = Field(..., min_length=8)

    @model_validator(mode="after")
    def require_email_or_phone(self) -> Self:
        if not self.email and not self.phone:
            raise ValueError("Either email or phone must be provided.")
        return self

class Payload( BaseModel):
    sub: str
    role: str
    exp: datetime

