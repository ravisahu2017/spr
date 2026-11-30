from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.health import HealthResponse
from app.services.storage_service import StorageService


class HealthService:
    """Service checking database connectivity and storage availability."""

    def __init__(self, db: Session, storage: StorageService) -> None:
        self.db = db
        self.storage = storage

    def check(self) -> HealthResponse:
        db_status = "ok"
        try:
            self.db.execute(text("SELECT 1"))
        except Exception:
            db_status = "unavailable"

        storage_ready = self.storage.is_ready()
        overall = "ok" if db_status == "ok" and storage_ready else "degraded"
        return HealthResponse(
            status=overall,
            environment=settings.APP_ENV,
            database=db_status,
            storage_backend=settings.STORAGE_BACKEND,
            storage_ready=storage_ready,
        )
