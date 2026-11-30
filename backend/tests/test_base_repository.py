from unittest.mock import MagicMock

from app.db.repositories.base import BaseRepository


class _DummyModel:
    pass


def test_base_repository_crud_calls_session() -> None:
    mock_db = MagicMock()
    repo = BaseRepository(_DummyModel, mock_db)
    instance = _DummyModel()

    created = repo.create(instance)
    assert created is instance
    mock_db.add.assert_called_with(instance)
    mock_db.commit.assert_called()
    mock_db.refresh.assert_called_with(instance)

    repo.get(1)
    mock_db.get.assert_called_with(_DummyModel, 1)

    repo.delete(instance)
    mock_db.delete.assert_called_with(instance)
