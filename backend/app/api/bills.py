from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models import Bill, User
from app.schemas.billing import BillCreate, BillOut
from app.services.billing_service import create_bill
from app.services.receipt_service import build_receipt_pdf

router = APIRouter(prefix="/bills", tags=["Billing"])


def _get_allowed_bill(db: Session, bill_id: int, user: User) -> Bill:
    if user.role.name not in ("customer", "admin"):
        raise HTTPException(status_code=403, detail="Not enough permissions")
    bill = db.get(Bill, bill_id)
    # Doosre ka bill ho to 404, taaki pata hi na chale ki wo exist karta hai
    if not bill or (user.role.name == "customer" and bill.customer_id != user.id):
        raise HTTPException(status_code=404, detail="Bill not found")
    return bill


@router.post("", response_model=BillOut, status_code=201)
def purchase(data: BillCreate, db: Session = Depends(get_db),
             customer: User = Depends(require_roles("customer"))):
    return create_bill(db, customer, data)


@router.get("", response_model=list[BillOut])
def list_bills(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role.name not in ("customer", "admin"):
        raise HTTPException(status_code=403, detail="Not enough permissions")
    q = select(Bill)
    if user.role.name == "customer":
        q = q.where(Bill.customer_id == user.id)  # customer sirf apne bills
    return db.scalars(q.order_by(Bill.id.desc()).limit(100)).all()


@router.get("/{bill_id}", response_model=BillOut)
def get_bill(bill_id: int, db: Session = Depends(get_db),
             user: User = Depends(get_current_user)):
    return _get_allowed_bill(db, bill_id, user)


@router.get("/{bill_id}/receipt")
def receipt(bill_id: int, db: Session = Depends(get_db),
            user: User = Depends(get_current_user)):
    bill = _get_allowed_bill(db, bill_id, user)
    pdf_bytes = build_receipt_pdf(bill)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{bill.invoice_number}.pdf"'},
    )
