import pytest
from app.services.storage_service import LocalStorageService


def test_save_read_exists_and_delete(local_storage: LocalStorageService) -> None:
    payload = b"sample-site-photo-bytes"
    key = local_storage.save_bytes("site_photos", "slab.jpg", payload)

    assert key.startswith("site_photos/")
    assert key.endswith(".jpg")
    assert local_storage.exists(key)
    assert local_storage.read_bytes(key) == payload
    assert local_storage.delete(key) is True
    assert local_storage.exists(key) is False
    assert local_storage.delete(key) is False


def test_read_missing_raises_file_not_found(local_storage: LocalStorageService) -> None:
    with pytest.raises(FileNotFoundError):
        local_storage.read_bytes("site_photos/missing.jpg")


def test_rejects_path_traversal(local_storage: LocalStorageService) -> None:
    with pytest.raises(ValueError, match="Invalid storage key"):
        local_storage.read_bytes("../../etc/passwd")
