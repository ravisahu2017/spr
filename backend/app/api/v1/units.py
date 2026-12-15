from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models.unit import UnitStatus, UnitType
from app.db.models.user import User
from app.db.session import get_db
from app.models.unit import (
    ProjectUnitMatrixResponse,
    UnitCreateRequest,
    UnitFloorBatchCreateRequest,
    UnitHoldRequest,
    UnitResponse,
    UnitTransitionRequest,
    UnitUpdateRequest,
)
from app.services.unit_service import UnitService, to_unit_response

router = APIRouter(prefix="/units", tags=["units"])


@router.get("/projects/{project_id}", response_model=ProjectUnitMatrixResponse)
def get_project_unit_matrix(
    project_id: int,
    unit_status: UnitStatus | None = Query(default=None, alias="status"),
    unit_type: UnitType | None = Query(default=None),
    facing: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectUnitMatrixResponse:
    """Fetch color-coded floor-by-floor unit matrix (Owner & Accounts/Sales only)."""
    return UnitService(db).get_project_unit_matrix(
        project_id=project_id,
        user=current_user,
        status_filter=unit_status,
        unit_type_filter=unit_type,
        facing_filter=facing,
    )


@router.post(
    "/projects/{project_id}",
    response_model=UnitResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_unit(
    project_id: int,
    payload: UnitCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UnitResponse:
    """Register a sellable unit on a project floor."""
    unit = UnitService(db).create_unit(project_id, payload, current_user)
    return to_unit_response(unit)


@router.post(
    "/projects/{project_id}/batch",
    response_model=list[UnitResponse],
    status_code=status.HTTP_201_CREATED,
)
def batch_create_units(
    project_id: int,
    payload: UnitFloorBatchCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[UnitResponse]:
    """Batch-create sequentially numbered units on a project floor."""
    units = UnitService(db).batch_create_units(project_id, payload, current_user)
    return [to_unit_response(u) for u in units]


@router.patch("/{unit_id}", response_model=UnitResponse)
def update_unit(
    unit_id: int,
    payload: UnitUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UnitResponse:
    """Update unit dimensions, facing, or pricing."""
    unit = UnitService(db).update_unit(unit_id, payload, current_user)
    return to_unit_response(unit)


@router.delete("/{unit_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_unit(
    unit_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete an available unit from inventory."""
    UnitService(db).delete_unit(unit_id, current_user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{unit_id}/hold", response_model=UnitResponse)
def place_unit_hold(
    unit_id: int,
    payload: UnitHoldRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UnitResponse:
    """Place an available unit on soft token hold with auto-expiry."""
    unit = UnitService(db).place_hold(unit_id, payload, current_user)
    return to_unit_response(unit)


@router.post("/{unit_id}/release-hold", response_model=UnitResponse)
def release_unit_hold(
    unit_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UnitResponse:
    """Manually release an On Hold unit back to Available."""
    unit = UnitService(db).release_hold(unit_id, current_user)
    return to_unit_response(unit)


@router.post("/{unit_id}/transition", response_model=UnitResponse)
def transition_unit_status(
    unit_id: int,
    payload: UnitTransitionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UnitResponse:
    """Transition unit status (Available / On Hold / Booked / Sold)."""
    unit = UnitService(db).transition_status(unit_id, payload, current_user)
    return to_unit_response(unit)
