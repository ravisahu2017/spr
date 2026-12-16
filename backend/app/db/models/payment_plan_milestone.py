from sqlalchemy import Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class PaymentPlanMilestone(TimestampMixin, Base):
    """Individual installment percentage rule inside a PaymentPlanTemplate."""

    __tablename__ = "payment_plan_milestones"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    template_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("payment_plan_templates.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    sequence_order: Mapped[int] = mapped_column(Integer, nullable=False)
    label: Mapped[str] = mapped_column(String(150), nullable=False)
    percentage: Mapped[float] = mapped_column(Float, nullable=False)
    construction_stage_name: Mapped[str | None] = mapped_column(
        String(120), nullable=True
    )
    days_from_booking: Mapped[int | None] = mapped_column(Integer, nullable=True)
    notes: Mapped[str | None] = mapped_column(String(255), nullable=True)

    template = relationship("PaymentPlanTemplate", back_populates="milestones")
