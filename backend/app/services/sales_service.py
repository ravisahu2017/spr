from datetime import date, timedelta
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.db.models.payment_plan_milestone import PaymentPlanMilestone
from app.db.models.payment_plan_template import PaymentPlanTemplate, PaymentPlanType
from app.db.models.project_milestone import ProjectMilestone
from app.db.models.unit import Unit, UnitStatus
from app.db.models.unit_cost_sheet import UnitCostSheet
from app.db.models.unit_payment_schedule import (
    ScheduleItemStatus,
    UnitPaymentSchedule,
)
from app.db.models.user import User, UserRole
from app.db.repositories.payment_plan_template_repository import (
    PaymentPlanTemplateRepository,
)
from app.db.repositories.project_milestone_repository import (
    ProjectMilestoneRepository,
)
from app.db.repositories.project_repository import ProjectRepository
from app.db.repositories.unit_cost_sheet_repository import UnitCostSheetRepository
from app.db.repositories.unit_payment_schedule_repository import (
    UnitPaymentScheduleRepository,
)
from app.db.repositories.unit_repository import UnitRepository
from app.db.seed_data import DEFAULT_PAYMENT_PLAN_TEMPLATES
from app.models.sales import (
    AssignUnitPaymentScheduleRequest,
    CostSheetCreateRequest,
    CostSheetResponse,
    PaymentPlanMilestoneResponse,
    PaymentPlanTemplateCreateRequest,
    PaymentPlanTemplateResponse,
    UnitPaymentScheduleItemResponse,
    UnitSalesDetailResponse,
)
from app.services.pdf_service import build_cost_sheet_pdf
from app.services.project_service import ProjectService
from app.services.rbac_service import RBACService


def compute_cost_sheet_pricing(
    unit_area_sqft: float,
    effective_rate_per_sqft: float,
    discount_amount: float,
    plc_amount: float,
    parking_charges: float,
    gst_percentage: float,
    maintenance_deposit: float,
) -> dict[str, float]:
    """Compute itemized Cost Sheet figures per SPR Infra Homes formula."""
    base_price = round(unit_area_sqft * effective_rate_per_sqft, 2)
    taxable_subtotal = round(
        max(0.0, base_price - discount_amount + plc_amount + parking_charges), 2
    )
    gst_amount = round(taxable_subtotal * (gst_percentage / 100.0), 2)
    total_payable = round(taxable_subtotal + gst_amount + maintenance_deposit, 2)
    return {
        "base_price": base_price,
        "taxable_subtotal": taxable_subtotal,
        "gst_amount": gst_amount,
        "total_payable": total_payable,
    }


def _milestone_label(milestone: ProjectMilestone | None) -> str | None:
    if not milestone:
        return None
    if milestone.floor:
        return f"{milestone.floor.name} · {milestone.stage_name}"
    return milestone.stage_name


def to_cost_sheet_response(sheet: UnitCostSheet) -> CostSheetResponse:
    unit = sheet.unit
    project = sheet.project
    floor = unit.floor if unit else None
    return CostSheetResponse(
        id=sheet.id,
        quote_number=sheet.quote_number,
        project_id=sheet.project_id,
        project_name=project.name if project else "",
        project_code=project.code if project else "",
        unit_id=sheet.unit_id,
        unit_number=unit.unit_number if unit else "",
        unit_type=unit.unit_type if unit else "2_bhk",
        floor_name=floor.name if floor else "",
        facing=unit.facing if unit else None,
        carpet_area_sqft=unit.carpet_area_sqft if unit else 0.0,
        prospect_name=sheet.prospect_name,
        prospect_phone=sheet.prospect_phone,
        unit_area_sqft=sheet.unit_area_sqft,
        base_rate_per_sqft=sheet.base_rate_per_sqft,
        negotiated_rate_per_sqft=sheet.negotiated_rate_per_sqft,
        effective_rate_per_sqft=sheet.effective_rate_per_sqft,
        base_price=sheet.base_price,
        discount_amount=sheet.discount_amount,
        plc_amount=sheet.plc_amount,
        parking_charges=sheet.parking_charges,
        taxable_subtotal=sheet.taxable_subtotal,
        gst_percentage=sheet.gst_percentage,
        gst_amount=sheet.gst_amount,
        maintenance_deposit=sheet.maintenance_deposit,
        total_payable=sheet.total_payable,
        valid_until=sheet.valid_until,
        notes=sheet.notes,
        created_by_name=sheet.created_by.full_name if sheet.created_by else "Staff",
        created_at=sheet.created_at,
    )


