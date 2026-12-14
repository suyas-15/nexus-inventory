from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, EmailStr, Field


class SupplierCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    phone: str = Field(default="", max_length=20)
    email: EmailStr | None = None


class SupplierOut(BaseModel):
    id: int
    name: str
    phone: str
    email: str | None

    model_config = {"from_attributes": True}


class POItemIn(BaseModel):
    product_id: int
    quantity: int = Field(gt=0, le=100000)
    unit_cost: Decimal = Field(ge=0, max_digits=12, decimal_places=2)


class POCreate(BaseModel):
    supplier_id: int
    warehouse_id: int
    items: list[POItemIn] = Field(min_length=1, max_length=50)


class POItemOut(BaseModel):
    product_id: int
    quantity: int
    unit_cost: Decimal

    model_config = {"from_attributes": True}


class POOut(BaseModel):
    id: int
    po_number: str
    supplier_id: int
    warehouse_id: int
    status: str
    created_at: datetime
    received_at: datetime | None
    total_cost: Decimal
    items: list[POItemOut]

    model_config = {"from_attributes": True}
