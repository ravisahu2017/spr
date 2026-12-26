from datetime import date, datetime, timezone
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.db.models.contractor_bill import (
    ContractorBill,
    ContractorBillStatus,
    ContractorBillType,
)
from app.db.models.contractor_payment import ContractorPayment, ContractorPaymentMode
from app.db.models.contractor_work_order import ContractorWorkOrder, WorkOrderStatus
from app.db.models.master_option import MasterCategory
from app.db.models.project_milestone import ProjectMilestone
from app.db.models.user import User, UserRole
from app.db.models.vendor_contractor import (
    SUPPLIER_VENDOR_TYPES,
    VendorContractor,
    VendorType,
)
from app.db.repositories.contractor_bill_repository import ContractorBillRepository
from app.db.repositories.contractor_payment_repository import ContractorPaymentRepository
from app.db.repositories.contractor_work_order_repository import (
    ContractorWorkOrderRepository,
)
from app.db.repositories.project_milestone_repository import ProjectMilestoneRepository
from app.db.repositories.project_repository import ProjectRepository
from app.db.repositories.vendor_contractor_repository import VendorContractorRepository
from app.db.seed_data import SAMPLE_VENDORS_CONTRACTORS
from app.models.contractor import (
    ContractorBillCreateRequest,
    ContractorBillResponse,
    ContractorPaymentCreateRequest,
    ContractorPaymentResponse,
    ContractorWorkOrderCreateRequest,
    ContractorWorkOrderResponse,
    ProjectContractorBoardResponse,
    VendorContractorCreateRequest,
    VendorContractorResponse,
    VendorContractorUpdateRequest,
    VendorLedgerSummaryResponse,
)
from app.services.master_service import MasterService
from app.services.project_service import ProjectService
from app.services.rbac_service import RBACService


def to_vendor_response(vendor: VendorContractor) -> VendorContractorResponse:
    return VendorContractorResponse(
        id=vendor.id,
        name=vendor.name,
        vendor_type=vendor.vendor_type,
        contact_person=vendor.contact_person,
        phone=vendor.phone,
        email=vendor.email,
        pan_number=vendor.pan_number,
        gst_number=vendor.gst_number,
        bank_account_name=vendor.bank_account_name,
        bank_account_number=vendor.bank_account_number,
        bank_ifsc=vendor.bank_ifsc,
        bank_name=vendor.bank_name,
        agreed_rate_summary=vendor.agreed_rate_summary,
        credit_terms_days=vendor.credit_terms_days,
        supplied_categories=vendor.supplied_categories,
        city=vendor.city,
        opening_balance=round(float(vendor.opening_balance or 0.0), 2),
        opening_balance_date=vendor.opening_balance_date,
        opening_balance_notes=vendor.opening_balance_notes,
        is_active=vendor.is_active,
    )


def to_work_order_response(wo: ContractorWorkOrder) -> ContractorWorkOrderResponse:
    vendor = wo.vendor
    return ContractorWorkOrderResponse(
        id=wo.id,
        work_order_number=wo.work_order_number,
        project_id=wo.project_id,
        vendor_id=wo.vendor_id,
        vendor_name=vendor.name if vendor else "",
        vendor_type=vendor.vendor_type if vendor else VendorType.OTHER.value,
        scope_description=wo.scope_description,
        contract_amount=wo.contract_amount,
        retention_percentage=wo.retention_percentage,
        status=WorkOrderStatus(wo.status),
        notes=wo.notes,
        created_at=wo.created_at,
    )


def _milestone_label(milestone: ProjectMilestone | None) -> str | None:
    if not milestone:
        return None
    if milestone.floor:
        return f"{milestone.floor.name} · {milestone.stage_name}"
    return milestone.stage_name


def _milestone_gate_passed(milestone: ProjectMilestone | None) -> bool:
    if milestone is None:
        return True
    return milestone.completion_percentage >= 100 and bool(milestone.is_verified)


