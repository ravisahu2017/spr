from datetime import datetime
from enum import Enum
from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class GRNVerificationStatus(str, Enum):
    """Accounts & Sales verification status for gate material receipts."""

    PENDING_VERIFICATION = "pending_verification"
    VERIFIED = "verified"
    FLAGGED = "flagged"


class GoodsReceiptNote(TimestampMixin, Base):
    """Gate receipt note with mandatory delivery challan / weighbridge slip photo."""

    __tablename__ = "goods_receipt_notes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    grn_number: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    project_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), index=True, nullable=False
    )
    purchase_order_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("purchase_orders.id", ondelete="SET NULL"), index=True, nullable=True
    )
    material_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("materials.id", ondelete="RESTRICT"), index=True, nullable=False
    )
    received_quantity: Mapped[float] = mapped_column(Float, nullable=False)
    challan_number: Mapped[str] = mapped_column(String(80), nullable=False)
    vehicle_number: Mapped[str | None] = mapped_column(String(40), nullable=True)
    challan_photo_storage_key: Mapped[str] = mapped_column(String(255), nullable=False)
    challan_photo_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    challan_photo_content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    received_by_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    verification_status: Mapped[str] = mapped_column(
        String(32),
        default=GRNVerificationStatus.PENDING_VERIFICATION.value,
        index=True,
        nullable=False,
    )
    verified_by_user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    material = relationship("Material")
    purchase_order = relationship("PurchaseOrder")
    received_by = relationship("User", foreign_keys=[received_by_user_id])
