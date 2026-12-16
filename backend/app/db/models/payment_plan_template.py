from enum import Enum
from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class PaymentPlanType(str, Enum):
    """Supported installment schedule types."""

    CLP = "clp"
    TIME_LINKED = "time_linked"


class PaymentPlanTemplate(TimestampMixin, Base):
    """Reusable Construction-Linked (CLP) or Time-Linked payment plan template."""

    __tablename__ = "payment_plan_templates"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(
        String(150), unique=True, index=True, nullable=False
    )
    plan_type: Mapped[str] = mapped_column(
        String(24), default=PaymentPlanType.CLP.value, index=True, nullable=False
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by_user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    milestones = relationship(
        "PaymentPlanMilestone",
        back_populates="template",
        order_by="PaymentPlanMilestone.sequence_order.asc()",
        cascade="all, delete-orphan",
    )