def to_bill_response(bill: ContractorBill) -> ContractorBillResponse:
    paid = round(sum(p.amount_paid for p in (bill.payments or [])), 2)
    balance = round(max(0.0, bill.net_payable - paid), 2)
    milestone = bill.linked_milestone
    return ContractorBillResponse(
        id=bill.id,
        bill_number=bill.bill_number,
        project_id=bill.project_id,
        work_order_id=bill.work_order_id,
        work_order_number=bill.work_order.work_order_number if bill.work_order else "",
        vendor_id=bill.vendor_id,
        vendor_name=bill.vendor.name if bill.vendor else "",
        linked_milestone_id=bill.linked_milestone_id,
        milestone_label=_milestone_label(milestone),
        milestone_completion_percentage=(
            milestone.completion_percentage if milestone else None
        ),
        milestone_is_verified=milestone.is_verified if milestone else None,
        milestone_gate_passed=_milestone_gate_passed(milestone),
        bill_type=ContractorBillType(bill.bill_type),
        bill_date=bill.bill_date,
        gross_amount=bill.gross_amount,
        retention_held=bill.retention_held,
        advance_adjusted=bill.advance_adjusted,
        net_payable=bill.net_payable,
        amount_paid=paid,
        balance_remaining=balance,
        status=ContractorBillStatus(bill.status),
        approved_at=bill.approved_at,
        notes=bill.notes,
    )


def to_payment_response(payment: ContractorPayment) -> ContractorPaymentResponse:
    return ContractorPaymentResponse(
        id=payment.id,
        payment_number=payment.payment_number,
        project_id=payment.project_id,
        vendor_id=payment.vendor_id,
        vendor_name=payment.vendor.name if payment.vendor else "",
        bill_id=payment.bill_id,
        bill_number=payment.bill.bill_number if payment.bill else "",
        payment_date=payment.payment_date,
        amount_paid=payment.amount_paid,
        payment_mode=payment.payment_mode,
        reference_number=payment.reference_number,
        recorded_by_name=payment.recorded_by.full_name if payment.recorded_by else "Staff",
        notes=payment.notes,
    )


def build_directory_party(
    name: str,
    vendor_type: VendorType | str,
    contact_person: str | None,
    phone: str,
    email: str | None,
    pan_number: str | None,
    gst_number: str | None,
    bank_account_name: str | None,
    bank_account_number: str | None,
    bank_ifsc: str | None,
    bank_name: str | None,
    agreed_rate_summary: str | None,
    credit_terms_days: int,
    supplied_categories: str | None,
    city: str,
    opening_balance: float = 0.0,
    opening_balance_date: date | None = None,
    opening_balance_notes: str | None = None,
) -> VendorContractor:
    """Construct a normalized VendorContractor ORM entity."""
    return VendorContractor(
        name=name.strip(),
        vendor_type=vendor_type.value if isinstance(vendor_type, VendorType) else str(vendor_type),
        contact_person=contact_person.strip() if contact_person else None,
        phone=phone.strip(),
        email=email.strip() if email else None,
        pan_number=pan_number.strip().upper() if pan_number else None,
        gst_number=gst_number.strip().upper() if gst_number else None,
        bank_account_name=bank_account_name.strip() if bank_account_name else None,
        bank_account_number=bank_account_number.strip() if bank_account_number else None,
        bank_ifsc=bank_ifsc.strip().upper() if bank_ifsc else None,
        bank_name=bank_name.strip() if bank_name else None,
        agreed_rate_summary=agreed_rate_summary.strip() if agreed_rate_summary else None,
        credit_terms_days=credit_terms_days,
        supplied_categories=supplied_categories.strip() if supplied_categories else None,
        city=city.strip(),
        opening_balance=round(float(opening_balance or 0.0), 2),
        opening_balance_date=opening_balance_date,
        opening_balance_notes=(
            opening_balance_notes.strip() if opening_balance_notes else None
        ),
        is_active=True,
    )


def apply_directory_updates(
    repo: VendorContractorRepository, vendor: VendorContractor, payload: object
) -> VendorContractor:
    """Apply normalized updates for contractor or supplier directory entries."""
    updates: dict[str, object] = {}
    for field in (
        "contact_person",
        "phone",
        "email",
        "bank_account_name",
        "bank_account_number",
        "bank_name",
        "agreed_rate_summary",
        "credit_terms_days",
        "supplied_categories",
        "opening_balance",
        "opening_balance_date",
        "opening_balance_notes",
        "is_active",
    ):
        val = getattr(payload, field, None)
        if val is not None:
            if field == "opening_balance":
                updates[field] = round(float(val), 2)
            else:
                updates[field] = val.strip() if isinstance(val, str) else val
    fields_set = getattr(payload, "model_fields_set", set())
    for nullable_field in ("opening_balance_date", "opening_balance_notes"):
        if nullable_field in fields_set and getattr(payload, nullable_field, None) is None:
            updates[nullable_field] = None
    for upper_field in ("pan_number", "gst_number", "bank_ifsc"):
        val = getattr(payload, upper_field, None)
        if val is not None:
            updates[upper_field] = val.strip().upper() or None
    return repo.update(vendor, updates)


