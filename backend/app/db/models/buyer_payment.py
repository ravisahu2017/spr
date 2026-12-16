from datetime import date
from sqlalchemy import Date, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class BuyerPayment(TimestampMixin, Base):
    """Split-mode buyer payment collection entry with sequential receipt number."""

    __tablename__ = "buyer_payments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    receipt_number: Mapped[str] = mapped_column(
        String(40), unique=True, index=True, nullable=False
    )
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    unit_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("units.id", ondelete="CASCADE"), index=True, nullable=False
    )
    buyer_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("buyers.id", ondelete="SET NULL"), index=True, nullable=True
    )
    demand_letter_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("demand_letters.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    payment_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    amount_received: Mapped[float] = mapped_column(Float, nullable=False)
    payment_mode: Mapped[str] = mapped_column(String(24), nullable=False)
    reference_number: Mapped[str | None] = mapped_column(String(80), nullable=True)
    bank_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    recorded_by_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    project = relationship("Project")
    unit = relationship("Unit")
    buyer = relationship("Buyer")
    demand_letter = relationship("DemandLetter", back_populates="payments")
    recorded_by = relationship("User")
