from datetime import timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.time import utcnow
from app.models import Bill, BillReturn, Inventory, Product, Role, User, Warehouse
from app.schemas.dashboard import DailySales, DashboardOut, LowStockItem, RecentBill

IST = ZoneInfo("Asia/Kolkata")


def build_dashboard(db: Session) -> DashboardOut:
    total_products = db.scalar(
        select(func.count()).select_from(Product).where(Product.is_active.is_(True))) or 0
    total_warehouses = db.scalar(select(func.count()).select_from(Warehouse)) or 0
    total_customers = db.scalar(
        select(func.count()).select_from(User).join(Role, User.role_id == Role.id)
        .where(Role.name == "customer")) or 0
    total_stock = db.scalar(select(func.coalesce(func.sum(Inventory.quantity), 0))) or 0
    total_bills = db.scalar(select(func.count()).select_from(Bill)) or 0
    gross = db.scalar(select(func.coalesce(func.sum(Bill.total), 0))) or Decimal("0")
    total_refunds = db.scalar(select(func.coalesce(func.sum(BillReturn.refund_amount), 0))) or Decimal("0")
    total_revenue = gross - total_refunds  # refund ke baad net revenue

    low_rows = db.execute(
        select(Inventory, Product, Warehouse)
        .join(Product, Inventory.product_id == Product.id)
        .join(Warehouse, Inventory.warehouse_id == Warehouse.id)
        .where(Inventory.quantity <= Inventory.low_stock_threshold, Product.is_active.is_(True))
        .order_by(Inventory.quantity)
    ).all()
    low_stock = [
        LowStockItem(product_id=p.id, product_name=p.name, warehouse_id=w.id,
                     warehouse_name=w.name, quantity=inv.quantity,
                     threshold=inv.low_stock_threshold)
        for inv, p, w in low_rows
    ]

    # Pichhle 7 din (aaj ko milakar), India time ke hisaab se
    today = utcnow().astimezone(IST).date()
    start_day = today - timedelta(days=6)
    start_dt = utcnow() - timedelta(days=8)  # thoda extra, neeche IST date se chhaanenge
    bills = db.scalars(select(Bill).where(Bill.created_at >= start_dt)).all()
    buckets = {start_day + timedelta(days=i): [0, Decimal("0")] for i in range(7)}
    for b in bills:
        d = b.created_at.astimezone(IST).date()
        if d in buckets:
            buckets[d][0] += 1
            buckets[d][1] += b.total
    sales = [DailySales(day=d, bills=v[0], revenue=v[1]) for d, v in buckets.items()]

    recent = db.scalars(select(Bill).order_by(Bill.id.desc()).limit(5)).all()
    recent_bills = [RecentBill(invoice_number=b.invoice_number,
                               customer_name=b.customer_name, total=b.total) for b in recent]

    return DashboardOut(
        total_products=total_products, total_warehouses=total_warehouses,
        total_customers=total_customers, total_stock_units=int(total_stock),
        total_bills=total_bills, total_revenue=total_revenue, total_refunds=total_refunds,
        low_stock=low_stock, sales_last_7_days=sales, recent_bills=recent_bills,
    )