class ContractorService:
    """Contractor directory, milestone-gated payouts, retention, and contractor ledger."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.projects = ProjectRepository(db)
        self.milestones = ProjectMilestoneRepository(db)
        self.vendors = VendorContractorRepository(db)
        self.work_orders = ContractorWorkOrderRepository(db)
        self.bills = ContractorBillRepository(db)
        self.payments = ContractorPaymentRepository(db)

    @staticmethod
    def _require_finance_access(user: User) -> None:
        RBACService.require_roles(
            user, (UserRole.OWNER, UserRole.PROJECT_OWNER, UserRole.ACCOUNTS_SALES)
        )

    def ensure_default_vendors(self) -> list[VendorContractor]:
        """Idempotently populate initial Ghaziabad contractors and suppliers."""
        existing = self.vendors.list_vendors()
        if existing:
            return existing

        for item in SAMPLE_VENDORS_CONTRACTORS:
            name = str(item["name"])
            if not self.vendors.get_by_name(name):
                self.vendors.create(
                    VendorContractor(
                        name=name,
                        vendor_type=str(item["vendor_type"]),
                        contact_person=item.get("contact_person"),
                        phone=str(item["phone"]),
                        email=item.get("email"),
                        pan_number=item.get("pan_number"),
                        gst_number=item.get("gst_number"),
                        bank_account_name=item.get("bank_account_name"),
                        bank_account_number=item.get("bank_account_number"),
                        bank_ifsc=item.get("bank_ifsc"),
                        bank_name=item.get("bank_name"),
                        agreed_rate_summary=item.get("agreed_rate_summary"),
                        credit_terms_days=int(item.get("credit_terms_days", 30)),
                        supplied_categories=item.get("supplied_categories"),
                        city=str(item.get("city", "Ghaziabad")),
                        is_active=True,
                    )
                )
        return self.vendors.list_vendors()

    def list_vendors(self, user: User) -> list[VendorContractor]:
        """List active/registered execution contractors (excluding material suppliers)."""
        self._require_finance_access(user)
        return [
            v
            for v in self.ensure_default_vendors()
            if v.vendor_type not in SUPPLIER_VENDOR_TYPES
        ]

    def create_vendor(
        self, payload: VendorContractorCreateRequest, user: User
    ) -> VendorContractor:
        self._require_finance_access(user)
        if payload.vendor_type.strip() == VendorType.MATERIAL_SUPPLIER.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Material suppliers must be registered in the dedicated Vendors directory.",
            )
        trade_code = MasterService(self.db).validate_active_code(
            MasterCategory.CONTRACTOR_TRADE,
            payload.vendor_type,
            fallback_codes={
                v.value for v in VendorType if v != VendorType.MATERIAL_SUPPLIER
            },
        )
        name = payload.name.strip()
        if self.vendors.get_by_name(name):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Contractor '{name}' already exists.",
            )
        return self.vendors.create(
            build_directory_party(
                name=name,
                vendor_type=trade_code,
                contact_person=payload.contact_person,
                phone=payload.phone,
                email=payload.email,
                pan_number=payload.pan_number,
                gst_number=payload.gst_number,
                bank_account_name=payload.bank_account_name,
                bank_account_number=payload.bank_account_number,
                bank_ifsc=payload.bank_ifsc,
                bank_name=payload.bank_name,
                agreed_rate_summary=payload.agreed_rate_summary,
                credit_terms_days=payload.credit_terms_days,
                supplied_categories=payload.supplied_categories,
                city=payload.city,
                opening_balance=payload.opening_balance,
                opening_balance_date=payload.opening_balance_date,
                opening_balance_notes=payload.opening_balance_notes,
            )
        )

    def update_vendor(
        self, vendor_id: int, payload: VendorContractorUpdateRequest, user: User
    ) -> VendorContractor:
        self._require_finance_access(user)
        vendor = self.vendors.get(vendor_id)
        if not vendor or vendor.vendor_type in SUPPLIER_VENDOR_TYPES:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Contractor not found."
            )
        return apply_directory_updates(self.vendors, vendor, payload)

    def create_work_order(
        self, project_id: int, payload: ContractorWorkOrderCreateRequest, user: User
    ) -> ContractorWorkOrder:
        self._require_finance_access(user)
        ProjectService._ensure_project_access(user, project_id)
        project = self.projects.get(project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Project not found."
            )
        vendor = self.vendors.get(payload.vendor_id)
        if not vendor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Contractor not found."
            )
        if vendor.vendor_type == VendorType.MATERIAL_SUPPLIER.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Work Orders apply only to execution contractors. Raise a Purchase Order for material suppliers.",
            )

        seq = self.work_orders.count_for_project(project_id) + 1
        wo_number = f"WO-{project.code}-{seq:04d}"
        return self.work_orders.create(
            ContractorWorkOrder(
                work_order_number=wo_number,
                project_id=project_id,
                vendor_id=payload.vendor_id,
                scope_description=payload.scope_description.strip(),
                contract_amount=payload.contract_amount,
                retention_percentage=payload.retention_percentage,
                status=WorkOrderStatus.ACTIVE.value,
                notes=payload.notes.strip() if payload.notes else None,
            )
        )

    def create_bill(
        self, project_id: int, payload: ContractorBillCreateRequest, user: User
    ) -> ContractorBill:
        self._require_finance_access(user)
        ProjectService._ensure_project_access(user, project_id)
        project = self.projects.get(project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Project not found."
            )
        wo = self.work_orders.get(payload.work_order_id)
        if not wo or wo.project_id != project_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Work order not found for this project.",
            )
        if payload.linked_milestone_id is not None:
            milestone = self.milestones.get(payload.linked_milestone_id)
            if not milestone or milestone.project_id != project_id:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Linked milestone not found for this project.",
                )

        if payload.retention_held is not None:
            retention = payload.retention_held
        elif payload.bill_type == ContractorBillType.MILESTONE_TRANCHE:
            retention = round(payload.gross_amount * (wo.retention_percentage / 100.0), 2)
        else:
            retention = 0.0

        net_payable = round(
            payload.gross_amount - retention - payload.advance_adjusted, 2
        )
        if net_payable <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Net payable must be greater than zero after retention and advance deductions.",
            )

        seq = self.bills.count_for_project(project_id) + 1
        bill_number = f"BILL-{project.code}-{seq:04d}"
        created = self.bills.create(
            ContractorBill(
                bill_number=bill_number,
                project_id=project_id,
                work_order_id=wo.id,
                vendor_id=wo.vendor_id,
                linked_milestone_id=payload.linked_milestone_id,
                bill_type=payload.bill_type.value,
                bill_date=payload.bill_date,
                gross_amount=payload.gross_amount,
                retention_held=retention,
                advance_adjusted=payload.advance_adjusted,
                net_payable=net_payable,
                status=ContractorBillStatus.PENDING_APPROVAL.value,
                notes=payload.notes.strip() if payload.notes else None,
            )
        )
        return self.bills.get_with_relations(created.id) or created

    def approve_bill(self, bill_id: int, user: User) -> ContractorBill:
        RBACService.require_roles(user, (UserRole.OWNER, UserRole.PROJECT_OWNER))
        bill = self.bills.get_with_relations(bill_id)
        if not bill:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Contractor bill not found."
            )
        ProjectService._ensure_project_access(user, bill.project_id)
        if bill.status != ContractorBillStatus.PENDING_APPROVAL.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Bill '{bill.bill_number}' is already '{bill.status}'.",
            )

        if (
            bill.bill_type == ContractorBillType.MILESTONE_TRANCHE.value
            and bill.linked_milestone_id is not None
        ):
            milestone = bill.linked_milestone
            if not _milestone_gate_passed(milestone):
                label = _milestone_label(milestone) or f"Milestone #{bill.linked_milestone_id}"
                pct = milestone.completion_percentage if milestone else 0
                verified = milestone.is_verified if milestone else False
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"Milestone tranche gated: '{label}' is {pct}% complete "
                        f"(verified={verified}). Complete 100% and verify in Construction Tracker before approval."
                    ),
                )

        self.bills.update(
            bill,
            {
                "status": ContractorBillStatus.APPROVED.value,
                "approved_by_user_id": user.id,
                "approved_at": datetime.now(timezone.utc),
            },
        )
        return self.bills.get_with_relations(bill.id) or bill

    def reject_bill(self, bill_id: int, user: User) -> ContractorBill:
        RBACService.require_roles(user, (UserRole.OWNER, UserRole.PROJECT_OWNER))
        bill = self.bills.get_with_relations(bill_id)
        if not bill:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Contractor bill not found."
            )
        ProjectService._ensure_project_access(user, bill.project_id)
        if bill.status != ContractorBillStatus.PENDING_APPROVAL.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only pending bills can be rejected.",
            )
        self.bills.update(bill, {"status": ContractorBillStatus.REJECTED.value})
        return self.bills.get_with_relations(bill.id) or bill

    def record_payment(
        self, project_id: int, payload: ContractorPaymentCreateRequest, user: User
    ) -> ContractorPayment:
        self._require_finance_access(user)
        ProjectService._ensure_project_access(user, project_id)
        project = self.projects.get(project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Project not found."
            )
        bill = self.bills.get_with_relations(payload.bill_id)
        if not bill or bill.project_id != project_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Contractor bill not found for this project.",
            )
        if bill.status not in {
            ContractorBillStatus.APPROVED.value,
            ContractorBillStatus.PARTIALLY_PAID.value,
        }:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Bill must be approved before recording payment.",
            )
        if (
            bill.bill_type == ContractorBillType.MILESTONE_TRANCHE.value
            and bill.linked_milestone_id is not None
            and not _milestone_gate_passed(bill.linked_milestone)
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Linked floor milestone is not 100% verified.",
            )

        already_paid = self.payments.sum_for_bill(bill.id)
        remaining = round(bill.net_payable - already_paid, 2)
        if payload.amount_paid > remaining:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Payment ₹{payload.amount_paid:,.2f} exceeds remaining bill balance ₹{remaining:,.2f}.",
            )

        payment_mode = MasterService(self.db).validate_active_code(
            MasterCategory.PAYMENT_MODE,
            payload.payment_mode,
            fallback_codes={m.value for m in ContractorPaymentMode},
        )
        seq = self.payments.count_for_project(project_id) + 1
        payment_number = f"PAY-{project.code}-{seq:04d}"
        created = self.payments.create(
            ContractorPayment(
                payment_number=payment_number,
                project_id=project_id,
                vendor_id=bill.vendor_id,
                bill_id=bill.id,
                payment_date=payload.payment_date,
                amount_paid=payload.amount_paid,
                payment_mode=payment_mode,
                reference_number=payload.reference_number.strip()
                if payload.reference_number
                else None,
                recorded_by_user_id=user.id,
                notes=payload.notes.strip() if payload.notes else None,
            )
        )

        new_status = (
            ContractorBillStatus.PAID
            if round(already_paid + payload.amount_paid, 2) >= bill.net_payable
            else ContractorBillStatus.PARTIALLY_PAID
        )
        self.bills.update(bill, {"status": new_status.value})
        return created

    def get_project_contractor_board(
        self, project_id: int, user: User
    ) -> ProjectContractorBoardResponse:
        self._require_finance_access(user)
        ProjectService._ensure_project_access(user, project_id)
        project = self.projects.get(project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Project not found."
            )

        self.ensure_default_vendors()
        work_orders = [
            wo
            for wo in self.work_orders.list_for_project(project_id)
            if not wo.vendor or wo.vendor.vendor_type not in SUPPLIER_VENDOR_TYPES
        ]
        bills = [
            b
            for b in self.bills.list_for_project(project_id)
            if not b.vendor or b.vendor.vendor_type not in SUPPLIER_VENDOR_TYPES
        ]
        payments = [
            p
            for p in self.payments.list_for_project(project_id)
            if not p.vendor or p.vendor.vendor_type not in SUPPLIER_VENDOR_TYPES
        ]

        ledger_map: dict[int, dict[str, object]] = {}

        def ensure_vendor_entry(
            vendor_id: int,
            vendor_name: str,
            vendor_type: str,
            opening_balance: float = 0.0,
            opening_balance_date: date | None = None,
        ) -> dict[str, object]:
            if vendor_id not in ledger_map:
                ob = round(float(opening_balance or 0.0), 2)
                ledger_map[vendor_id] = {
                    "vendor_id": vendor_id,
                    "vendor_name": vendor_name,
                    "vendor_type": vendor_type,
                    "opening_balance": ob,
                    "opening_balance_date": opening_balance_date,
                    "total_contract_value": 0.0,
                    "total_gross_billed": 0.0,
                    "advances_paid": 0.0,
                    "retention_held_balance": 0.0,
                    "total_paid": 0.0,
                    "net_balance_payable": ob,
                    "pending_approval_amount": 0.0,
                }
            return ledger_map[vendor_id]

        for wo in work_orders:
            if wo.status == WorkOrderStatus.CANCELLED.value:
                continue
            v_type = wo.vendor.vendor_type if wo.vendor else VendorType.OTHER.value
            entry = ensure_vendor_entry(
                wo.vendor_id,
                wo.vendor.name if wo.vendor else "",
                v_type,
                wo.vendor.opening_balance if wo.vendor else 0.0,
                wo.vendor.opening_balance_date if wo.vendor else None,
            )
            entry["total_contract_value"] = round(
                float(entry["total_contract_value"]) + wo.contract_amount, 2
            )

        for bill in bills:
            if bill.status == ContractorBillStatus.REJECTED.value:
                continue
            v_type = bill.vendor.vendor_type if bill.vendor else VendorType.OTHER.value
            entry = ensure_vendor_entry(
                bill.vendor_id,
                bill.vendor.name if bill.vendor else "",
                v_type,
                bill.vendor.opening_balance if bill.vendor else 0.0,
                bill.vendor.opening_balance_date if bill.vendor else None,
            )
            entry["total_gross_billed"] = round(
                float(entry["total_gross_billed"]) + bill.gross_amount, 2
            )

            bill_paid = round(sum(p.amount_paid for p in (bill.payments or [])), 2)
            entry["total_paid"] = round(float(entry["total_paid"]) + bill_paid, 2)

            if bill.bill_type == ContractorBillType.ADVANCE.value:
                entry["advances_paid"] = round(
                    float(entry["advances_paid"]) + bill_paid, 2
                )
            if bill.status in {
                ContractorBillStatus.APPROVED.value,
                ContractorBillStatus.PARTIALLY_PAID.value,
                ContractorBillStatus.PAID.value,
            }:
                if bill.bill_type == ContractorBillType.RETENTION_RELEASE.value:
                    entry["retention_held_balance"] = round(
                        float(entry["retention_held_balance"]) - bill.gross_amount, 2
                    )
                else:
                    entry["retention_held_balance"] = round(
                        float(entry["retention_held_balance"]) + bill.retention_held, 2
                    )

            if bill.status == ContractorBillStatus.PENDING_APPROVAL.value:
                entry["pending_approval_amount"] = round(
                    float(entry["pending_approval_amount"]) + bill.net_payable, 2
                )
            elif bill.status in {
                ContractorBillStatus.APPROVED.value,
                ContractorBillStatus.PARTIALLY_PAID.value,
            }:
                entry["net_balance_payable"] = round(
                    float(entry["net_balance_payable"])
                    + max(0.0, bill.net_payable - bill_paid),
                    2,
                )

        vendor_ledger = [
            VendorLedgerSummaryResponse(**row) for row in ledger_map.values()
        ]

        return ProjectContractorBoardResponse(
            project_id=project.id,
            project_name=project.name,
            project_code=project.code,
            active_work_orders_count=sum(
                1 for wo in work_orders if wo.status == WorkOrderStatus.ACTIVE.value
            ),
            total_paid_amount=round(sum(p.amount_paid for p in payments), 2),
            total_retention_held=round(
                sum(max(0.0, row.retention_held_balance) for row in vendor_ledger), 2
            ),
            total_net_payable=round(
                sum(row.net_balance_payable for row in vendor_ledger), 2
            ),
            pending_bills_count=sum(
                1
                for b in bills
                if b.status == ContractorBillStatus.PENDING_APPROVAL.value
            ),
            vendor_ledger=vendor_ledger,
            work_orders=[to_work_order_response(wo) for wo in work_orders],
            bills=[to_bill_response(b) for b in bills],
            payments=[to_payment_response(p) for p in payments],
        )
