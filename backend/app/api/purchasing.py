from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models import PurchaseOrder, Supplier, User
from app.schemas.purchasing import POCreate, POOut, SupplierCreate, SupplierOut
from app.services import purchasing_service as svc
from app.services.inventory_service import check_warehouse_access

router = APIRouter(tags=["Purchasing"])
staff = require_roles("admin", "employee")
admin_only = require_roles("admin")


@router.get("/suppliers", response_model=list[SupplierOut])
def list_suppliers(db: Session = Depends(get_db), user: User = Depends(staff)):
    return db.scalars(select(Supplier).where(Supplier.is_active.is_(True)).order_by(Supplier.id)).all()


@router.post("/suppliers", response_model=SupplierOut, status_code=201)
def create_supplier(data: SupplierCreate, db: Session = Depends(get_db),
                    admin: User = Depends(admin_only)):
    sup = Supplier(name=data.name, phone=data.phone, email=data.email)
    db.add(sup)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Supplier name already exists")
    db.refresh(sup)
    return sup


@router.post("/purchase-orders", response_model=POOut, status_code=201)
def create_purchase_order(data: POCreate, db: Session = Depends(get_db),
                          admin: User = Depends(admin_only)):
    return svc.create_po(db, admin, data)


@router.get("/purchase-orders", response_model=list[POOut])
def list_purchase_orders(db: Session = Depends(get_db), user: User = Depends(staff)):
    q = select(PurchaseOrder)
    if user.role.name == "employee":  # employee ko sirf apne warehouse ke orders
        q = q.where(PurchaseOrder.warehouse_id == (user.warehouse_id or -1))
    return db.scalars(q.order_by(PurchaseOrder.id.desc()).limit(100)).all()


@router.get("/purchase-orders/{po_id}", response_model=POOut)
def get_purchase_order(po_id: int, db: Session = Depends(get_db), user: User = Depends(staff)):
    po = db.get(PurchaseOrder, po_id)
    if not po:
        raise HTTPException(status_code=404, detail="Purchase order not found")
    check_warehouse_access(user, po.warehouse_id)
    return po


@router.post("/purchase-orders/{po_id}/receive", response_model=POOut)
def receive_purchase_order(po_id: int, db: Session = Depends(get_db), user: User = Depends(staff)):
    return svc.receive_po(db, user, po_id)


@router.post("/purchase-orders/{po_id}/cancel", response_model=POOut)
def cancel_purchase_order(po_id: int, db: Session = Depends(get_db),
                          admin: User = Depends(admin_only)):
    return svc.cancel_po(db, admin, po_id)
