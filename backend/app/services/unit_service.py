from datetime import datetime, timedelta, timezone
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.db.models.building_floor import BuildingFloor, FloorType
from app.db.models.master_option import MasterCategory
from app.db.models.unit import Unit, UnitStatus, UnitType
from app.db.models.user import User, UserRole
from app.db.repositories.building_floor_repository import BuildingFloorRepository
from app.db.repositories.project_repository import ProjectRepository
from app.db.repositories.unit_repository import UnitRepository
from app.models.notification import NotificationDispatchRequest
from app.models.unit import (
    FloorUnitGroupResponse,
    ProjectUnitMatrixResponse,
    UnitCreateRequest,
    UnitFloorBatchCreateRequest,
    UnitHoldRequest,
    UnitInventorySummaryResponse,
    UnitResponse,
    UnitTransitionRequest,
    UnitUpdateRequest,
)
from app.services.master_service import MasterService
from app.services.notification_service import NotificationService
from app.services.project_service import ProjectService
from app.services.rbac_service import RBACService

NON_SELLABLE_FLOOR_TYPES = {FloorType.STILT_BASEMENT.value, FloorType.TERRACE.value}


def _as_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _compute_pricing(unit: Unit) -> tuple[float, float]:
    base_price = round(unit.super_built_up_area_sqft * unit.rate_per_sqft, 2)
    indicative_total = round(
        base_price + unit.plc_amount + unit.parking_charges, 2
    )
    return base_price, indicative_total


def to_unit_response(unit: Unit, now: datetime | None = None) -> UnitResponse:
    """Serialize a Unit ORM instance into its API response."""
    ref_now = _as_utc(now) or datetime.now(timezone.utc)
    base_price, indicative_total = _compute_pricing(unit)
    expires_at = _as_utc(unit.hold_expires_at)
    remaining_seconds: int | None = None
    if unit.status == UnitStatus.ON_HOLD.value and expires_at is not None:
        remaining_seconds = max(0, int((expires_at - ref_now).total_seconds()))

    floor = unit.floor
    return UnitResponse(
        id=unit.id,
        project_id=unit.project_id,
        floor_id=unit.floor_id,
        floor_name=floor.name if floor else "",
        floor_type=FloorType(floor.floor_type) if floor else FloorType.RESIDENTIAL_FLOOR,
        floor_number=floor.floor_number if floor else 0,
        floor_sort_order=floor.sort_order if floor else 0,
        unit_number=unit.unit_number,
        unit_type=unit.unit_type,
        carpet_area_sqft=unit.carpet_area_sqft,
        super_built_up_area_sqft=unit.super_built_up_area_sqft,
        facing=unit.facing,
        rate_per_sqft=unit.rate_per_sqft,
        plc_amount=unit.plc_amount,
        parking_charges=unit.parking_charges,
        base_price=base_price,
        indicative_total=indicative_total,
        status=UnitStatus(unit.status),
        hold_prospect_name=unit.hold_prospect_name,
        hold_prospect_phone=unit.hold_prospect_phone,
        hold_notes=unit.hold_notes,
        hold_placed_by_name=(
            unit.hold_placed_by.full_name if unit.hold_placed_by else None
        ),
        hold_started_at=_as_utc(unit.hold_started_at),
        hold_expires_at=expires_at,
        hold_remaining_seconds=remaining_seconds,
        booked_at=_as_utc(unit.booked_at),
        sold_at=_as_utc(unit.sold_at),
        buyer_name_ref=unit.buyer_name_ref,
        notes=unit.notes,
        created_at=_as_utc(unit.created_at) or ref_now,
        updated_at=_as_utc(unit.updated_at) or ref_now,
    )


