from sqlalchemy import Float, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class VendorBillGrn(TimestampMixin, Base):
    """3-way match link between a VendorBill and verified GoodsReceiptNote quantities."""

    __tablename__ = "vendor_bill_grns"
    __table_args__ = (
        UniqueConstraint("vendor_bill_id", "grn_id", name="uq_vendor_bill_grn_pair"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vendor_bill_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("vendor_bills.id", ondelete="CASCADE"), index=True, nullable=False
    )
    grn_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("goods_receipt_notes.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    billed_quantity: Mapped[float] = mapped_column(Float, nullable=False)

    bill = relationship("VendorBill", back_populates="grn_links")
    grn = relationship("GoodsReceiptNote")