def to_payment_plan_template_response(
    template: PaymentPlanTemplate,
) -> PaymentPlanTemplateResponse:
    return PaymentPlanTemplateResponse(
        id=template.id,
        name=template.name,
        plan_type=PaymentPlanType(template.plan_type),
        description=template.description,
        is_default=template.is_default,
        is_active=template.is_active,
        milestones=[
            PaymentPlanMilestoneResponse(
                id=m.id,
                sequence_order=m.sequence_order,
                label=m.label,
                percentage=m.percentage,
                construction_stage_name=m.construction_stage_name,
                days_from_booking=m.days_from_booking,
                notes=m.notes,
            )
            for m in (template.milestones or [])
        ],
    )


def to_schedule_item_response(
    item: UnitPaymentSchedule,
) -> UnitPaymentScheduleItemResponse:
    ms = item.linked_milestone
    return UnitPaymentScheduleItemResponse(
        id=item.id,
        project_id=item.project_id,
        unit_id=item.unit_id,
        cost_sheet_id=item.cost_sheet_id,
        template_id=item.template_id,
        template_name=item.template.name if item.template else "",
        sequence_order=item.sequence_order,
        label=item.label,
        plan_type=PaymentPlanType(item.plan_type),
        percentage=item.percentage,
        amount_due=item.amount_due,
        linked_milestone_id=item.linked_milestone_id,
        linked_milestone_label=_milestone_label(ms),
        linked_milestone_completion_percentage=(
            ms.completion_percentage if ms else None
        ),
        linked_milestone_is_verified=ms.is_verified if ms else None,
        construction_stage_name=item.construction_stage_name,
        days_from_booking=item.days_from_booking,
        target_due_date=item.target_due_date,
        status=ScheduleItemStatus(item.status),
        notes=item.notes,
    )


def _resolve_project_milestone(
    stage_name: str | None,
    unit_floor_id: int,
    project_milestones: list[ProjectMilestone],
) -> ProjectMilestone | None:
    """Resolve a CLP stage name to the unit's floor milestone or project-wide milestone."""
    if not stage_name or not project_milestones:
        return None
    needle = stage_name.strip().lower()
    exact_matches = [
        m for m in project_milestones if m.stage_name.strip().lower() == needle
    ]
    candidates = exact_matches or [
        m for m in project_milestones if needle in m.stage_name.strip().lower()
    ]
    if not candidates:
        return None

    for m in candidates:
        if m.floor_id == unit_floor_id:
            return m
    for m in candidates:
        if m.floor_id is None:
            return m
    return candidates[0]


