from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.master_seed_data import DEFAULT_MASTER_OPTIONS
from app.db.models.buyer_payment import BuyerPayment
from app.db.models.contractor_payment import ContractorPayment
from app.db.models.master_option import MasterCategory, MasterOption
from app.db.models.material import Material
from app.db.models.unit import Unit
from app.db.models.user import User, UserRole
from app.db.models.vendor_contractor import VendorContractor
from app.db.models.vendor_payment import VendorPayment
from app.db.repositories.master_option_repository import MasterOptionRepository
from app.models.master import (
    MasterOptionCreateRequest,
    MasterOptionResponse,
    MasterOptionUpdateRequest,
)


def to_master_option_response(option: MasterOption) -> MasterOptionResponse:
    """Serialize a MasterOption ORM row."""
    return MasterOptionResponse(
        id=option.id,
        category=MasterCategory(option.category),
        code=option.code,
        label=option.label,
        description=option.description,
        sort_order=option.sort_order,
        is_default=option.is_default,
        is_active=option.is_active,
        updated_at=option.updated_at,
    )


def _require_owner(user: User) -> None:
    if user.role != UserRole.OWNER.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Owner / Super Admin can manage master data.",
        )


def _validate_category_specific_code(category: MasterCategory, code: str) -> None:
    if category == MasterCategory.HOLD_DURATION:
        try:
            hours = int(code)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Hold duration code must be a whole number of hours (e.g. 48).",
            ) from exc
        if hours < 1 or hours > 720:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Hold duration hours must be between 1 and 720.",
            )
    elif category == MasterCategory.GST_SLAB:
        try:
            rate = float(code)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="GST slab code must be a valid percentage number (e.g. 5 or 12).",
            ) from exc
        if rate < 0 or rate > 100:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="GST slab percentage must be between 0 and 100.",
            )


