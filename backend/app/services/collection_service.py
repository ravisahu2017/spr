from datetime import date, timedelta
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.db.models.buyer import Buyer
from app.db.models.buyer_payment import BuyerPayment
from app.db.models.contractor_payment import ContractorPaymentMode
from app.db.models.demand_letter import DemandLetter, DemandLetterStatus
from app.db.models.master_option import MasterCategory
from app.db.models.payment_plan_template import PaymentPlanType
from app.db.models.project import Project
from app.db.models.project_milestone import ProjectMilestone
from app.db.models.unit import Unit, UnitStatus
from app.db.models.unit_cost_sheet import UnitCostSheet
from app.db.models.unit_payment_schedule import (
    ScheduleItemStatus,
    UnitPaymentSchedule,
)
from app.db.models.user import User, UserRole
from app.db.repositories.buyer_payment_repository import BuyerPaymentRepository
from app.db.repositories.buyer_repository import BuyerRepository
from app.db.repositories.demand_letter_repository import DemandLetterRepository
from app.db.repositories.project_milestone_repository import (
    ProjectMilestoneRepository,
)
from app.db.repositories.project_repository import ProjectRepository
from app.db.repositories.unit_cost_sheet_repository import UnitCostSheetRepository
from app.db.repositories.unit_payment_schedule_repository import (
    UnitPaymentScheduleRepository,
)
from app.db.repositories.unit_repository import UnitRepository
from app.models.collection import (
    BuyerKycResponse,
    BuyerKycUpsertRequest,
    BuyerPaymentCreateRequest,
    BuyerPaymentResponse,
    DemandLetterResponse,
    DemandTriggerSummaryResponse,
    ProjectCollectionBoardResponse,
    UnitCollectionLedgerRowResponse,
)
from app.models.notification import NotificationDispatchRequest
from app.services.master_service import MasterService
from app.services.notification_service import NotificationService
from app.services.pdf_service import (
    build_demand_letter_pdf,
    build_payment_receipt_pdf,
)
from app.services.project_service import ProjectService
from app.services.rbac_service import RBACService

BOOKED_OR_SOLD = {UnitStatus.BOOKED.value, UnitStatus.SOLD.value}
DEFAULT_DEMAND_DUE_DAYS = 15


def to_buyer_response(buyer: Buyer) -> BuyerKycResponse:
    unit = buyer.unit
    floor = unit.floor if unit else None
    return BuyerKycResponse(
        id=buyer.id,
        project_id=buyer.project_id,
        unit_id=buyer.unit_id,
        unit_number=unit.unit_number if unit else "",
        floor_name=floor.name if floor else "",
        full_name=buyer.full_name,
        phone=buyer.phone,
        email=buyer.email,
        pan_number=buyer.pan_number,
        aadhaar_last4=buyer.aadhaar_last4,
        address=buyer.address,
        co_applicant_name=buyer.co_applicant_name,
        co_applicant_phone=buyer.co_applicant_phone,
        co_applicant_pan=buyer.co_applicant_pan,
        notes=buyer.notes,
    )


def _is_demand_overdue(demand: DemandLetter, today: date) -> bool:
    return (
        demand.status
        in {
            DemandLetterStatus.ISSUED.value,
            DemandLetterStatus.PARTIALLY_PAID.value,
        }
        and demand.due_date < today
    )


