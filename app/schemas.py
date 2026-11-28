from pydantic import BaseModel, EmailStr, ConfigDict, Field, field_validator, model_validator
from typing import Literal, Self
from datetime import datetime
import re
import phonenumbers
from phonenumbers import PhoneNumberFormat

DEFAULT_PHONE_REGION = "DZ"

def clean_text(value: str) -> str:
    return " ".join(value.strip().split())


def normalize_email(value: str) -> str:
    return str(value).strip().lower()


def normalize_phone(value: str) -> str:
    value = clean_text(value)
    try:
        parsed = phonenumbers.parse(value, DEFAULT_PHONE_REGION)
    except phonenumbers.NumberParseException as error:
        raise ValueError("Enter a valid phone number") from error

    if not phonenumbers.is_valid_number(parsed):
        raise ValueError("Enter a valid phone number")

    return phonenumbers.format_number(parsed, PhoneNumberFormat.E164)


def validate_name(value: str) -> str:
    value = clean_text(value)
    if len(value) < 2:
        raise ValueError("Name must contain at least 2 characters")
    if len(value) > 50:
        raise ValueError("Name cannot exceed 50 characters")
    if not any(character.isalpha() for character in value):
        raise ValueError("Name must contain letters")
    if any(character.isdigit() or (not character.isalpha() and character not in " '-.") for character in value):
        raise ValueError("Name may contain only letters, spaces, apostrophes, dots and hyphens")
    return value

class CategoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = clean_text(value)
        if len(value) < 2:
            raise ValueError("Category name must contain at least 2 characters")
        return value

class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str

class ProductCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    sku: str = Field(min_length=1, max_length=50)
    price: float = Field(gt=0, le=1_000_000)
    description: str | None = Field(default=None, max_length=1000)
    category_id: int = Field(gt=0)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = clean_text(value)
        if len(value) < 2:
            raise ValueError("Product name must contain at least 2 characters")
        return value

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = clean_text(value)
        return value or None

    @field_validator("sku")
    @classmethod
    def clean_sku(cls, value: str) -> str:
        value = clean_text(value).upper()
        if not re.fullmatch(r"[A-Z0-9][A-Z0-9_-]*", value):
            raise ValueError("SKU may contain only letters, numbers, hyphen and underscore")
        return value

class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    sku: str
    price: float
    description: str | None = None
    category_id: int

class InventoryCreate(BaseModel):
    product_id: int = Field(gt=0)
    quantity: int = Field(ge=0)
    min_stock: int = Field(ge=0)
    max_stock: int = Field(gt=0)

    @model_validator(mode="after")
    def validate_stock_levels(self) -> Self:
        if self.min_stock > self.max_stock:
            raise ValueError("min_stock cannot be greater than max_stock")
        if self.quantity > self.max_stock:
            raise ValueError("quantity cannot be greater than max_stock")
        return self

class InventoryResponse(BaseModel): 
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    quantity: int
    min_stock: int
    max_stock: int

class UserCreate(BaseModel):
    first_name: str = Field(min_length=2, max_length=50)
    last_name: str = Field(min_length=2, max_length=50)
    email: EmailStr
    phone: str = Field(min_length=7, max_length=32)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("first_name", "last_name")
    @classmethod
    def clean_names(cls, value: str) -> str:
        return validate_name(value)

    @field_validator("email")
    @classmethod
    def clean_email(cls, value: str) -> str:
        return normalize_email(value)

    @field_validator("phone")
    @classmethod
    def clean_phone(cls, value: str) -> str:
        return normalize_phone(value)

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if value.strip() != value:
            raise ValueError("Password cannot start or end with whitespace")
        if value.lower() in {"password", "12345678", "qwerty123"}:
            raise ValueError("Password is too common")
        if not any(character.islower() for character in value):
            raise ValueError("Password must contain a lowercase letter")
        if not any(character.isupper() for character in value):
            raise ValueError("Password must contain an uppercase letter")
        if not any(character.isdigit() for character in value):
            raise ValueError("Password must contain a digit")
        return value

class ClientCreate(UserCreate):
    shipping_address: str = Field(min_length=5, max_length=300)

    @field_validator("shipping_address")
    @classmethod
    def clean_address(cls, value: str) -> str:
        value = clean_text(value)
        if len(value) < 5:
            raise ValueError("Shipping address must contain at least 5 characters")
        return value

class ClientRespond(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id : int
    first_name: str
    last_name: str
    email: EmailStr
    phone: str
    shipping_address : str | None = None

class SellerCreate( UserCreate ):
    store_name: str = Field(min_length=2, max_length=150)
    store_logo: str | None = Field(default=None, max_length=500)

    @field_validator("store_name")
    @classmethod
    def clean_store_name(cls, value: str) -> str:
        value = clean_text(value)
        if len(value) < 2:
            raise ValueError("Store name must contain at least 2 characters")
        return value

    @field_validator("store_logo")
    @classmethod
    def clean_store_logo(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = clean_text(value)
        if value and not re.match(r"https?://", value, re.IGNORECASE):
            raise ValueError("store_logo must be an HTTP or HTTPS URL")
        return value or None

class SellerRespond(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    first_name: str
    last_name: str
    email: EmailStr
    phone: str
    store_name: str
    store_logo: str | None = None

class LoginRequest(BaseModel):
    email: EmailStr | None = None
    phone: str | None = Field(default=None, min_length=7, max_length=32)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def clean_email(cls, value: str | None) -> str | None:
        return normalize_email(value) if value is not None else None

    @field_validator("phone")
    @classmethod
    def clean_phone(cls, value: str | None) -> str | None:
        return normalize_phone(value) if value is not None else None

    @model_validator(mode="after")
    def require_email_or_phone(self) -> Self:
        if bool(self.email) == bool(self.phone):
            raise ValueError("Provide exactly one of email or phone.")
        return self

class Payload(BaseModel):
    sub: str
    role: str
    exp: datetime


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=32, max_length=256)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int

