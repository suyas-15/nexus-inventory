from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models import BillReturn, User
from app.schemas.returns import ReturnCreate, ReturnOut
from app.services.returns_service import create_return

router = APIRouter(prefix="/returns", tags=["Returns"])


@router.post("", response_model=ReturnOut, status_code=201)
def process_return(data: ReturnCreate, db: Session = Depends(get_db),
                   admin: User = Depends(require_roles("admin"))):
    return create_return(db, admin, data)


@router.get("", response_model=list[ReturnOut])
def list_returns(db: Session = Depends(get_db), admin: User = Depends(require_roles("admin"))):
    return db.scalars(select(BillReturn).order_by(BillReturn.id.desc()).limit(100)).all()
