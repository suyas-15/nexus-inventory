from decimal import Decimal

from pydantic import BaseModel, Field


class ProductCreate(BaseModel):
    sku: str = Field(min_length=2, max_length=50)
    name: str = Field(min_length=2, max_length=150)
    description: str = Field(default="", max_length=500)
    category: str = Field(default="General", max_length=80)
    price: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    tax_percent: Decimal = Field(default=Decimal("18"), ge=0, le=100)


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    category: str | None = Field(default=None, max_length=80)
    price: Decimal | None = Field(default=None, ge=0)
    tax_percent: Decimal | None = Field(default=None, ge=0, le=100)


class ProductOut(BaseModel):
    id: int
    sku: str
    name: str
    description: str
    category: str
    price: Decimal
    tax_percent: Decimal
    is_active: bool

    model_config = {"from_attributes": True}
