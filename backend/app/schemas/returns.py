from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class ReturnCreate(BaseModel):
    bill_id: int
    product_id: int
    warehouse_id: int
    quantity: int = Field(gt=0, le=10000)
    reason: str = Field(default="", max_length=255)


class ReturnOut(BaseModel):
    id: int
    bill_id: int
    product_id: int
    warehouse_id: int
    quantity: int
    refund_amount: Decimal
    reason: str
    created_at: datetime

    model_config = {"from_attributes": True}
