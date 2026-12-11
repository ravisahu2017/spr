from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.vendor_contractor import (
    CONTRACTOR_VENDOR_TYPES,
    SUPPLIER_VENDOR_TYPES,
    VendorContractor,
)
from app.db.repositories.base import BaseRepository


class VendorContractorRepository(BaseRepository[VendorContractor]):
    """Database operations for contractor and material supplier directory."""

    def __init__(self, db: Session) -> None:
        super().__init__(VendorContractor, db)

    def get_by_name(self, name: str) -> VendorContractor | None:
        stmt = select(VendorContractor).where(VendorContractor.name == name)
        return self.db.scalar(stmt)

    def list_vendors(self, active_only: bool = False) -> list[VendorContractor]:
        stmt = select(VendorContractor).order_by(VendorContractor.name.asc())
        if active_only:
            stmt = stmt.where(VendorContractor.is_active.is_(True))
        return list(self.db.scalars(stmt).all())

    def list_contractors(self, active_only: bool = False) -> list[VendorContractor]:
        stmt = (
            select(VendorContractor)
            .where(VendorContractor.vendor_type.in_(CONTRACTOR_VENDOR_TYPES))
            .order_by(VendorContractor.name.asc())
        )
        if active_only:
            stmt = stmt.where(VendorContractor.is_active.is_(True))
        return list(self.db.scalars(stmt).all())

    def list_suppliers(self, active_only: bool = False) -> list[VendorContractor]:
        stmt = (
            select(VendorContractor)
            .where(VendorContractor.vendor_type.in_(SUPPLIER_VENDOR_TYPES))
            .order_by(VendorContractor.name.asc())
        )
        if active_only:
            stmt = stmt.where(VendorContractor.is_active.is_(True))
        return list(self.db.scalars(stmt).all())
