import uuid

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.time import utcnow
from app.models import (AuditLog, Product, PurchaseOrder, PurchaseOrderItem,
                        Supplier, User, Warehouse)
from app.schemas.purchasing import POCreate
from app.services.inventory_service import _apply_change, check_warehouse_access


def create_po(db: Session, user: User, data: POCreate) -> PurchaseOrder:
    supplier = db.get(Supplier, data.supplier_id)
    if not supplier or not supplier.is_active:
        raise HTTPException(status_code=404, detail="Supplier not found")
    if not db.get(Warehouse, data.warehouse_id):
        raise HTTPException(status_code=404, detail="Warehouse not found")

    ids = [i.product_id for i in data.items]
    if len(ids) != len(set(ids)):
        raise HTTPException(status_code=400, detail="Same product repeated in order")
    for pid in ids:
        product = db.get(Product, pid)
        if not product or not product.is_active:
            raise HTTPException(status_code=404, detail=f"Product {pid} not found")

    po_number = f"PO-{utcnow():%Y%m%d}-{uuid.uuid4().hex[:6].upper()}"
    try:
        po = PurchaseOrder(po_number=po_number, supplier_id=supplier.id,
                           warehouse_id=data.warehouse_id, status="ordered",
                           created_by=user.id)
        db.add(po)
        db.flush()
        for it in data.items:
            db.add(PurchaseOrderItem(order_id=po.id, product_id=it.product_id,
                                     quantity=it.quantity, unit_cost=it.unit_cost))
        db.add(AuditLog(user_id=user.id, action="create_po", entity="purchase_order",
                        entity_id=po_number))
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(po)
    return po


def _locked_po(db: Session, po_id: int) -> PurchaseOrder:
    # FOR UPDATE: do log ek hi order ko ek saath receive/cancel na kar sakein
    po = db.scalar(select(PurchaseOrder).where(PurchaseOrder.id == po_id).with_for_update())
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found")
    return po


def receive_po(db: Session, user: User, po_id: int) -> PurchaseOrder:
    try:
        po = _locked_po(db, po_id)
        check_warehouse_access(user, po.warehouse_id)
        if po.status != "ordered":
            raise HTTPException(status_code=400, detail=f"Order already {po.status}")
        # Saare items ka stock + ledger entry + status change: ek hi transaction
        for item in sorted(po.items, key=lambda i: i.product_id):
            _apply_change(db, item.product_id, po.warehouse_id, item.quantity,
                          "purchase_in", user, po.po_number, None)
        po.status = "received"
        po.received_at = utcnow()
        db.add(AuditLog(user_id=user.id, action="receive_po", entity="purchase_order",
                        entity_id=po.po_number))
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(po)
    return po


def cancel_po(db: Session, user: User, po_id: int) -> PurchaseOrder:
    try:
        po = _locked_po(db, po_id)
        if po.status != "ordered":
            raise HTTPException(status_code=400, detail=f"Order already {po.status}")
        po.status = "cancelled"
        db.add(AuditLog(user_id=user.id, action="cancel_po", entity="purchase_order",
                        entity_id=po.po_number))
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(po)
    return po
