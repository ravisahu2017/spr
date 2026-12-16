from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.db.models.generated_document import GeneratedDocument
from app.db.models.unit import Unit
from app.db.repositories.base import BaseRepository


class GeneratedDocumentRepository(BaseRepository[GeneratedDocument]):
    """Database operations for versioned legal document history & audit register."""

    def __init__(self, db: Session) -> None:
        super().__init__(GeneratedDocument, db)

    def count_for_project(self, project_id: int) -> int:
        stmt = select(func.count(GeneratedDocument.id)).where(
            GeneratedDocument.project_id == project_id
        )
        return int(self.db.scalar(stmt) or 0)

    def max_version_for_unit_and_type(
        self, unit_id: int, document_type: str
    ) -> int:
        stmt = select(func.coalesce(func.max(GeneratedDocument.version), 0)).where(
            GeneratedDocument.unit_id == unit_id,
            GeneratedDocument.document_type == document_type,
        )
        return int(self.db.scalar(stmt) or 0)

    def get_with_relations(self, doc_id: int) -> GeneratedDocument | None:
        stmt = (
            select(GeneratedDocument)
            .options(
                selectinload(GeneratedDocument.project),
                selectinload(GeneratedDocument.unit).selectinload(Unit.floor),
                selectinload(GeneratedDocument.buyer),
                selectinload(GeneratedDocument.cost_sheet),
                selectinload(GeneratedDocument.generated_by),
            )
            .where(GeneratedDocument.id == doc_id)
        )
        return self.db.scalar(stmt)

    def list_for_project(self, project_id: int) -> list[GeneratedDocument]:
        stmt = (
            select(GeneratedDocument)
            .options(
                selectinload(GeneratedDocument.project),
                selectinload(GeneratedDocument.unit).selectinload(Unit.floor),
                selectinload(GeneratedDocument.buyer),
                selectinload(GeneratedDocument.cost_sheet),
                selectinload(GeneratedDocument.generated_by),
            )
            .where(GeneratedDocument.project_id == project_id)
            .order_by(GeneratedDocument.id.desc())
        )
        return list(self.db.scalars(stmt).all())