class SalesService:
    """Unit Cost Sheets, branded PDF generation, Payment Plan templates, and Schedules."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.projects = ProjectRepository(db)
        self.units = UnitRepository(db)
        self.milestones = ProjectMilestoneRepository(db)
        self.cost_sheets = UnitCostSheetRepository(db)
        self.templates = PaymentPlanTemplateRepository(db)
        self.schedules = UnitPaymentScheduleRepository(db)

    @staticmethod
    def _require_sales_access(user: User) -> None:
        RBACService.require_roles(
            user, (UserRole.OWNER, UserRole.PROJECT_OWNER, UserRole.ACCOUNTS_SALES)
        )
        RBACService.require_capability(user, "can_view_sales_pricing")

    def _require_unit(self, unit_id: int, user: User | None = None) -> Unit:
        unit = self.units.get_with_relations(unit_id)
        if not unit:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Unit not found."
            )
        if user is not None:
            ProjectService._ensure_project_access(user, unit.project_id)
        return unit

    def ensure_default_templates(self) -> list[PaymentPlanTemplate]:
        """Idempotently seed standard SPR Infra Homes CLP and Time-Linked templates."""
        existing = self.templates.list_active()
        if existing:
            return existing

        for tpl_spec in DEFAULT_PAYMENT_PLAN_TEMPLATES:
            name = str(tpl_spec["name"])
            if self.templates.get_by_name(name):
                continue
            milestones = [
                PaymentPlanMilestone(
                    sequence_order=int(ms["sequence_order"]),
                    label=str(ms["label"]),
                    percentage=float(ms["percentage"]),
                    construction_stage_name=ms.get("construction_stage_name"),
                    days_from_booking=ms.get("days_from_booking"),
                )
                for ms in tpl_spec["milestones"]  # type: ignore[index]
            ]
            self.templates.create(
                PaymentPlanTemplate(
                    name=name,
                    plan_type=str(tpl_spec["plan_type"]),
                    description=str(tpl_spec.get("description", "")),
                    is_default=bool(tpl_spec.get("is_default", False)),
                    is_active=True,
                    milestones=milestones,
                )
            )
        return self.templates.list_active()

    def list_payment_plan_templates(
        self, user: User
    ) -> list[PaymentPlanTemplate]:
        self._require_sales_access(user)
        return self.ensure_default_templates()

    def create_payment_plan_template(
        self, payload: PaymentPlanTemplateCreateRequest, user: User
    ) -> PaymentPlanTemplate:
        self._require_sales_access(user)
        name = payload.name.strip()
        if self.templates.get_by_name(name):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Payment plan template '{name}' already exists.",
            )

        total_pct = round(sum(m.percentage for m in payload.milestones), 4)
        if abs(total_pct - 100.0) > 0.01:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Installment percentages must sum to exactly 100% (currently {total_pct:g}%).",
            )

        milestones = [
            PaymentPlanMilestone(
                sequence_order=idx + 1,
                label=m.label.strip(),
                percentage=round(m.percentage, 4),
                construction_stage_name=(
                    m.construction_stage_name.strip()
                    if m.construction_stage_name
                    else None
                ),
                days_from_booking=m.days_from_booking,
                notes=m.notes.strip() if m.notes else None,
            )
            for idx, m in enumerate(payload.milestones)
        ]

        created = self.templates.create(
            PaymentPlanTemplate(
                name=name,
                plan_type=payload.plan_type.value,
                description=payload.description.strip() if payload.description else None,
                is_default=False,
                is_active=True,
                created_by_user_id=user.id,
                milestones=milestones,
            )
        )
        return self.templates.get_with_milestones(created.id) or created

    def delete_payment_plan_template(
        self, template_id: int, user: User
    ) -> None:
        self._require_sales_access(user)
        template = self.templates.get_with_milestones(template_id)
        if not template or not template.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Payment plan template not found.",
            )
        if template.is_default:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Default system payment plan templates cannot be deleted.",
            )
        if self.schedules.count_for_template(template_id) > 0:
            self.templates.update(template, {"is_active": False})
            return
        self.templates.delete(template)

    def get_unit_sales_detail(
        self, unit_id: int, user: User
    ) -> UnitSalesDetailResponse:
        self._require_sales_access(user)
        unit = self._require_unit(unit_id, user)
        sheets = self.cost_sheets.list_for_unit(unit.id)
        schedule = self.schedules.list_for_unit(unit.id)
        return UnitSalesDetailResponse(
            unit_id=unit.id,
            unit_number=unit.unit_number,
            unit_type=unit.unit_type,
            unit_status=UnitStatus(unit.status),
            project_id=unit.project_id,
            floor_name=unit.floor.name if unit.floor else "",
            cost_sheets=[to_cost_sheet_response(s) for s in sheets],
            active_schedule=[to_schedule_item_response(item) for item in schedule],
        )

    def create_cost_sheet(
        self, unit_id: int, payload: CostSheetCreateRequest, user: User
    ) -> UnitCostSheet:
        self._require_sales_access(user)
        unit = self._require_unit(unit_id, user)
        project = self.projects.get(unit.project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Project not found."
            )

        effective_rate = (
            payload.negotiated_rate_per_sqft
            if payload.negotiated_rate_per_sqft is not None
            else unit.rate_per_sqft
        )
        plc = payload.plc_amount if payload.plc_amount is not None else unit.plc_amount
        parking = (
            payload.parking_charges
            if payload.parking_charges is not None
            else unit.parking_charges
        )

        figures = compute_cost_sheet_pricing(
            unit_area_sqft=unit.super_built_up_area_sqft,
            effective_rate_per_sqft=effective_rate,
            discount_amount=payload.discount_amount,
            plc_amount=plc,
            parking_charges=parking,
            gst_percentage=payload.gst_percentage,
            maintenance_deposit=payload.maintenance_deposit,
        )

        if figures["total_payable"] <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Total payable must be greater than zero.",
            )

        seq = self.cost_sheets.count_for_project(project.id) + 1
        quote_number = f"CS-{project.code}-{seq:04d}"

        prospect_name = (
            payload.prospect_name.strip()
            if payload.prospect_name and payload.prospect_name.strip()
            else (unit.buyer_name_ref or unit.hold_prospect_name)
        )
        prospect_phone = (
            payload.prospect_phone.strip()
            if payload.prospect_phone and payload.prospect_phone.strip()
            else unit.hold_prospect_phone
        )

        created = self.cost_sheets.create(
            UnitCostSheet(
                quote_number=quote_number,
                project_id=project.id,
                unit_id=unit.id,
                prospect_name=prospect_name,
                prospect_phone=prospect_phone,
                unit_area_sqft=unit.super_built_up_area_sqft,
                base_rate_per_sqft=unit.rate_per_sqft,
                negotiated_rate_per_sqft=payload.negotiated_rate_per_sqft,
                effective_rate_per_sqft=effective_rate,
                base_price=figures["base_price"],
                discount_amount=payload.discount_amount,
                plc_amount=plc,
                parking_charges=parking,
                taxable_subtotal=figures["taxable_subtotal"],
                gst_percentage=payload.gst_percentage,
                gst_amount=figures["gst_amount"],
                maintenance_deposit=payload.maintenance_deposit,
                total_payable=figures["total_payable"],
                valid_until=payload.valid_until,
                notes=payload.notes.strip() if payload.notes else None,
                created_by_user_id=user.id,
            )
        )
        return self.cost_sheets.get_with_relations(created.id) or created

    def assign_payment_schedule(
        self,
        unit_id: int,
        payload: AssignUnitPaymentScheduleRequest,
        user: User,
    ) -> list[UnitPaymentSchedule]:
        self._require_sales_access(user)
        unit = self._require_unit(unit_id, user)

        cost_sheet = self.cost_sheets.get_with_relations(payload.cost_sheet_id)
        if not cost_sheet or cost_sheet.unit_id != unit.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cost Sheet not found for this unit.",
            )

        template = self.templates.get_with_milestones(payload.template_id)
        if not template or not template.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Payment plan template not found.",
            )

        existing_schedule = self.schedules.list_for_unit(unit.id)
        if any(
            item.status in {ScheduleItemStatus.DEMANDED.value, ScheduleItemStatus.PAID.value}
            for item in existing_schedule
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot replace schedule because one or more installments are already demanded or paid.",
            )

        template_milestones = sorted(
            template.milestones or [], key=lambda m: m.sequence_order
        )
        if not template_milestones:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Selected payment plan template has no installments.",
            )

        project_milestones = (
            self.milestones.list_for_project(unit.project_id)
            if template.plan_type == PaymentPlanType.CLP.value
            else []
        )
        booking_date = payload.booking_date or date.today()
        total_payable = round(cost_sheet.total_payable, 2)

        schedule_rows: list[UnitPaymentSchedule] = []
        running_sum = 0.0
        for idx, tm in enumerate(template_milestones):
            if idx == len(template_milestones) - 1:
                amount_due = round(max(0.0, total_payable - running_sum), 2)
            else:
                amount_due = round(total_payable * (tm.percentage / 100.0), 2)
                running_sum = round(running_sum + amount_due, 2)

            linked_ms = (
                _resolve_project_milestone(
                    tm.construction_stage_name, unit.floor_id, project_milestones
                )
                if template.plan_type == PaymentPlanType.CLP.value
                else None
            )
            due_date = (
                booking_date + timedelta(days=tm.days_from_booking)
                if tm.days_from_booking is not None
                else None
            )

            schedule_rows.append(
                UnitPaymentSchedule(
                    project_id=unit.project_id,
                    unit_id=unit.id,
                    cost_sheet_id=cost_sheet.id,
                    template_id=template.id,
                    sequence_order=tm.sequence_order,
                    label=tm.label,
                    plan_type=template.plan_type,
                    percentage=tm.percentage,
                    amount_due=amount_due,
                    linked_milestone_id=linked_ms.id if linked_ms else None,
                    construction_stage_name=tm.construction_stage_name,
                    days_from_booking=tm.days_from_booking,
                    target_due_date=due_date,
                    status=ScheduleItemStatus.PENDING.value,
                    notes=tm.notes,
                )
            )

        return self.schedules.replace_unit_schedule(unit.id, schedule_rows)

    def render_cost_sheet_pdf(
        self, cost_sheet_id: int, user: User
    ) -> tuple[UnitCostSheet, bytes]:
        self._require_sales_access(user)
        sheet = self.cost_sheets.get_with_relations(cost_sheet_id)
        if not sheet:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Cost Sheet not found."
            )
        ProjectService._ensure_project_access(user, sheet.project_id)

        schedule_rows = self.schedules.list_for_cost_sheet(sheet.id)
        if not schedule_rows:
            schedule_rows = self.schedules.list_for_unit(sheet.unit_id)

        pdf_bytes = build_cost_sheet_pdf(
            to_cost_sheet_response(sheet),
            [to_schedule_item_response(item) for item in schedule_rows],
        )
        return sheet, pdf_bytes