def to_demand_response(
    demand: DemandLetter, today: date | None = None
) -> DemandLetterResponse:
    ref_day = today or date.today()
    unit = demand.unit
    floor = unit.floor if unit else None
    buyer = demand.buyer
    project = demand.project
    paid = round(sum(p.amount_received for p in (demand.payments or [])), 2)
    balance = round(max(0.0, demand.demand_amount - paid), 2)
    buyer_name = (
        buyer.full_name
        if buyer
        else (unit.buyer_name_ref if unit and unit.buyer_name_ref else "Allottee")
    )
    return DemandLetterResponse(
        id=demand.id,
        demand_number=demand.demand_number,
        project_id=demand.project_id,
        project_name=project.name if project else "",
        project_code=project.code if project else "",
        unit_id=demand.unit_id,
        unit_number=unit.unit_number if unit else "",
        floor_name=floor.name if floor else "",
        buyer_id=demand.buyer_id,
        buyer_name=buyer_name,
        buyer_phone=buyer.phone if buyer else None,
        buyer_address=buyer.address if buyer else None,
        schedule_item_id=demand.schedule_item_id,
        linked_milestone_id=demand.linked_milestone_id,
        milestone_label=demand.milestone_label,
        demand_date=demand.demand_date,
        due_date=demand.due_date,
        is_overdue=_is_demand_overdue(demand, ref_day),
        demand_amount=demand.demand_amount,
        amount_paid=paid,
        balance_remaining=balance,
        status=DemandLetterStatus(demand.status),
        notes=demand.notes,
    )


def to_buyer_payment_response(payment: BuyerPayment) -> BuyerPaymentResponse:
    unit = payment.unit
    floor = unit.floor if unit else None
    buyer = payment.buyer
    project = payment.project
    buyer_name = (
        buyer.full_name
        if buyer
        else (unit.buyer_name_ref if unit and unit.buyer_name_ref else "Allottee")
    )
    return BuyerPaymentResponse(
        id=payment.id,
        receipt_number=payment.receipt_number,
        project_id=payment.project_id,
        project_name=project.name if project else "",
        project_code=project.code if project else "",
        unit_id=payment.unit_id,
        unit_number=unit.unit_number if unit else "",
        floor_name=floor.name if floor else "",
        buyer_id=payment.buyer_id,
        buyer_name=buyer_name,
        buyer_phone=buyer.phone if buyer else None,
        buyer_pan=buyer.pan_number if buyer else None,
        buyer_address=buyer.address if buyer else None,
        demand_letter_id=payment.demand_letter_id,
        demand_number=payment.demand_letter.demand_number
        if payment.demand_letter
        else None,
        payment_date=payment.payment_date,
        amount_received=payment.amount_received,
        payment_mode=payment.payment_mode,
        reference_number=payment.reference_number,
        bank_name=payment.bank_name,
        recorded_by_name=payment.recorded_by.full_name if payment.recorded_by else "Staff",
        notes=payment.notes,
    )


