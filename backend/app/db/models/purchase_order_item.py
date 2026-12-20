from sqlalchemy import Float, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin


class PurchaseOrderItem(TimestampMixin, Base):
    """Individual material line item inside a supplier Purchase Order."""

    __tablename__ = "purchase_order_items"
    __table_args__ = (
        UniqueConstraint(
            "purchase_order_id",
            "material_id",
            name="uq_po_items_po_material",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    purchase_order_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("purchase_orders.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    material_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("materials.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    ordered_quantity: Mapped[float] = mapped_column(Float, nullable=False)
    unit_rate: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)

    purchase_order = relationship("PurchaseOrder", back_populates="items")
    material = relationship("Material")
