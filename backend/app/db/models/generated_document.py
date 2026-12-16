from datetime import date
from enum import Enum
from sqlalchemy import (
    Boolean,
    Date,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class LegalDocumentType(str, Enum):
    """5 core SPR Infra Homes legal document templates."""

    BAYANA_PATRA = "bayana_patra"
    ALLOTMENT_LETTER = "allotment_letter"
    BBA = "bba"
    BANK_NOC = "bank_noc"
    POSSESSION_LETTER = "possession_letter"


class GeneratedDocument(TimestampMixin, Base):
    """Audit register of auto-populated .docx and .pdf buyer legal documents."""

    __tablename__ = "generated_documents"
    __table_args__ = (
        UniqueConstraint(
            "unit_id",
            "document_type",
            "version",
            name="uq_generated_doc_unit_type_version",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    document_number: Mapped[str] = mapped_column(
        String(40), unique=True, index=True, nullable=False
    )
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    unit_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("units.id", ondelete="CASCADE"), index=True, nullable=False
    )
    buyer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("buyers.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    cost_sheet_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("unit_cost_sheets.id", ondelete="SET NULL"),
        nullable=True,
    )
    document_type: Mapped[str] = mapped_column(
        String(32), index=True, nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    docx_storage_key: Mapped[str] = mapped_column(String(255), nullable=False)
    pdf_storage_key: Mapped[str] = mapped_column(String(255), nullable=False)
    bank_name: Mapped[str | None] = mapped_column(String(150), nullable=True)
    bank_branch: Mapped[str | None] = mapped_column(String(150), nullable=True)
    loan_reference: Mapped[str | None] = mapped_column(String(80), nullable=True)
    issue_date: Mapped[date] = mapped_column(Date, nullable=False)
    possession_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    override_balance_warning: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    outstanding_balance_snapshot: Mapped[float] = mapped_column(
        Float, default=0.0, nullable=False
    )
    generated_by_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    project = relationship("Project")
    unit = relationship("Unit")
    buyer = relationship("Buyer")
    cost_sheet = relationship("UnitCostSheet")
    generated_by = relationship("User")
