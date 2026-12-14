from datetime import date
from decimal import Decimal

from pydantic import BaseModel


class LowStockItem(BaseModel):
    product_id: int
    product_name: str
    warehouse_id: int
    warehouse_name: str
    quantity: int
    threshold: int


class DailySales(BaseModel):
    day: date
    bills: int
    revenue: Decimal


class RecentBill(BaseModel):
    invoice_number: str
    customer_name: str
    total: Decimal


class DashboardOut(BaseModel):
    total_products: int
    total_warehouses: int
    total_customers: int
    total_stock_units: int
    total_bills: int
    total_revenue: Decimal
    total_refunds: Decimal
    low_stock: list[LowStockItem]
    sales_last_7_days: list[DailySales]
    recent_bills: list[RecentBill]
