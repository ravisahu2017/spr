from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from app.db.session import get_db
from app.main import app
from app.services.health_service import HealthService
from app.services.storage_service import LocalStorageService, get_storage_service


def test_health_service_ok(local_storage: LocalStorageService) -> None:
    mock_db = MagicMock()
    result = HealthService(db=mock_db, storage=local_storage).check()

    assert result.status == "ok"
    assert result.database == "ok"
    assert result.storage_ready is True
    mock_db.execute.assert_called_once()


def test_health_service_degraded_when_db_fails(local_storage: LocalStorageService) -> None:
    mock_db = MagicMock()
    mock_db.execute.side_effect = RuntimeError("db down")
    result = HealthService(db=mock_db, storage=local_storage).check()

    assert result.status == "degraded"
    assert result.database == "unavailable"


def test_health_endpoint_with_overrides(local_storage: LocalStorageService) -> None:
    mock_db = MagicMock()
    app.dependency_overrides[get_db] = lambda: mock_db
    app.dependency_overrides[get_storage_service] = lambda: local_storage
    try:
        client = TestClient(app)
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "ok"
        assert body["database"] == "ok"
        assert body["storage_ready"] is True
    finally:
        app.dependency_overrides.clear()
