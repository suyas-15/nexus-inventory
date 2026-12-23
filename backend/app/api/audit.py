from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.models import AuditLog, User
from app.schemas.audit import AuditOut

router = APIRouter(prefix="/audit-logs", tags=["Audit"])


@router.get("", response_model=list[AuditOut])
def list_audit_logs(action: str | None = None, limit: int = Query(100, ge=1, le=500),
                    db: Session = Depends(get_db),
                    admin: User = Depends(require_roles("admin"))):
    q = select(AuditLog)
    if action:
        q = q.where(AuditLog.action == action)
    return db.scalars(q.order_by(AuditLog.id.desc()).limit(limit)).all()
