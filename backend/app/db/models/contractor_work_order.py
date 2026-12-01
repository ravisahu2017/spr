from enum import Enum
from sqlalchemy import Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class WorkOrderStatus(str, Enum):
    """Lifecycle status of a contractor work order."""

    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class ContractorWorkOrder(TimestampMixin, Base):
    """Agreed contract scope and retention terms for a project contractor."""

    __tablename__ = "contractor_work_orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    work_order_number: Mapped[str] = mapped_column(
        String(40), unique=True, index=True, nullable=False
    )
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    vendor_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("vendor_contractors.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    scope_description: Mapped[str] = mapped_column(String(300), nullable=False)
    contract_amount: Mapped[float] = mapped_column(Float, nullable=False)
    retention_percentage: Mapped[float] = mapped_column(Float, default=5.0, nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), default=WorkOrderStatus.ACTIVE.value, index=True, nullable=False
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    vendor = relationship("VendorContractor")