class CollectionService:
    """Milestone-triggered Demand Letters, Buyer KYC, Split Receipts & Ledger."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.projects = ProjectRepository(db)
        self.units = UnitRepository(db)
        self.cost_sheets = UnitCostSheetRepository(db)
        self.schedules = UnitPaymentScheduleRepository(db)
        self.milestones = ProjectMilestoneRepository(db)
        self.buyers = BuyerRepository(db)
        self.demands = DemandLetterRepository(db)
        self.payments = BuyerPaymentRepository(db)

    @staticmethod
    def _require_collections_access(user: User) -> None:
        RBACService.require_roles(
            user, (UserRole.OWNER, UserRole.PROJECT_OWNER, UserRole.ACCOUNTS_SALES)
        )
        RBACService.require_capability(user, "can_manage_collections")

    def _unit_agreed_cost(self, unit: Unit, latest_sheet: UnitCostSheet | None) -> float:
        if latest_sheet is not None:
            return round(latest_sheet.total_payable, 2)
        base_price = round(unit.super_built_up_area_sqft * unit.rate_per_sqft, 2)
        return round(base_price + unit.plc_amount + unit.parking_charges, 2)

    def _issue_demand_for_schedule_item(
        self,
        project: Project,
        unit: Unit,
        item: UnitPaymentSchedule,
        milestone_label: str,
        buyer: Buyer | None,
        actor: User | None,
        today: date,
    ) -> DemandLetter | None:
        """Create a DemandLetter idempotently for one UnitPaymentSchedule installment."""
        if item.amount_due <= 0:
            return None
        if self.demands.get_by_schedule_item_id(item.id) is not None:
            return None

        seq = self.demands.count_for_project(project.id) + 1
        demand_number = f"DEM-{project.code}-{seq:04d}"
        due_date = (
            item.target_due_date
            if item.target_due_date and item.target_due_date >= today
            else today + timedelta(days=DEFAULT_DEMAND_DUE_DAYS)
        )

        created = self.demands.create(
            DemandLetter(
                demand_number=demand_number,
                project_id=project.id,
                unit_id=unit.id,
                buyer_id=buyer.id if buyer else None,
                schedule_item_id=item.id,
                linked_milestone_id=item.linked_milestone_id,
                milestone_label=milestone_label,
                demand_date=today,
                due_date=due_date,
                demand_amount=round(item.amount_due, 2),
                status=DemandLetterStatus.ISSUED.value,
                issued_by_user_id=actor.id if actor else None,
            )
        )
        self.schedules.update(item, {"status": ScheduleItemStatus.DEMANDED.value})
        if buyer and buyer.phone and isinstance(self.db, Session):
            NotificationService(self.db).dispatch_non_blocking(
                NotificationDispatchRequest(
                    event_key="demand_letter_issued",
                    project_id=project.id,
                    recipient_name=buyer.full_name,
                    recipient_phone=buyer.phone,
                    recipient_role="buyer",
                    context={
                        "demand_number": created.demand_number,
                        "project_name": project.name,
                        "unit_number": unit.unit_number,
                        "milestone_label": milestone_label,
                        "demand_amount": f"{created.demand_amount:,.2f}",
                        "due_date": created.due_date.strftime("%d-%b-%Y"),
                    },
                    reference_type="demand_letter",
                    reference_id=created.id,
                ),
                actor,
            )
        return created

    def upsert_buyer_kyc(
        self, project_id: int, payload: BuyerKycUpsertRequest, user: User
    ) -> Buyer:
        self._require_collections_access(user)
        ProjectService._ensure_project_access(user, project_id)
        if not self.projects.get(project_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Project not found."
            )
        unit = self.units.get_with_relations(payload.unit_id)
        if not unit or unit.project_id != project_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Unit not found for this project.",
            )

        existing = self.buyers.get_by_unit_id(unit.id)
        fields: dict[str, object] = {
            "full_name": payload.full_name.strip(),
            "phone": payload.phone.strip(),
            "email": payload.email.strip() if payload.email else None,
            "pan_number": payload.pan_number.strip().upper()
            if payload.pan_number
            else None,
            "aadhaar_last4": payload.aadhaar_last4.strip()
            if payload.aadhaar_last4
            else None,
            "address": payload.address.strip() if payload.address else None,
            "co_applicant_name": payload.co_applicant_name.strip()
            if payload.co_applicant_name
            else None,
            "co_applicant_phone": payload.co_applicant_phone.strip()
            if payload.co_applicant_phone
            else None,
            "co_applicant_pan": payload.co_applicant_pan.strip().upper()
            if payload.co_applicant_pan
            else None,
            "notes": payload.notes.strip() if payload.notes else None,
        }

        if not unit.buyer_name_ref:
            self.units.update(unit, {"buyer_name_ref": payload.full_name.strip()})

        if existing:
            saved = self.buyers.update(existing, fields)
            return self.buyers.get_by_unit_id(saved.unit_id) or saved

        created = self.buyers.create(
            Buyer(project_id=project_id, unit_id=unit.id, **fields)
        )
        return self.buyers.get_by_unit_id(created.unit_id) or created

    def trigger_demands_for_milestone(
        self, milestone: ProjectMilestone, actor: User | None = None
    ) -> list[DemandLetter]:
        """Auto-generate demand letters for booked CLP units when a milestone reaches 100% verified."""
        if not isinstance(getattr(milestone, "id", None), int):
            return []
        if milestone.completion_percentage < 100 or not milestone.is_verified:
            return []

        project = self.projects.get(milestone.project_id)
        if not project or not isinstance(getattr(project, "code", None), str):
            return []

        schedule_items = self.schedules.list_by_milestone(milestone.id)
        if not schedule_items:
            return []

        today = date.today()
        label = (
            f"{milestone.floor.name} · {milestone.stage_name}"
            if milestone.floor
            else milestone.stage_name
        )
        created_letters: list[DemandLetter] = []

        for item in schedule_items:
            unit = self.units.get_with_relations(item.unit_id)
            if not unit or unit.status not in BOOKED_OR_SOLD:
                continue
            buyer = self.buyers.get_by_unit_id(unit.id)
            letter = self._issue_demand_for_schedule_item(
                project=project,
                unit=unit,
                item=item,
                milestone_label=label,
                buyer=buyer,
                actor=actor,
                today=today,
            )
            if letter is not None:
                created_letters.append(letter)
        return created_letters

    def run_project_demand_check(
        self, project_id: int, user: User
    ) -> DemandTriggerSummaryResponse:
        """Scan verified milestones and due time-linked installments for missing demand letters."""
        self._require_collections_access(user)
        ProjectService._ensure_project_access(user, project_id)
        project = self.projects.get(project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Project not found."
            )

        today = date.today()
        units_by_id = {u.id: u for u in self.units.list_for_project(project_id)}
        buyers_by_unit = {b.unit_id: b for b in self.buyers.list_for_project(project_id)}
        schedule_items = self.schedules.list_for_project(project_id)

        created_numbers: list[str] = []
        for item in schedule_items:
            unit = units_by_id.get(item.unit_id)
            if not unit or unit.status not in BOOKED_OR_SOLD:
                continue
            if item.status == ScheduleItemStatus.PAID.value:
                continue

            should_demand = False
            label = item.label
            if item.plan_type == PaymentPlanType.CLP.value:
                ms = item.linked_milestone
                if ms and ms.completion_percentage >= 100 and ms.is_verified:
                    should_demand = True
                    label = (
                        f"{ms.floor.name} · {ms.stage_name}"
                        if ms.floor
                        else ms.stage_name
                    )
                elif item.days_from_booking == 0 and item.linked_milestone_id is None:
                    should_demand = True
            else:
                if item.target_due_date is not None and item.target_due_date <= today:
                    should_demand = True

            if not should_demand:
                continue

            letter = self._issue_demand_for_schedule_item(
                project=project,
                unit=unit,
                item=item,
                milestone_label=label,
                buyer=buyers_by_unit.get(unit.id),
                actor=user,
                today=today,
            )
            if letter is not None:
                created_numbers.append(letter.demand_number)

        return DemandTriggerSummaryResponse(
            demands_created=len(created_numbers),
            created_demand_numbers=created_numbers,
        )

    def record_payment(
        self, project_id: int, payload: BuyerPaymentCreateRequest, user: User
    ) -> BuyerPayment:
        self._require_collections_access(user)
        ProjectService._ensure_project_access(user, project_id)
        project = self.projects.get(project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Project not found."
            )
        unit = self.units.get_with_relations(payload.unit_id)
        if not unit or unit.project_id != project_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Unit not found for this project.",
            )
        if unit.status not in BOOKED_OR_SOLD:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unit '{unit.unit_number}' must be Booked or Sold before recording collections.",
            )

        unit_sheets = self.cost_sheets.list_for_unit(unit.id)
        latest_sheet = unit_sheets[0] if unit_sheets else None
        total_unit_cost = self._unit_agreed_cost(unit, latest_sheet)
        already_collected = self.payments.sum_for_unit(unit.id)
        remaining_unit_balance = round(total_unit_cost - already_collected, 2)

        if not payload.override_balance_cap and payload.amount_received > remaining_unit_balance:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Payment ₹{payload.amount_received:,.2f} exceeds remaining unit balance "
                    f"₹{max(0.0, remaining_unit_balance):,.2f}."
                ),
            )

        demand: DemandLetter | None = None
        if payload.demand_letter_id is not None:
            demand = self.demands.get_with_relations(payload.demand_letter_id)
            if not demand or demand.unit_id != unit.id:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Demand letter not found for this unit.",
                )

        payment_mode = MasterService(self.db).validate_active_code(
            MasterCategory.PAYMENT_MODE,
            payload.payment_mode,
            fallback_codes={m.value for m in ContractorPaymentMode},
        )
        buyer = self.buyers.get_by_unit_id(unit.id)
        seq = self.payments.count_for_project(project_id) + 1
        receipt_number = f"RCPT-{project.code}-{seq:04d}"

        created = self.payments.create(
            BuyerPayment(
                receipt_number=receipt_number,
                project_id=project_id,
                unit_id=unit.id,
                buyer_id=buyer.id if buyer else None,
                demand_letter_id=demand.id if demand else None,
                payment_date=payload.payment_date,
                amount_received=round(payload.amount_received, 2),
                payment_mode=payment_mode,
                reference_number=payload.reference_number.strip()
                if payload.reference_number
                else None,
                bank_name=payload.bank_name.strip() if payload.bank_name else None,
                recorded_by_user_id=user.id,
                notes=payload.notes.strip() if payload.notes else None,
            )
        )

        if demand is not None:
            total_for_demand = self.payments.sum_for_demand(demand.id)
            if round(total_for_demand, 2) >= round(demand.demand_amount, 2):
                self.demands.update(demand, {"status": DemandLetterStatus.PAID.value})
                if demand.schedule_item is not None:
                    self.schedules.update(
                        demand.schedule_item, {"status": ScheduleItemStatus.PAID.value}
                    )
            else:
                self.demands.update(
                    demand, {"status": DemandLetterStatus.PARTIALLY_PAID.value}
                )

        loaded = self.payments.get_with_relations(created.id) or created
        if buyer and buyer.phone and isinstance(self.db, Session):
            NotificationService(self.db).dispatch_non_blocking(
                NotificationDispatchRequest(
                    event_key="payment_receipt_issued",
                    project_id=project_id,
                    recipient_name=buyer.full_name,
                    recipient_phone=buyer.phone,
                    recipient_role="buyer",
                    context={
                        "receipt_number": created.receipt_number,
                        "project_name": project.name,
                        "unit_number": unit.unit_number,
                        "amount_received": f"{created.amount_received:,.2f}",
                        "payment_mode": created.payment_mode.upper().replace("_", "/"),
                        "payment_date": created.payment_date.strftime("%d-%b-%Y"),
                        "reference_number": created.reference_number or "-",
                    },
                    reference_type="buyer_payment",
                    reference_id=created.id,
                ),
                user,
            )
        return loaded

    def render_demand_letter_pdf(
        self, demand_id: int, user: User
    ) -> tuple[DemandLetter, bytes]:
        self._require_collections_access(user)
        demand = self.demands.get_with_relations(demand_id)
        if not demand:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Demand letter not found.",
            )
        ProjectService._ensure_project_access(user, demand.project_id)
        unit = demand.unit
        sheets = self.cost_sheets.list_for_unit(demand.unit_id)
        latest_sheet = sheets[0] if sheets else None
        total_unit_cost = (
            self._unit_agreed_cost(unit, latest_sheet) if unit else demand.demand_amount
        )
        cumulative_received = self.payments.sum_for_unit(demand.unit_id)
        pdf_bytes = build_demand_letter_pdf(
            to_demand_response(demand),
            total_unit_cost=total_unit_cost,
            cumulative_received=cumulative_received,
        )
        return demand, pdf_bytes

    def render_payment_receipt_pdf(
        self, payment_id: int, user: User
    ) -> tuple[BuyerPayment, bytes]:
        self._require_collections_access(user)
        payment = self.payments.get_with_relations(payment_id)
        if not payment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Payment receipt not found.",
            )
        ProjectService._ensure_project_access(user, payment.project_id)
        unit = payment.unit
        sheets = self.cost_sheets.list_for_unit(payment.unit_id)
        latest_sheet = sheets[0] if sheets else None
        total_unit_cost = (
            self._unit_agreed_cost(unit, latest_sheet) if unit else payment.amount_received
        )
        cumulative_received = self.payments.sum_for_unit(payment.unit_id)
        pdf_bytes = build_payment_receipt_pdf(
            to_buyer_payment_response(payment),
            total_unit_cost=total_unit_cost,
            cumulative_received=cumulative_received,
        )
        return payment, pdf_bytes

    def get_project_collections_board(
        self, project_id: int, user: User
    ) -> ProjectCollectionBoardResponse:
        self._require_collections_access(user)
        ProjectService._ensure_project_access(user, project_id)
        project = self.projects.get(project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Project not found."
            )

        units = [
            u
            for u in self.units.list_for_project(project_id)
            if u.status in BOOKED_OR_SOLD
        ]
        buyers = self.buyers.list_for_project(project_id)
        buyers_by_unit = {b.unit_id: b for b in buyers}
        sheets_by_unit: dict[int, UnitCostSheet] = {}
        for sheet in self.cost_sheets.list_for_project(project_id):
            if sheet.unit_id not in sheets_by_unit:
                sheets_by_unit[sheet.unit_id] = sheet

        demands = self.demands.list_for_project(project_id)
        payments = self.payments.list_for_project(project_id)
        today = date.today()
        demand_responses = [to_demand_response(d, today) for d in demands]

        demands_by_unit: dict[int, list[DemandLetterResponse]] = {}
        for d in demand_responses:
            demands_by_unit.setdefault(d.unit_id, []).append(d)

        payments_by_unit: dict[int, float] = {}
        for p in payments:
            payments_by_unit[p.unit_id] = round(
                payments_by_unit.get(p.unit_id, 0.0) + p.amount_received, 2
            )

        unit_ledger: list[UnitCollectionLedgerRowResponse] = []
        for unit in units:
            buyer = buyers_by_unit.get(unit.id)
            total_cost = self._unit_agreed_cost(unit, sheets_by_unit.get(unit.id))
            unit_demands = demands_by_unit.get(unit.id, [])
            total_demanded = round(
                sum(
                    d.demand_amount
                    for d in unit_demands
                    if d.status != DemandLetterStatus.CANCELLED
                ),
                2,
            )
            total_collected = payments_by_unit.get(unit.id, 0.0)
            balance_due = round(max(0.0, total_cost - total_collected), 2)
            overdue_amt = round(
                sum(d.balance_remaining for d in unit_demands if d.is_overdue), 2
            )
            open_demand = next(
                (d for d in unit_demands if d.balance_remaining > 0), None
            )

            unit_ledger.append(
                UnitCollectionLedgerRowResponse(
                    unit_id=unit.id,
                    unit_number=unit.unit_number,
                    floor_name=unit.floor.name if unit.floor else "",
                    unit_type=unit.unit_type,
                    unit_status=UnitStatus(unit.status),
                    buyer_id=buyer.id if buyer else None,
                    buyer_name=buyer.full_name
                    if buyer
                    else (unit.buyer_name_ref or "Pending KYC"),
                    buyer_phone=buyer.phone if buyer else None,
                    co_applicant_name=buyer.co_applicant_name if buyer else None,
                    total_unit_cost=total_cost,
                    total_demanded=total_demanded,
                    total_collected=total_collected,
                    balance_due=balance_due,
                    overdue_amount=overdue_amt,
                    has_overdue=overdue_amt > 0,
                    next_due_label=(
                        f"{open_demand.milestone_label} (Due {open_demand.due_date})"
                        if open_demand
                        else None
                    ),
                )
            )

        total_receivable = round(sum(r.total_unit_cost for r in unit_ledger), 2)
        total_demanded = round(sum(r.total_demanded for r in unit_ledger), 2)
        total_collected = round(sum(r.total_collected for r in unit_ledger), 2)
        overdue_demands = [d for d in demand_responses if d.is_overdue]

        return ProjectCollectionBoardResponse(
            project_id=project.id,
            project_name=project.name,
            project_code=project.code,
            booked_units_count=len(unit_ledger),
            total_receivable=total_receivable,
            total_demanded=total_demanded,
            total_collected=total_collected,
            pending_balance=round(max(0.0, total_receivable - total_collected), 2),
            overdue_amount=round(
                sum(d.balance_remaining for d in overdue_demands), 2
            ),
            overdue_demands_count=len(overdue_demands),
            unit_ledger=unit_ledger,
            demand_letters=demand_responses,
            payments=[to_buyer_payment_response(p) for p in payments],
            buyers=[to_buyer_response(b) for b in buyers],
        )
