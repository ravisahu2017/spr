from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models.master_option import MasterCategory
from app.db.models.user import User
from app.db.session import get_db
from app.models.master import (
    MasterOptionCreateRequest,
    MasterOptionResponse,
    MasterOptionUpdateRequest,
)
from app.services.master_service import MasterService

router = APIRouter(prefix="/masters", tags=["masters"])


@router.get("/options", response_model=list[MasterOptionResponse])
def list_master_options(
    category: MasterCategory | None = Query(default=None),
    include_inactive: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[MasterOptionResponse]:
    """List configurable ERP dropdown options."""
    return MasterService(db).list_options(category, include_inactive, current_user)


@router.post(
    "/options",
    response_model=MasterOptionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_master_option(
    payload: MasterOptionCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MasterOptionResponse:
    """Create a dropdown option in a master category (Owner only)."""
    return MasterService(db).create_option(payload, current_user)


@router.patch("/options/{option_id}", response_model=MasterOptionResponse)
def update_master_option(
    option_id: int,
    payload: MasterOptionUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MasterOptionResponse:
    """Edit, reorder, or activate/deactivate a dropdown option (Owner only)."""
    return MasterService(db).update_option(option_id, payload, current_user)


@router.delete("/options/{option_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_master_option(
    option_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Delete an unused dropdown option (Owner only)."""
    MasterService(db).delete_option(option_id, current_user)
