from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models.user import User
from app.db.session import get_db
from app.models.approval import (
    ApprovalQueueResponse,
    BatchApproveRequest,
    BatchApproveResponse,
    BatchPayRequest,
    BatchPayResponse,
)
from app.services.approval_service import ApprovalService

router = APIRouter(prefix="/approvals", tags=["approvals"])


def _parse_project_ids(raw: str | None) -> list[int] | None:
    if not raw or not raw.strip():
        return None
    ids: list[int] = []
    for part in raw.split(","):
        piece = part.strip()
        if not piece:
            continue
        if not piece.isdigit() or int(piece) <= 0:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="project_ids must be a comma-separated list of positive integers.",
            )
        ids.append(int(piece))
    return ids or None


@router.get("/bills", response_model=ApprovalQueueResponse)
def list_payment_approval_queue(
    project_ids: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApprovalQueueResponse:
    """List combined Contractor & Material Supplier bills across selected projects (Owner / Project Owner only)."""
    parsed_ids = _parse_project_ids(project_ids)
    return ApprovalService(db).list_queue(current_user, project_ids=parsed_ids)


@router.post("/batch-approve", response_model=BatchApproveResponse)
def batch_approve_bills(
    payload: BatchApproveRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BatchApproveResponse:
    """Approve multiple Contractor and Material Supplier bills across projects in one action (Owner / Project Owner only)."""
    return ApprovalService(db).batch_approve(payload, current_user)


@router.post("/batch-pay", response_model=BatchPayResponse)
def batch_pay_vendor_or_contractor(
    payload: BatchPayRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BatchPayResponse:
    """Record one consolidated Cheque/UTR payout across multiple approved bills of a single Vendor/Contractor (Owner / Project Owner only)."""
    return ApprovalService(db).batch_pay(payload, current_user)
