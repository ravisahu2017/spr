import pytest
from pathlib import Path

from app.services.storage_service import LocalStorageService


@pytest.fixture
def local_storage(tmp_path: Path) -> LocalStorageService:
    """Provide an isolated temporary LocalStorageService per test."""
    return LocalStorageService(tmp_path / "media")
