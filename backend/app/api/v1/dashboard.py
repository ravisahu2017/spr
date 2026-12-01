from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models.user import User
from app.db.session import get_db
from app.models.dashboard import OwnerDashboardResponse
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/owner", response_model=OwnerDashboardResponse)
def get_owner_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OwnerDashboardResponse:
    """Return Phase 1 executive Owner Dashboard across all Ghaziabad projects."""
    return DashboardService(db).get_owner_dashboard(current_user)