class UnitService:
    """Unit inventory master, floor matrix, hold auto-expiry, and anti-double-booking."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.projects = ProjectRepository(db)
        self.floors = BuildingFloorRepository(db)
        self.units = UnitRepository(db)

    @staticmethod
    def _require_sales_access(user: User) -> None:
        RBACService.require_roles(
            user, (UserRole.OWNER, UserRole.PROJECT_OWNER, UserRole.ACCOUNTS_SALES)
        )
        RBACService.require_capability(user, "can_manage_unit_inventory")

    def _require_project(self, project_id: int):
        project = self.projects.get(project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Project not found."
            )
        return project

    def _require_sellable_floor(self, project_id: int, floor_id: int) -> BuildingFloor:
        floor = self.floors.get(floor_id)
        if not floor or floor.project_id != project_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Building floor not found for this project.",
            )
        if floor.floor_type in NON_SELLABLE_FLOOR_TYPES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot assign sellable units to floor type '{floor.floor_type}'.",
            )
        return floor

    @staticmethod
    def _clear_hold_fields(unit: Unit) -> None:
        unit.hold_prospect_name = None
        unit.hold_prospect_phone = None
        unit.hold_notes = None
        unit.hold_placed_by_user_id = None
        unit.hold_started_at = None
        unit.hold_expires_at = None

    @classmethod
    def _revert_if_expired(cls, unit: Unit, now: datetime) -> bool:
        expires_at = _as_utc(unit.hold_expires_at)
        if (
            unit.status == UnitStatus.ON_HOLD.value
            and expires_at is not None
            and expires_at <= now
        ):
            unit.status = UnitStatus.AVAILABLE.value
            cls._clear_hold_fields(unit)
            return True
        return False

    def create_unit(
        self, project_id: int, payload: UnitCreateRequest, user: User
    ) -> Unit:
        self._require_sales_access(user)
        ProjectService._ensure_project_access(user, project_id)
        self._require_project(project_id)
        self._require_sellable_floor(project_id, payload.floor_id)

        unit_number = payload.unit_number.strip()
        if self.units.get_by_project_and_number(project_id, unit_number):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Unit '{unit_number}' already exists in this project.",
            )

        masters = MasterService(self.db)
        unit_type_code = masters.validate_active_code(
            MasterCategory.UNIT_TYPE,
            payload.unit_type,
            fallback_codes={u.value for u in UnitType},
        )
        facing_code = (
            masters.validate_active_code(MasterCategory.UNIT_FACING, payload.facing)
            if payload.facing and payload.facing.strip()
            else None
        )

        unit = Unit(
            project_id=project_id,
            floor_id=payload.floor_id,
            unit_number=unit_number,
            unit_type=unit_type_code,
            carpet_area_sqft=round(payload.carpet_area_sqft, 2),
            super_built_up_area_sqft=round(payload.super_built_up_area_sqft, 2),
            facing=facing_code,
            rate_per_sqft=round(payload.rate_per_sqft, 2),
            plc_amount=round(payload.plc_amount, 2),
            parking_charges=round(payload.parking_charges, 2),
            status=UnitStatus.AVAILABLE.value,
            notes=payload.notes.strip() if payload.notes else None,
        )
        created = self.units.create(unit)
        return self.units.get_with_relations(created.id) or created

    def batch_create_units(
        self, project_id: int, payload: UnitFloorBatchCreateRequest, user: User
    ) -> list[Unit]:
        self._require_sales_access(user)
        ProjectService._ensure_project_access(user, project_id)
        self._require_project(project_id)
        self._require_sellable_floor(project_id, payload.floor_id)

        prefix = payload.prefix.strip()
        generated_numbers = [
            f"{prefix}{str(payload.start_number + idx).zfill(payload.pad_width)}"
            for idx in range(payload.count)
        ]
        for unit_num in generated_numbers:
            if self.units.get_by_project_and_number(project_id, unit_num):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Unit '{unit_num}' already exists in this project.",
                )

        masters = MasterService(self.db)
        unit_type_code = masters.validate_active_code(
            MasterCategory.UNIT_TYPE,
            payload.unit_type,
            fallback_codes={u.value for u in UnitType},
        )
        facing_code = (
            masters.validate_active_code(MasterCategory.UNIT_FACING, payload.facing)
            if payload.facing and payload.facing.strip()
            else None
        )

        units = [
            Unit(
                project_id=project_id,
                floor_id=payload.floor_id,
                unit_number=unit_num,
                unit_type=unit_type_code,
                carpet_area_sqft=round(payload.carpet_area_sqft, 2),
                super_built_up_area_sqft=round(payload.super_built_up_area_sqft, 2),
                facing=facing_code,
                rate_per_sqft=round(payload.rate_per_sqft, 2),
                plc_amount=round(payload.plc_amount, 2),
                parking_charges=round(payload.parking_charges, 2),
                status=UnitStatus.AVAILABLE.value,
                notes=payload.notes.strip() if payload.notes else None,
            )
            for unit_num in generated_numbers
        ]
        created = self.units.create_many(units)
        return [self.units.get_with_relations(u.id) or u for u in created]

    def update_unit(
        self, unit_id: int, payload: UnitUpdateRequest, user: User
    ) -> Unit:
        self._require_sales_access(user)
        unit = self.units.get_for_update(unit_id)
        if not unit:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Unit not found."
            )
        ProjectService._ensure_project_access(user, unit.project_id)

        now = datetime.now(timezone.utc)
        self._revert_if_expired(unit, now)

        core_fields_touched = any(
            getattr(payload, field) is not None
            for field in (
                "unit_number",
                "unit_type",
                "carpet_area_sqft",
                "super_built_up_area_sqft",
                "rate_per_sqft",
                "plc_amount",
                "parking_charges",
            )
        )
        if core_fields_touched and unit.status in {
            UnitStatus.BOOKED.value,
            UnitStatus.SOLD.value,
        }:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Cannot modify dimensions or pricing of a '{unit.status}' unit.",
            )

        new_carpet = (
            round(payload.carpet_area_sqft, 2)
            if payload.carpet_area_sqft is not None
            else unit.carpet_area_sqft
        )
        new_sba = (
            round(payload.super_built_up_area_sqft, 2)
            if payload.super_built_up_area_sqft is not None
            else unit.super_built_up_area_sqft
        )
        if new_sba < new_carpet:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Super built-up area must be greater than or equal to carpet area.",
            )

        if payload.unit_number is not None:
            cleaned_number = payload.unit_number.strip()
            existing = self.units.get_by_project_and_number(
                unit.project_id, cleaned_number
            )
            if existing and existing.id != unit.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Unit '{cleaned_number}' already exists in this project.",
                )
            unit.unit_number = cleaned_number

        masters = MasterService(self.db)
        if payload.unit_type is not None:
            unit.unit_type = masters.validate_active_code(
                MasterCategory.UNIT_TYPE,
                payload.unit_type,
                fallback_codes={u.value for u in UnitType},
            )
        unit.carpet_area_sqft = new_carpet
        unit.super_built_up_area_sqft = new_sba
        if payload.facing is not None:
            unit.facing = (
                masters.validate_active_code(MasterCategory.UNIT_FACING, payload.facing)
                if payload.facing.strip()
                else None
            )
        if payload.rate_per_sqft is not None:
            unit.rate_per_sqft = round(payload.rate_per_sqft, 2)
        if payload.plc_amount is not None:
            unit.plc_amount = round(payload.plc_amount, 2)
        if payload.parking_charges is not None:
            unit.parking_charges = round(payload.parking_charges, 2)
        if payload.notes is not None:
            unit.notes = payload.notes.strip() or None

        self.db.add(unit)
        self.db.commit()
        saved = self.units.get_with_relations(unit.id) or unit
        if saved.hold_prospect_phone and isinstance(self.db, Session):
            project = self.projects.get(saved.project_id)
            NotificationService(self.db).dispatch_non_blocking(
                NotificationDispatchRequest(
                    event_key="unit_token_hold",
                    project_id=saved.project_id,
                    recipient_name=saved.hold_prospect_name or "Prospect",
                    recipient_phone=saved.hold_prospect_phone,
                    recipient_role="buyer",
                    context={
                        "project_name": project.name if project else f"Project #{saved.project_id}",
                        "unit_number": saved.unit_number,
                        "floor_name": saved.floor.name if saved.floor else "",
                        "hold_expires_at": expires_at.strftime("%d-%b-%Y %H:%M UTC"),
                    },
                    reference_type="unit",
                    reference_id=saved.id,
                ),
                user,
            )
        return saved

    def delete_unit(self, unit_id: int, user: User) -> None:
        self._require_sales_access(user)
        unit = self.units.get_for_update(unit_id)
        if not unit:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Unit not found."
            )
        ProjectService._ensure_project_access(user, unit.project_id)
        self._revert_if_expired(unit, datetime.now(timezone.utc))
        if unit.status != UnitStatus.AVAILABLE.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Only available units can be deleted (current status: '{unit.status}').",
            )
        self.units.delete(unit)

    def place_hold(
        self, unit_id: int, payload: UnitHoldRequest, user: User
    ) -> Unit:
        self._require_sales_access(user)
        unit = self.units.get_for_update(unit_id)
        if not unit:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Unit not found."
            )
        ProjectService._ensure_project_access(user, unit.project_id)

        now = datetime.now(timezone.utc)
        self._revert_if_expired(unit, now)

        if unit.status != UnitStatus.AVAILABLE.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Unit '{unit.unit_number}' is currently '{unit.status}' and cannot be placed on hold.",
            )

        expires_at = _as_utc(payload.hold_expires_at)
        if expires_at is not None:
            if expires_at <= now:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Hold expiry timestamp must be in the future.",
                )
        else:
            expires_at = now + timedelta(hours=payload.hold_hours)

        unit.status = UnitStatus.ON_HOLD.value
        unit.hold_prospect_name = payload.prospect_name.strip()
        unit.hold_prospect_phone = (
            payload.prospect_phone.strip() if payload.prospect_phone else None
        )
        unit.hold_notes = payload.hold_notes.strip() if payload.hold_notes else None
        unit.hold_placed_by_user_id = user.id
        unit.hold_started_at = now
        unit.hold_expires_at = expires_at

        self.db.add(unit)
        self.db.commit()
        saved = self.units.get_with_relations(unit.id) or unit
        if saved.hold_prospect_phone and isinstance(self.db, Session):
            project = self.projects.get(saved.project_id)
            NotificationService(self.db).dispatch_non_blocking(
                NotificationDispatchRequest(
                    event_key="unit_token_hold",
                    project_id=saved.project_id,
                    recipient_name=saved.hold_prospect_name or "Prospect",
                    recipient_phone=saved.hold_prospect_phone,
                    recipient_role="buyer",
                    context={
                        "project_name": project.name if project else f"Project #{saved.project_id}",
                        "unit_number": saved.unit_number,
                        "floor_name": saved.floor.name if saved.floor else "",
                        "hold_expires_at": expires_at.strftime("%d-%b-%Y %H:%M UTC"),
                    },
                    reference_type="unit",
                    reference_id=saved.id,
                ),
                user,
            )
        return saved

    def release_hold(self, unit_id: int, user: User) -> Unit:
        self._require_sales_access(user)
        unit = self.units.get_for_update(unit_id)
        if not unit:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Unit not found."
            )
        ProjectService._ensure_project_access(user, unit.project_id)
        if unit.status != UnitStatus.ON_HOLD.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Unit '{unit.unit_number}' is not currently on hold.",
            )

        unit.status = UnitStatus.AVAILABLE.value
        self._clear_hold_fields(unit)
        self.db.add(unit)
        self.db.commit()
        saved = self.units.get_with_relations(unit.id) or unit
        if saved.hold_prospect_phone and isinstance(self.db, Session):
            project = self.projects.get(saved.project_id)
            NotificationService(self.db).dispatch_non_blocking(
                NotificationDispatchRequest(
                    event_key="unit_token_hold",
                    project_id=saved.project_id,
                    recipient_name=saved.hold_prospect_name or "Prospect",
                    recipient_phone=saved.hold_prospect_phone,
                    recipient_role="buyer",
                    context={
                        "project_name": project.name if project else f"Project #{saved.project_id}",
                        "unit_number": saved.unit_number,
                        "floor_name": saved.floor.name if saved.floor else "",
                        "hold_expires_at": expires_at.strftime("%d-%b-%Y %H:%M UTC"),
                    },
                    reference_type="unit",
                    reference_id=saved.id,
                ),
                user,
            )
        return saved

    def transition_status(
        self, unit_id: int, payload: UnitTransitionRequest, user: User
    ) -> Unit:
        self._require_sales_access(user)
        unit = self.units.get_for_update(unit_id)
        if not unit:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Unit not found."
            )
        ProjectService._ensure_project_access(user, unit.project_id)

        now = datetime.now(timezone.utc)
        self._revert_if_expired(unit, now)
        current = UnitStatus(unit.status)
        target = payload.target_status

        if target == UnitStatus.ON_HOLD:
            if current != UnitStatus.AVAILABLE:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Unit '{unit.unit_number}' is '{current.value}' and cannot be placed on hold.",
                )
            prospect_name = (payload.prospect_name or "").strip()
            if len(prospect_name) < 2:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Prospect name is required to place a hold.",
                )
            unit.status = UnitStatus.ON_HOLD.value
            unit.hold_prospect_name = prospect_name
            unit.hold_prospect_phone = (
                payload.prospect_phone.strip() if payload.prospect_phone else None
            )
            unit.hold_notes = payload.notes.strip() if payload.notes else None
            unit.hold_placed_by_user_id = user.id
            unit.hold_started_at = now
            unit.hold_expires_at = now + timedelta(hours=payload.hold_hours)

        elif target == UnitStatus.BOOKED:
            if current not in {UnitStatus.AVAILABLE, UnitStatus.ON_HOLD}:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Unit '{unit.unit_number}' is already '{current.value}'.",
                )
            buyer_name = (
                (payload.buyer_name_ref or unit.hold_prospect_name or "").strip()
            )
            if not buyer_name:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Buyer name is required when marking a unit as Booked.",
                )
            unit.status = UnitStatus.BOOKED.value
            unit.booked_at = now
            unit.buyer_name_ref = buyer_name
            if payload.notes:
                unit.notes = payload.notes.strip()
            self._clear_hold_fields(unit)

        elif target == UnitStatus.SOLD:
            if current != UnitStatus.BOOKED:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Only a Booked unit can transition directly to Sold / Handed Over.",
                )
            unit.status = UnitStatus.SOLD.value
            unit.sold_at = now
            if payload.notes:
                unit.notes = payload.notes.strip()

        elif target == UnitStatus.AVAILABLE:
            if current == UnitStatus.ON_HOLD:
                unit.status = UnitStatus.AVAILABLE.value
                self._clear_hold_fields(unit)
            elif current == UnitStatus.BOOKED:
                RBACService.require_roles(user, (UserRole.OWNER, UserRole.PROJECT_OWNER))
                unit.status = UnitStatus.AVAILABLE.value
                unit.booked_at = None
                unit.buyer_name_ref = None
                self._clear_hold_fields(unit)
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Cannot revert unit from '{current.value}' back to 'available'.",
                )

        self.db.add(unit)
        self.db.commit()
        saved = self.units.get_with_relations(unit.id) or unit
        if saved.hold_prospect_phone and isinstance(self.db, Session):
            project = self.projects.get(saved.project_id)
            NotificationService(self.db).dispatch_non_blocking(
                NotificationDispatchRequest(
                    event_key="unit_token_hold",
                    project_id=saved.project_id,
                    recipient_name=saved.hold_prospect_name or "Prospect",
                    recipient_phone=saved.hold_prospect_phone,
                    recipient_role="buyer",
                    context={
                        "project_name": project.name if project else f"Project #{saved.project_id}",
                        "unit_number": saved.unit_number,
                        "floor_name": saved.floor.name if saved.floor else "",
                        "hold_expires_at": expires_at.strftime("%d-%b-%Y %H:%M UTC"),
                    },
                    reference_type="unit",
                    reference_id=saved.id,
                ),
                user,
            )
        return saved

    def get_project_unit_matrix(
        self,
        project_id: int,
        user: User,
        status_filter: UnitStatus | None = None,
        unit_type_filter: UnitType | None = None,
        facing_filter: str | None = None,
    ) -> ProjectUnitMatrixResponse:
        self._require_sales_access(user)
        ProjectService._ensure_project_access(user, project_id)
        project = self._require_project(project_id)

        now = datetime.now(timezone.utc)
        released_count = self.units.release_expired_holds(
            project_id=project_id, now=now
        )

        all_project_units = self.units.list_for_project(project_id)
        available_count = 0
        on_hold_count = 0
        booked_count = 0
        sold_count = 0
        total_available_value = 0.0
        total_booked_sold_value = 0.0

        for u in all_project_units:
            _, total_val = _compute_pricing(u)
            if u.status == UnitStatus.AVAILABLE.value:
                available_count += 1
                total_available_value += total_val
            elif u.status == UnitStatus.ON_HOLD.value:
                on_hold_count += 1
                total_available_value += total_val
            elif u.status == UnitStatus.BOOKED.value:
                booked_count += 1
                total_booked_sold_value += total_val
            elif u.status == UnitStatus.SOLD.value:
                sold_count += 1
                total_booked_sold_value += total_val

        filtered_units = [
            u
            for u in all_project_units
            if (status_filter is None or u.status == status_filter.value)
            and (unit_type_filter is None or u.unit_type == unit_type_filter.value)
            and (
                not facing_filter
                or (u.facing or "").lower() == facing_filter.strip().lower()
            )
        ]

        units_by_floor: dict[int, list[UnitResponse]] = {}
        for u in filtered_units:
            units_by_floor.setdefault(u.floor_id, []).append(
                to_unit_response(u, now=now)
            )

        floors = self.floors.list_for_project(project_id)
        sellable_floors = [
            f
            for f in sorted(floors, key=lambda item: item.sort_order, reverse=True)
            if f.floor_type not in NON_SELLABLE_FLOOR_TYPES
            or f.id in units_by_floor
        ]

        floor_groups = [
            FloorUnitGroupResponse(
                floor_id=floor.id,
                floor_name=floor.name,
                floor_type=FloorType(floor.floor_type),
                floor_number=floor.floor_number,
                sort_order=floor.sort_order,
                units=units_by_floor.get(floor.id, []),
            )
            for floor in sellable_floors
        ]

        return ProjectUnitMatrixResponse(
            project_id=project.id,
            project_name=project.name,
            project_code=project.code,
            summary=UnitInventorySummaryResponse(
                total_units=len(all_project_units),
                available_count=available_count,
                on_hold_count=on_hold_count,
                booked_count=booked_count,
                sold_count=sold_count,
                total_available_value=round(total_available_value, 2),
                total_booked_sold_value=round(total_booked_sold_value, 2),
            ),
            floors=floor_groups,
            auto_released_holds_count=released_count,
        )
