from abc import ABC, abstractmethod
from pathlib import Path
from uuid import uuid4

from app.core.config import settings


class StorageService(ABC):
    """Abstract storage interface so local Docker volumes and cloud buckets swap cleanly."""

    @abstractmethod
    def save_bytes(self, category: str, filename: str, data: bytes) -> str:
        """Persist bytes under a logical category and return the relative storage key."""

    @abstractmethod
    def read_bytes(self, storage_key: str) -> bytes:
        """Read stored bytes by storage key."""

    @abstractmethod
    def exists(self, storage_key: str) -> bool:
        """Return True if the storage key exists."""

    @abstractmethod
    def delete(self, storage_key: str) -> bool:
        """Delete the stored object if present and return True if removed."""

    @abstractmethod
    def is_ready(self) -> bool:
        """Return True if the backing storage is writable."""


class LocalStorageService(StorageService):
    """Local filesystem storage backed by a persistent Docker volume."""

    def __init__(self, root_dir: str | Path) -> None:
        self.root = Path(root_dir).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def _resolve_safe(self, storage_key: str) -> Path:
        candidate = (self.root / storage_key.lstrip("/")).resolve()
        if candidate != self.root and self.root not in candidate.parents:
            raise ValueError(f"Invalid storage key outside media root: {storage_key}")
        return candidate

    def save_bytes(self, category: str, filename: str, data: bytes) -> str:
        safe_category = Path(category).name or "general"
        ext = Path(filename).suffix.lower()
        key = f"{safe_category}/{uuid4().hex}{ext}"
        target = self._resolve_safe(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        return key

    def read_bytes(self, storage_key: str) -> bytes:
        target = self._resolve_safe(storage_key)
        if not target.is_file():
            raise FileNotFoundError(f"Object not found: {storage_key}")
        return target.read_bytes()

    def exists(self, storage_key: str) -> bool:
        return self._resolve_safe(storage_key).is_file()

    def delete(self, storage_key: str) -> bool:
        target = self._resolve_safe(storage_key)
        if target.is_file():
            target.unlink()
            return True
        return False

    def is_ready(self) -> bool:
        return self.root.is_dir()


def get_storage_service() -> StorageService:
    """Return configured storage service implementation."""
    if settings.STORAGE_BACKEND == "local":
        return LocalStorageService(settings.MEDIA_ROOT)
    raise ValueError(f"Unsupported storage backend: {settings.STORAGE_BACKEND}")
