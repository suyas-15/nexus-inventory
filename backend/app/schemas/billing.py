from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


class BillItemIn(BaseModel):
    product_id: int
    quantity: int = Field(gt=0, le=10000)


class BillCreate(BaseModel):
    items: list[BillItemIn] = Field(min_length=1, max_length=50)
    payment_method: Literal["cash", "card", "upi"] = "cash"


class BillItemOut(BaseModel):
    product_id: int
    product_name: str
    sku: str
    quantity: int
    unit_price: Decimal
    tax_percent: Decimal
    line_total: Decimal

    model_config = {"from_attributes": True}


class BillOut(BaseModel):
    id: int
    invoice_number: str
    customer_id: int
    customer_name: str
    subtotal: Decimal
    discount_amount: Decimal
    tax_amount: Decimal
    total: Decimal
    payment_status: str
    created_at: datetime
    items: list[BillItemOut]

    model_config = {"from_attributes": True}
