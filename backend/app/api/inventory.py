from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models import Inventory, Product, StockMovement, User, Warehouse
from app.schemas.inventory import InventoryOut, MovementOut, StockChange, TransferRequest
from app.services import inventory_service as svc

router = APIRouter(tags=["Inventory"])
staff = require_roles("admin", "employee")


def _view(db: Session, inv: Inventory) -> InventoryOut:
    product = db.get(Product, inv.product_id)
    wh = db.get(Warehouse, inv.warehouse_id)
    return InventoryOut(
        product_id=inv.product_id, product_name=product.name, sku=product.sku,
        warehouse_id=inv.warehouse_id, warehouse_name=wh.name, quantity=inv.quantity,
        low_stock=inv.quantity <= inv.low_stock_threshold,
    )


@router.get("/inventory", response_model=list[InventoryOut])
def list_inventory(warehouse_id: int | None = None, db: Session = Depends(get_db),
                   user: User = Depends(staff)):
    q = select(Inventory)
    if user.role.name == "employee":
        warehouse_id = user.warehouse_id  # employee ko sirf apna warehouse dikhega
        if warehouse_id is None:
            return []
    if warehouse_id is not None:
        q = q.where(Inventory.warehouse_id == warehouse_id)
    rows = db.scalars(q.order_by(Inventory.warehouse_id, Inventory.product_id)).all()
    return [_view(db, r) for r in rows]


@router.post("/stock/in", response_model=InventoryOut)
def stock_in(data: StockChange, db: Session = Depends(get_db), user: User = Depends(staff)):
    inv = svc.stock_in(db, user, data.product_id, data.warehouse_id, data.quantity, data.note)
    return _view(db, inv)


@router.post("/stock/out", response_model=InventoryOut)
def stock_out(data: StockChange, db: Session = Depends(get_db), user: User = Depends(staff)):
    inv = svc.stock_out(db, user, data.product_id, data.warehouse_id, data.quantity, data.note)
    return _view(db, inv)


@router.post("/stock/transfer")
def stock_transfer(data: TransferRequest, db: Session = Depends(get_db), user: User = Depends(staff)):
    svc.transfer(db, user, data.product_id, data.from_warehouse_id,
                 data.to_warehouse_id, data.quantity, data.note)
    return {"message": "Transfer completed"}


@router.get("/stock/movements", response_model=list[MovementOut])
def movements(product_id: int | None = None, warehouse_id: int | None = None,
              db: Session = Depends(get_db), user: User = Depends(staff)):
    q = select(StockMovement)
    if user.role.name == "employee":
        warehouse_id = user.warehouse_id if user.warehouse_id is not None else -1
    if product_id is not None:
        q = q.where(StockMovement.product_id == product_id)
    if warehouse_id is not None:
        q = q.where(StockMovement.warehouse_id == warehouse_id)
    return db.scalars(q.order_by(StockMovement.id.desc()).limit(100)).all()
