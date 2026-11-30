from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.health import HealthResponse
from app.services.health_service import HealthService
from app.services.storage_service import StorageService, get_storage_service

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health_check(
    db: Session = Depends(get_db),
    storage: StorageService = Depends(get_storage_service),
) -> HealthResponse:
    """Return service, database, and storage readiness status."""
    return HealthService(db=db, storage=storage).check()
