from pydantic import BaseModel, EmailStr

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
    password: str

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

