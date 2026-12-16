from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models.faq_item import FaqModule
from app.db.models.user import User, UserRole
from app.db.session import get_db
from app.models.faq import FaqItemCreateRequest, FaqItemResponse, FaqItemUpdateRequest
from app.services.faq_service import FaqService, to_faq_response

router = APIRouter(prefix="/faqs", tags=["faqs"])


@router.get("", response_model=list[FaqItemResponse])
def list_faqs(
    q: str | None = Query(default=None, max_length=100),
    module: FaqModule | None = Query(default=None),
    include_inactive: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[FaqItemResponse]:
    """List Help & FAQ action guides visible to the signed-in user's role."""
    return FaqService(db).list_for_user(current_user, q, module, include_inactive)


@router.post("", response_model=FaqItemResponse, status_code=status.HTTP_201_CREATED)
def create_faq(
    payload: FaqItemCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FaqItemResponse:
    """Add a custom SOP / FAQ entry (Owner only)."""
    item = FaqService(db).create_faq(payload, current_user)
    return to_faq_response(item, UserRole.OWNER)


@router.patch("/{faq_id}", response_model=FaqItemResponse)
def update_faq(
    faq_id: int,
    payload: FaqItemUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FaqItemResponse:
    """Edit or deactivate an FAQ entry (Owner only)."""
    item = FaqService(db).update_faq(faq_id, payload, current_user)
    return to_faq_response(item, UserRole.OWNER)
