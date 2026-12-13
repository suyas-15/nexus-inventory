from datetime import datetime

from pydantic import BaseModel, Field


class StockChange(BaseModel):
    product_id: int
    warehouse_id: int
    quantity: int = Field(gt=0)
    note: str | None = Field(default=None, max_length=255)


class TransferRequest(BaseModel):
    product_id: int
    from_warehouse_id: int
    to_warehouse_id: int
    quantity: int = Field(gt=0)
    note: str | None = Field(default=None, max_length=255)


class InventoryOut(BaseModel):
    product_id: int
    product_name: str
    sku: str
    warehouse_id: int
    warehouse_name: str
    quantity: int
    low_stock: bool


class MovementOut(BaseModel):
    id: int
    product_id: int
    warehouse_id: int
    change: int
    movement_type: str
    balance_after: int
    reference: str | None
    note: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
