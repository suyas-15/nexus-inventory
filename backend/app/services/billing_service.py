import uuid
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.time import utcnow
from app.models import (AuditLog, Bill, BillItem, Inventory, Payment, Product,
                        StockMovement, User)
from app.schemas.billing import BillCreate

CENT = Decimal("0.01")


def create_bill(db: Session, customer: User, data: BillCreate) -> Bill:
    # Same product do baar aaye to quantity jod do
    wanted: dict[int, int] = {}
    for it in data.items:
        wanted[it.product_id] = wanted.get(it.product_id, 0) + it.quantity

    invoice = f"INV-{utcnow():%Y%m%d}-{uuid.uuid4().hex[:6].upper()}"

    try:
        bill = Bill(invoice_number=invoice, customer_id=customer.id,
                    customer_name=customer.name,  # snapshot
                    subtotal=Decimal("0"), discount_amount=Decimal("0"),
                    tax_amount=Decimal("0"), total=Decimal("0"), payment_status="paid")
        db.add(bill)
        db.flush()  # bill.id mil gayi, par abhi commit nahi hua

        subtotal = Decimal("0")
        raw_tax = Decimal("0")

        # Products hamesha sorted order mein lock hote hain, taaki do bills aapas mein atak na jayein
        for pid in sorted(wanted):
            qty = wanted[pid]
            product = db.get(Product, pid)
            if not product or not product.is_active:
                raise HTTPException(status_code=404, detail=f"Product {pid} not found")

            # FOR UPDATE: jab tak ye transaction chal rahi hai, doosra customer ye rows nahi badal sakta
            rows = db.scalars(
                select(Inventory)
                .where(Inventory.product_id == pid, Inventory.quantity > 0)
                .order_by(Inventory.warehouse_id)
                .with_for_update()
            ).all()
            if sum(r.quantity for r in rows) < qty:
                raise HTTPException(status_code=400,
                                    detail=f"Insufficient stock for {product.name}")

            remaining = qty
            for row in rows:
                if remaining == 0:
                    break
                take = min(row.quantity, remaining)
                row.quantity -= take
                db.add(StockMovement(
                    product_id=pid, warehouse_id=row.warehouse_id, change=-take,
                    movement_type="sale", balance_after=row.quantity,
                    reference=invoice, created_by=customer.id))
                remaining -= take

            line_total = (product.price * qty).quantize(CENT)
            db.add(BillItem(
                bill_id=bill.id, product_id=pid,
                product_name=product.name, sku=product.sku,  # snapshot
                quantity=qty, unit_price=product.price,      # price snapshot
                tax_percent=product.tax_percent, line_total=line_total))
            subtotal += line_total
            raw_tax += line_total * product.tax_percent / 100

        discount = Decimal("0")
        if subtotal > settings.discount_threshold:
            discount = (subtotal * settings.discount_percent / 100).quantize(CENT)

        # Discount ke baad bachi hui amount par hi tax lagta hai
        factor = (subtotal - discount) / subtotal if subtotal > 0 else Decimal("1")
        tax = (raw_tax * factor).quantize(CENT)
        total = subtotal - discount + tax

        bill.subtotal = subtotal
        bill.discount_amount = discount
        bill.tax_amount = tax
        bill.total = total

        db.add(Payment(bill_id=bill.id, method=data.payment_method,
                       amount=total, status="paid"))
        db.add(AuditLog(user_id=customer.id, action="create_bill", entity="bill",
                        entity_id=invoice, detail=f"total {total}"))
        db.commit()  # bill + items + stock + ledger + payment: sab ek saath
    except Exception:
        db.rollback()  # kuch bhi fail hua to aadha bill/stock update nahi bachega
        raise

    db.refresh(bill)
    return bill
