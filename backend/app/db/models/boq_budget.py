from sqlalchemy import Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class BOQBudget(TimestampMixin, Base):
    """Project-level Bill of Quantities budget per material (Estimated vs Actual)."""

    __tablename__ = "boq_budgets"
    __table_args__ = (
        UniqueConstraint("project_id", "material_id", name="uq_boq_project_material"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    material_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("materials.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    estimated_quantity: Mapped[float] = mapped_column(Float, nullable=False)
    estimated_unit_rate: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    low_stock_threshold: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    notes: Mapped[str | None] = mapped_column(String(255), nullable=True)

    material = relationship("Material")
