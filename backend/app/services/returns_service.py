from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import AuditLog, Bill, BillItem, BillReturn, Payment, User, Warehouse
from app.schemas.returns import ReturnCreate
from app.services.inventory_service import _apply_change

CENT = Decimal("0.01")


def create_return(db: Session, admin: User, data: ReturnCreate) -> BillReturn:
    try:
        # Bill row lock: ek hi bill par do returns ek saath nahi chalenge
        bill = db.scalar(select(Bill).where(Bill.id == data.bill_id).with_for_update())
        if not bill:
            raise HTTPException(status_code=404, detail="Bill not found")
        item = db.scalar(select(BillItem).where(
            BillItem.bill_id == bill.id, BillItem.product_id == data.product_id))
        if not item:
            raise HTTPException(status_code=404, detail="Product not in this bill")
        if not db.get(Warehouse, data.warehouse_id):
            raise HTTPException(status_code=404, detail="Warehouse not found")

        already = db.scalar(select(func.coalesce(func.sum(BillReturn.quantity), 0)).where(
            BillReturn.bill_id == bill.id, BillReturn.product_id == data.product_id)) or 0
        left = item.quantity - int(already)
        if data.quantity > left:
            raise HTTPException(status_code=400,
                                detail=f"Only {left} unit(s) can still be returned")

        # Refund = unit price x qty, bill ka discount ratio ghatakar, phir GST (billing jaisa hi)
        disc_ratio = bill.discount_amount / bill.subtotal if bill.subtotal > 0 else Decimal("0")
        refund = (item.unit_price * data.quantity * (1 - disc_ratio)
                  * (1 + item.tax_percent / 100)).quantize(CENT)

        _apply_change(db, item.product_id, data.warehouse_id, data.quantity,
                      "return", admin, bill.invoice_number, data.reason or None)
        ret = BillReturn(bill_id=bill.id, product_id=item.product_id,
                         warehouse_id=data.warehouse_id, quantity=data.quantity,
                         refund_amount=refund, reason=data.reason, created_by=admin.id)
        db.add(ret)
        method = bill.payments[0].method if bill.payments else "cash"
        db.add(Payment(bill_id=bill.id, method=method, amount=-refund, status="refunded"))
        db.flush()

        bought = db.scalar(select(func.sum(BillItem.quantity)).where(BillItem.bill_id == bill.id))
        returned = db.scalar(select(func.sum(BillReturn.quantity)).where(BillReturn.bill_id == bill.id))
        bill.payment_status = "refunded" if returned == bought else "partially_refunded"

        db.add(AuditLog(user_id=admin.id, action="return", entity="bill",
                        entity_id=bill.invoice_number, detail=f"{data.quantity} unit, refund {refund}"))
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(ret)
    return ret
