from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditLog, Inventory, Product, StockMovement, User, Warehouse


def check_warehouse_access(user: User, warehouse_id: int) -> None:
    """Employee sirf apne assigned warehouse par kaam kar sakta hai."""
    if user.role.name == "employee" and user.warehouse_id != warehouse_id:
        raise HTTPException(status_code=403, detail="Not your warehouse")


def _validate(db: Session, product_id: int, warehouse_id: int) -> None:
    product = db.get(Product, product_id)
    if not product or not product.is_active:
        raise HTTPException(status_code=404, detail="Product not found")
    if not db.get(Warehouse, warehouse_id):
        raise HTTPException(status_code=404, detail="Warehouse not found")


def _lock_row(db: Session, product_id: int, warehouse_id: int) -> Inventory | None:
    # FOR UPDATE: jab tak transaction chal rahi hai, doosra user is row ko nahi badal sakta
    return db.scalar(
        select(Inventory)
        .where(Inventory.product_id == product_id, Inventory.warehouse_id == warehouse_id)
        .with_for_update()
    )


def _apply_change(db: Session, product_id: int, warehouse_id: int, change: int,
                  movement_type: str, user: User, reference: str | None, note: str | None) -> Inventory:
    inv = _lock_row(db, product_id, warehouse_id)
    if inv is None:
        if change < 0:
            raise HTTPException(status_code=400, detail="Insufficient stock")
        inv = Inventory(product_id=product_id, warehouse_id=warehouse_id, quantity=0)
        db.add(inv)
        db.flush()
    new_qty = inv.quantity + change
    if new_qty < 0:
        raise HTTPException(status_code=400, detail="Insufficient stock")
    inv.quantity = new_qty
    db.add(StockMovement(
        product_id=product_id, warehouse_id=warehouse_id, change=change,
        movement_type=movement_type, balance_after=new_qty,
        reference=reference, note=note, created_by=user.id,
    ))
    return inv


def stock_in(db: Session, user: User, product_id: int, warehouse_id: int, qty: int, note: str | None):
    check_warehouse_access(user, warehouse_id)
    _validate(db, product_id, warehouse_id)
    inv = _apply_change(db, product_id, warehouse_id, qty, "stock_in", user, None, note)
    db.add(AuditLog(user_id=user.id, action="stock_in", entity="inventory",
                    entity_id=f"{product_id}:{warehouse_id}", detail=f"+{qty}"))
    db.commit()
    return inv


def stock_out(db: Session, user: User, product_id: int, warehouse_id: int, qty: int, note: str | None):
    check_warehouse_access(user, warehouse_id)
    _validate(db, product_id, warehouse_id)
    inv = _apply_change(db, product_id, warehouse_id, -qty, "stock_out", user, None, note)
    db.add(AuditLog(user_id=user.id, action="stock_out", entity="inventory",
                    entity_id=f"{product_id}:{warehouse_id}", detail=f"-{qty}"))
    db.commit()
    return inv


def transfer(db: Session, user: User, product_id: int, from_wh: int, to_wh: int,
             qty: int, note: str | None):
    if from_wh == to_wh:
        raise HTTPException(status_code=400, detail="Source and destination must be different")
    check_warehouse_access(user, from_wh)  # employee sirf apne warehouse se bhej sakta hai
    _validate(db, product_id, from_wh)
    _validate(db, product_id, to_wh)
    try:
        # Dono rows hamesha same order mein lock hoti hain, taaki do transfers aapas mein atak na jayein
        for wid in sorted([from_wh, to_wh]):
            _lock_row(db, product_id, wid)
        ref = f"TRF-{product_id}-{from_wh}-{to_wh}"
        _apply_change(db, product_id, from_wh, -qty, "transfer_out", user, ref, note)
        _apply_change(db, product_id, to_wh, qty, "transfer_in", user, ref, note)
        db.add(AuditLog(user_id=user.id, action="transfer", entity="inventory",
                        entity_id=f"{product_id}:{from_wh}->{to_wh}", detail=f"{qty} units"))
        db.commit()  # dono warehouses ka update ek saath
    except Exception:
        db.rollback()  # beech mein kuch fail hua to aadha transfer nahi
        raise