class MasterService:
    """Service for Owner-configurable dropdown options and validation."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.options = MasterOptionRepository(db)

    def ensure_default_options(self) -> int:
        """Idempotently seed all default master dropdown options."""
        existing = {
            (opt.category, opt.code)
            for opt in self.options.list_options(active_only=False)
        }
        to_create: list[MasterOption] = []
        for item in DEFAULT_MASTER_OPTIONS:
            key = (str(item["category"]), str(item["code"]))
            if key in existing:
                continue
            to_create.append(
                MasterOption(
                    category=str(item["category"]),
                    code=str(item["code"]),
                    label=str(item["label"]),
                    description=(
                        str(item["description"])
                        if item.get("description") is not None
                        else None
                    ),
                    sort_order=int(item["sort_order"]),  # type: ignore[arg-type]
                    is_default=True,
                    is_active=True,
                )
            )
        if to_create:
            self.options.create_many(to_create)
        return len(to_create)

    def list_options(
        self,
        category: MasterCategory | None,
        include_inactive: bool,
        user: User,
    ) -> list[MasterOptionResponse]:
        """List master dropdown options (Owner may include inactive items)."""
        if include_inactive:
            _require_owner(user)
        if isinstance(self.db, Session) and self.options.count_all() == 0:
            self.ensure_default_options()
        rows = self.options.list_options(
            category=category.value if category else None,
            active_only=not include_inactive,
        )
        return [to_master_option_response(row) for row in rows]

    def create_option(
        self, payload: MasterOptionCreateRequest, user: User
    ) -> MasterOptionResponse:
        """Create a new configurable dropdown option (Owner only)."""
        _require_owner(user)
        code = payload.code.strip()
        label = payload.label.strip()
        if not code or not label:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Code and label are required.",
            )
        _validate_category_specific_code(payload.category, code)

        existing = self.options.get_by_category_and_code(payload.category.value, code)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Option '{code}' already exists in {payload.category.value}.",
            )

        option = self.options.create(
            MasterOption(
                category=payload.category.value,
                code=code,
                label=label,
                description=payload.description.strip() if payload.description else None,
                sort_order=payload.sort_order,
                is_default=False,
                is_active=True,
            )
        )
        return to_master_option_response(option)

    def update_option(
        self, option_id: int, payload: MasterOptionUpdateRequest, user: User
    ) -> MasterOptionResponse:
        """Update label, description, sort order, or active status (Owner only)."""
        _require_owner(user)
        option = self.options.get(option_id)
        if not option:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Master option not found.",
            )

        if payload.is_active is False and option.is_active:
            active_in_category = self.options.list_options(
                category=option.category, active_only=True
            )
            if len(active_in_category) <= 1:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Cannot deactivate the last active option in this category.",
                )

        updates: dict[str, object] = {}
        if payload.label is not None:
            cleaned_label = payload.label.strip()
            if not cleaned_label:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Label cannot be empty.",
                )
            updates["label"] = cleaned_label
        if payload.description is not None:
            updates["description"] = payload.description.strip() or None
        if payload.sort_order is not None:
            updates["sort_order"] = payload.sort_order
        if payload.is_active is not None:
            updates["is_active"] = payload.is_active

        updated = self.options.update(option, updates)
        return to_master_option_response(updated)

    def count_references(self, category: str, code: str) -> int:
        """Count existing ERP records referencing a MasterOption code."""
        if not isinstance(self.db, Session):
            return 0
        if category == MasterCategory.CONTRACTOR_TRADE.value:
            return int(
                self.db.scalar(
                    select(func.count(VendorContractor.id)).where(
                        VendorContractor.vendor_type == code
                    )
                )
                or 0
            )
        if category == MasterCategory.UNIT_TYPE.value:
            return int(
                self.db.scalar(select(func.count(Unit.id)).where(Unit.unit_type == code))
                or 0
            )
        if category == MasterCategory.UNIT_FACING.value:
            return int(
                self.db.scalar(select(func.count(Unit.id)).where(Unit.facing == code))
                or 0
            )
        if category == MasterCategory.PAYMENT_MODE.value:
            total = 0
            for model in (ContractorPayment, VendorPayment, BuyerPayment):
                total += int(
                    self.db.scalar(
                        select(func.count(model.id)).where(model.payment_mode == code)
                    )
                    or 0
                )
            return total
        if category == MasterCategory.MATERIAL_CATEGORY.value:
            return int(
                self.db.scalar(
                    select(func.count(Material.id)).where(Material.category == code)
                )
                or 0
            )
        if category == MasterCategory.MATERIAL_UNIT.value:
            return int(
                self.db.scalar(
                    select(func.count(Material.id)).where(Material.unit == code)
                )
                or 0
            )
        return 0

    def delete_option(self, option_id: int, user: User) -> None:
        """Safely delete an unused dropdown option (Owner only)."""
        _require_owner(user)
        option = self.options.get(option_id)
        if not option:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Master option not found.",
            )

        if option.is_active:
            active_in_category = self.options.list_options(
                category=option.category, active_only=True
            )
            if len(active_in_category) <= 1:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Cannot delete the last active option in this category. Add another option first.",
                )

        ref_count = self.count_references(option.category, option.code)
        if ref_count > 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Option '{option.label}' is used by {ref_count} existing record(s). "
                    "Deactivate it instead of deleting."
                ),
            )
        self.options.delete(option)

    def validate_active_code(
        self,
        category: MasterCategory,
        code: str,
        fallback_codes: set[str] | None = None,
    ) -> str:
        """Ensure a submitted dropdown code is currently active in DB (or fallback in unit mocks)."""
        cleaned = code.strip()
        if isinstance(self.db, Session):
            if self.options.count_all() == 0:
                self.ensure_default_options()
            active_codes = {
                opt.code
                for opt in self.options.list_options(
                    category=category.value, active_only=True
                )
            }
            if cleaned not in active_codes:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid or inactive {category.value} option: '{cleaned}'.",
                )
            return cleaned

        if fallback_codes is not None and cleaned not in fallback_codes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid or inactive {category.value} option: '{cleaned}'.",
            )
        return cleaned
