from datetime import date, datetime, timedelta, timezone
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.db.models.contractor_payment import ContractorPaymentMode
from app.db.models.goods_receipt_note import GoodsReceiptNote, GRNVerificationStatus
from app.db.models.master_option import MasterCategory
from app.db.models.purchase_order import POStatus
from app.db.models.user import User, UserRole
from app.db.models.vendor_bill import VendorBill, VendorBillStatus, VendorBillType
from app.db.models.vendor_bill_grn import VendorBillGrn
from app.db.models.vendor_contractor import VendorContractor, VendorType
from app.db.models.vendor_payment import VendorPayment
from app.db.repositories.goods_receipt_note_repository import GoodsReceiptNoteRepository
from app.db.repositories.project_repository import ProjectRepository
from app.db.repositories.purchase_order_repository import PurchaseOrderRepository
from app.db.repositories.vendor_bill_repository import VendorBillRepository
from app.db.repositories.vendor_contractor_repository import VendorContractorRepository
from app.db.repositories.vendor_payment_repository import VendorPaymentRepository
from app.models.vendor import (
    EligibleGrnForBillingResponse,
    ProjectVendorBoardResponse,
    SupplierCreateRequest,
    SupplierUpdateRequest,
    VendorBillCreateRequest,
    VendorBillGrnAllocationResponse,
    VendorBillResponse,
    VendorPayableLedgerRowResponse,
    VendorPaymentCreateRequest,
    VendorPaymentResponse,
)
from app.services.contractor_service import (
    ContractorService,
    apply_directory_updates,
    build_directory_party,
)
from app.services.master_service import MasterService
from app.services.inventory_service import (
    _po_effective_items,
    _po_material_rate,
    to_po_response,
)
from app.services.project_service import ProjectService
from app.services.rbac_service import RBACService


def _is_vendor_bill_overdue(bill: VendorBill, today: date) -> bool:
    return (
        bill.status
        in {
            VendorBillStatus.PENDING_APPROVAL.value,
            VendorBillStatus.APPROVED.value,
            VendorBillStatus.PARTIALLY_PAID.value,
        }
        and bill.due_date < today
    )


def to_vendor_bill_response(bill: VendorBill, today: date | None = None) -> VendorBillResponse:
    ref_day = today or date.today()
    paid = round(sum(p.amount_paid for p in (bill.payments or [])), 2)
    balance = round(max(0.0, bill.net_payable - paid), 2)
    po = bill.purchase_order
    linked_mats = list(
        dict.fromkeys(
            (link.grn.material.name, link.grn.material.unit)
            for link in (bill.grn_links or [])
            if link.grn and link.grn.material
        )
    )
    if linked_mats:
        material_name = ", ".join(name for name, _ in linked_mats)
        material_unit = linked_mats[0][1] if len(linked_mats) == 1 else ""
    elif po and po.items:
        po_mats = [item.material for item in po.items if item.material]
        material_name = ", ".join(m.name for m in po_mats) if po_mats else ""
        material_unit = po_mats[0].unit if len(po_mats) == 1 else ""
    else:
        mat = po.material if po else None
        material_name = mat.name if mat else ""
        material_unit = mat.unit if mat else ""
    grn_links = [
        VendorBillGrnAllocationResponse(
            grn_id=link.grn_id,
            grn_number=link.grn.grn_number if link.grn else "",
            challan_number=link.grn.challan_number if link.grn else "",
            received_quantity=link.grn.received_quantity if link.grn else 0.0,
            billed_quantity=link.billed_quantity,
            verification_status=GRNVerificationStatus(
                link.grn.verification_status
                if link.grn
                else GRNVerificationStatus.PENDING_VERIFICATION.value
            ),
        )
        for link in (bill.grn_links or [])
    ]
    return VendorBillResponse(
        id=bill.id,
        bill_number=bill.bill_number,
        project_id=bill.project_id,
        vendor_id=bill.vendor_id,
        vendor_name=bill.vendor.name if bill.vendor else "",
        purchase_order_id=bill.purchase_order_id,
        po_number=po.po_number if po else "",
        material_name=material_name,
        material_unit=material_unit,
        bill_type=VendorBillType(bill.bill_type),
        vendor_invoice_number=bill.vendor_invoice_number,
        bill_date=bill.bill_date,
        due_date=bill.due_date,
        is_overdue=_is_vendor_bill_overdue(bill, ref_day),
        invoiced_quantity=bill.invoiced_quantity,
        base_amount=bill.base_amount,
        gst_amount=bill.gst_amount,
        tds_deducted=bill.tds_deducted,
        debit_note_amount=bill.debit_note_amount,
        advance_adjusted=bill.advance_adjusted,
        net_payable=bill.net_payable,
        amount_paid=paid,
        balance_remaining=balance,
        status=VendorBillStatus(bill.status),
        approved_at=bill.approved_at,
        grn_links=grn_links,
        notes=bill.notes,
    )


def to_vendor_payment_response(payment: VendorPayment) -> VendorPaymentResponse:
    return VendorPaymentResponse(
        id=payment.id,
        payment_number=payment.payment_number,
        project_id=payment.project_id,
        vendor_id=payment.vendor_id,
        vendor_name=payment.vendor.name if payment.vendor else "",
        bill_id=payment.bill_id,
        bill_number=payment.bill.bill_number if payment.bill else "",
        vendor_invoice_number=payment.bill.vendor_invoice_number if payment.bill else "",
        payment_date=payment.payment_date,
        amount_paid=payment.amount_paid,
        payment_mode=payment.payment_mode,
        reference_number=payment.reference_number,
        recorded_by_name=payment.recorded_by.full_name if payment.recorded_by else "Staff",
        notes=payment.notes,
    )


class VendorService:
    """Material supplier directory, 3-way matched vendor bills, approvals, and payables ledger."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.projects = ProjectRepository(db)
        self.vendors = VendorContractorRepository(db)
        self.pos = PurchaseOrderRepository(db)
        self.grns = GoodsReceiptNoteRepository(db)
        self.bills = VendorBillRepository(db)
        self.payments = VendorPaymentRepository(db)

    @staticmethod
    def _require_finance_access(user: User) -> None:
        RBACService.require_roles(
            user, (UserRole.OWNER, UserRole.PROJECT_OWNER, UserRole.ACCOUNTS_SALES)
        )

    def list_suppliers(self, user: User) -> list[VendorContractor]:
        self._require_finance_access(user)
        ContractorService(self.db).ensure_default_vendors()
        return self.vendors.list_suppliers()

    def create_supplier(
        self, payload: SupplierCreateRequest, user: User
    ) -> VendorContractor:
        self._require_finance_access(user)
        name = payload.name.strip()
        if self.vendors.get_by_name(name):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Vendor '{name}' already exists.",
            )
        return self.vendors.create(
            build_directory_party(
                name=name,
                vendor_type=VendorType.MATERIAL_SUPPLIER,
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

    def update_supplier(
        self, vendor_id: int, payload: SupplierUpdateRequest, user: User
    ) -> VendorContractor:
        self._require_finance_access(user)
        vendor = self.vendors.get(vendor_id)
        if not vendor or vendor.vendor_type != VendorType.MATERIAL_SUPPLIER.value:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Vendor not found."
            )
        return apply_directory_updates(self.vendors, vendor, payload)

    def create_bill(
        self, project_id: int, payload: VendorBillCreateRequest, user: User
    ) -> VendorBill:
        self._require_finance_access(user)
        ProjectService._ensure_project_access(user, project_id)
        project = self.projects.get(project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Project not found."
            )

        po = self.pos.get_with_relations(payload.purchase_order_id)
        if not po or po.project_id != project_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Purchase Order not found for this project.",
            )
        if po.status == POStatus.CANCELLED.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Purchase Order '{po.po_number}' is cancelled.",
            )
        if po.vendor_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Purchase Order must be linked to a registered Vendor before billing.",
            )
        vendor = po.vendor or self.vendors.get(po.vendor_id)
        if not vendor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Linked vendor not found."
            )

        net_payable = round(
            payload.base_amount
            + payload.gst_amount
            - payload.tds_deducted
            - payload.debit_note_amount
            - payload.advance_adjusted,
            2,
        )
        if net_payable <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Net payable must be greater than zero after TDS, debit note, and advance adjustments.",
            )

        invoiced_qty = 0.0
        validated_allocations: list[tuple[GoodsReceiptNote, float]] = []

        if payload.bill_type == VendorBillType.INVOICE:
            if not payload.grn_allocations:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="3-way match requires at least one verified GRN linked to this Purchase Order.",
                )
            seen_grn_ids: set[int] = set()
            for alloc in payload.grn_allocations:
                if alloc.grn_id in seen_grn_ids:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Duplicate GRN #{alloc.grn_id} in invoice allocations.",
                    )
                seen_grn_ids.add(alloc.grn_id)

                grn = self.grns.get(alloc.grn_id)
                if (
                    not grn
                    or grn.project_id != project_id
                    or grn.purchase_order_id != po.id
                ):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"GRN #{alloc.grn_id} does not belong to Purchase Order '{po.po_number}'.",
                    )
                if grn.verification_status != GRNVerificationStatus.VERIFIED.value:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=(
                            f"3-way match blocked: GRN '{grn.grn_number}' has status "
                            f"'{grn.verification_status}'. Only verified GRNs can be invoiced."
                        ),
                    )
                already_billed = self.bills.sum_billed_qty_for_grn(grn.id)
                remaining_qty = round(grn.received_quantity - already_billed, 4)
                if alloc.billed_quantity > remaining_qty:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=(
                            f"3-way match blocked: invoiced qty {alloc.billed_quantity:g} exceeds "
                            f"verified GRN '{grn.grn_number}' unbilled balance ({remaining_qty:g})."
                        ),
                    )
                validated_allocations.append((grn, alloc.billed_quantity))
                invoiced_qty = round(invoiced_qty + alloc.billed_quantity, 4)
        elif payload.grn_allocations:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="PO advance requests cannot link GRN deliveries.",
            )

        due_date = payload.due_date or (
            payload.bill_date + timedelta(days=vendor.credit_terms_days)
        )
        seq = self.bills.count_for_project(project_id) + 1
        bill_number = f"VBILL-{project.code}-{seq:04d}"

        created = self.bills.create(
            VendorBill(
                bill_number=bill_number,
                project_id=project_id,
                vendor_id=vendor.id,
                purchase_order_id=po.id,
                bill_type=payload.bill_type.value,
                vendor_invoice_number=payload.vendor_invoice_number.strip(),
                bill_date=payload.bill_date,
                due_date=due_date,
                invoiced_quantity=invoiced_qty,
                base_amount=payload.base_amount,
                gst_amount=payload.gst_amount,
                tds_deducted=payload.tds_deducted,
                debit_note_amount=payload.debit_note_amount,
                advance_adjusted=payload.advance_adjusted,
                net_payable=net_payable,
                status=VendorBillStatus.PENDING_APPROVAL.value,
                created_by_user_id=user.id,
                notes=payload.notes.strip() if payload.notes else None,
            )
        )

        if validated_allocations:
            self.bills.create_grn_links(
                [
                    VendorBillGrn(
                        vendor_bill_id=created.id,
                        grn_id=grn.id,
                        billed_quantity=billed_qty,
                    )
                    for grn, billed_qty in validated_allocations
                ]
            )

        return self.bills.get_with_relations(created.id) or created

    def approve_bill(self, bill_id: int, user: User) -> VendorBill:
        RBACService.require_roles(user, (UserRole.OWNER, UserRole.PROJECT_OWNER))
        bill = self.bills.get_with_relations(bill_id)
        if not bill:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Vendor bill not found."
            )
        ProjectService._ensure_project_access(user, bill.project_id)
        if bill.status != VendorBillStatus.PENDING_APPROVAL.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Vendor bill '{bill.bill_number}' is already '{bill.status}'.",
            )

        if bill.bill_type == VendorBillType.INVOICE.value:
            if not bill.grn_links:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invoice has no linked verified GRNs and cannot be approved.",
                )
            for link in bill.grn_links:
                grn = link.grn
                if not grn or grn.verification_status != GRNVerificationStatus.VERIFIED.value:
                    grn_label = grn.grn_number if grn else f"GRN #{link.grn_id}"
                    grn_status = grn.verification_status if grn else "missing"
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Approval blocked: '{grn_label}' status is '{grn_status}', not verified.",
                    )

        self.bills.update(
            bill,
            {
                "status": VendorBillStatus.APPROVED.value,
                "approved_by_user_id": user.id,
                "approved_at": datetime.now(timezone.utc),
            },
        )
        return self.bills.get_with_relations(bill.id) or bill

    def reject_bill(self, bill_id: int, user: User) -> VendorBill:
        RBACService.require_roles(user, (UserRole.OWNER, UserRole.PROJECT_OWNER))
        bill = self.bills.get_with_relations(bill_id)
        if not bill:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Vendor bill not found."
            )
        ProjectService._ensure_project_access(user, bill.project_id)
        if bill.status != VendorBillStatus.PENDING_APPROVAL.value:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only pending vendor bills can be rejected.",
            )
        self.bills.update(bill, {"status": VendorBillStatus.REJECTED.value})
        return self.bills.get_with_relations(bill.id) or bill

    def record_payment(
        self, project_id: int, payload: VendorPaymentCreateRequest, user: User
    ) -> VendorPayment:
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
                detail="Vendor bill not found for this project.",
            )
        if bill.status not in {
            VendorBillStatus.APPROVED.value,
            VendorBillStatus.PARTIALLY_PAID.value,
        }:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Vendor bill must be approved before recording payment.",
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
        payment_number = f"VPAY-{project.code}-{seq:04d}"
        created = self.payments.create(
            VendorPayment(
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
            VendorBillStatus.PAID
            if round(already_paid + payload.amount_paid, 2) >= bill.net_payable
            else VendorBillStatus.PARTIALLY_PAID
        )
        self.bills.update(bill, {"status": new_status.value})
        return created

    def get_project_vendor_board(
        self, project_id: int, user: User
    ) -> ProjectVendorBoardResponse:
        self._require_finance_access(user)
        ProjectService._ensure_project_access(user, project_id)
        project = self.projects.get(project_id)
        if not project:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Project not found."
            )

        ContractorService(self.db).ensure_default_vendors()
        pos = self.pos.list_for_project(project_id)
        grns = self.grns.list_for_project(project_id)
        bills = self.bills.list_for_project(project_id)
        payments = self.payments.list_for_project(project_id)
        billed_by_grn = self.bills.sum_billed_qty_by_grn(project_id)
        po_by_id = {po.id: po for po in pos}

        today = date.today()
        ledger_map: dict[int, dict[str, object]] = {}

        def ensure_supplier_row(vendor: VendorContractor) -> dict[str, object]:
            if vendor.id not in ledger_map:
                ob = round(float(vendor.opening_balance or 0.0), 2)
                ledger_map[vendor.id] = {
                    "vendor_id": vendor.id,
                    "vendor_name": vendor.name,
                    "credit_terms_days": vendor.credit_terms_days,
                    "supplied_categories": vendor.supplied_categories,
                    "opening_balance": ob,
                    "opening_balance_date": vendor.opening_balance_date,
                    "total_po_value": 0.0,
                    "verified_grn_value": 0.0,
                    "total_invoiced": 0.0,
                    "advances_paid": 0.0,
                    "total_paid": 0.0,
                    "outstanding_payable": ob,
                    "pending_approval_amount": 0.0,
                    "overdue_amount": 0.0,
                    "overdue_bills_count": 0,
                }
            return ledger_map[vendor.id]

        total_po_value = 0.0
        active_pos_count = 0
        for po in pos:
            if po.status == POStatus.CANCELLED.value:
                continue
            if not (po.vendor and po.vendor.vendor_type == VendorType.MATERIAL_SUPPLIER.value):
                continue
            po_val = round(
                sum(qty * rate for _, _, qty, rate, _ in _po_effective_items(po)), 2
            )
            total_po_value = round(total_po_value + po_val, 2)
            active_pos_count += 1
            row = ensure_supplier_row(po.vendor)
            row["total_po_value"] = round(float(row["total_po_value"]) + po_val, 2)

        eligible_grns: list[EligibleGrnForBillingResponse] = []
        total_verified_grn_value = 0.0
        raw_po_rec = self.grns.sum_by_po_and_material(project_id)
        received_by_po_mat = raw_po_rec if isinstance(raw_po_rec, dict) else {}

        for grn in grns:
            if grn.purchase_order_id is None:
                continue
            linked_po = po_by_id.get(grn.purchase_order_id) or grn.purchase_order
            if not linked_po:
                continue
            already_billed = billed_by_grn.get(grn.id, 0.0)
            remaining_qty = round(max(0.0, grn.received_quantity - already_billed), 3)
            po_rate = _po_material_rate(linked_po, grn.material_id)

            if (
                grn.verification_status == GRNVerificationStatus.VERIFIED.value
                and linked_po.vendor
                and linked_po.vendor.vendor_type == VendorType.MATERIAL_SUPPLIER.value
            ):
                grn_val = round(grn.received_quantity * po_rate, 2)
                total_verified_grn_value = round(total_verified_grn_value + grn_val, 2)
                row = ensure_supplier_row(linked_po.vendor)
                row["verified_grn_value"] = round(
                    float(row["verified_grn_value"]) + grn_val, 2
                )

            eligible_grns.append(
                EligibleGrnForBillingResponse(
                    grn_id=grn.id,
                    grn_number=grn.grn_number,
                    purchase_order_id=linked_po.id,
                    po_number=linked_po.po_number,
                    vendor_id=linked_po.vendor_id,
                    vendor_name=linked_po.vendor.name
                    if linked_po.vendor
                    else linked_po.vendor_name,
                    material_name=grn.material.name if grn.material else "",
                    material_unit=grn.material.unit if grn.material else "",
                    challan_number=grn.challan_number,
                    received_at=grn.received_at,
                    verification_status=GRNVerificationStatus(grn.verification_status),
                    received_quantity=grn.received_quantity,
                    already_billed_quantity=already_billed,
                    remaining_billable_quantity=remaining_qty,
                    po_unit_rate=po_rate,
                )
            )

        bill_responses = [to_vendor_bill_response(b, today) for b in bills]
        for bill, bill_resp in zip(bills, bill_responses):
            if bill.status == VendorBillStatus.REJECTED.value:
                continue
            if bill.vendor:
                row = ensure_supplier_row(bill.vendor)
                if bill.bill_type == VendorBillType.INVOICE.value:
                    row["total_invoiced"] = round(
                        float(row["total_invoiced"]) + bill.net_payable, 2
                    )
                row["total_paid"] = round(
                    float(row["total_paid"]) + bill_resp.amount_paid, 2
                )
                if bill.bill_type == VendorBillType.ADVANCE.value:
                    row["advances_paid"] = round(
                        float(row["advances_paid"]) + bill_resp.amount_paid, 2
                    )
                if bill.status == VendorBillStatus.PENDING_APPROVAL.value:
                    row["pending_approval_amount"] = round(
                        float(row["pending_approval_amount"]) + bill.net_payable, 2
                    )
                elif bill.status in {
                    VendorBillStatus.APPROVED.value,
                    VendorBillStatus.PARTIALLY_PAID.value,
                }:
                    row["outstanding_payable"] = round(
                        float(row["outstanding_payable"]) + bill_resp.balance_remaining,
                        2,
                    )
                if bill_resp.is_overdue:
                    row["overdue_amount"] = round(
                        float(row["overdue_amount"]) + bill_resp.balance_remaining, 2
                    )
                    row["overdue_bills_count"] = int(row["overdue_bills_count"]) + 1

        vendor_ledger = [
            VendorPayableLedgerRowResponse(**row) for row in ledger_map.values()
        ]

        return ProjectVendorBoardResponse(
            project_id=project.id,
            project_name=project.name,
            project_code=project.code,
            active_pos_count=active_pos_count,
            total_po_value=total_po_value,
            total_verified_grn_value=total_verified_grn_value,
            total_invoiced_amount=round(
                sum(
                    b.net_payable
                    for b in bill_responses
                    if b.status != VendorBillStatus.REJECTED
                    and b.bill_type == VendorBillType.INVOICE
                ),
                2,
            ),
            total_paid_amount=round(sum(p.amount_paid for p in payments), 2),
            total_outstanding_payable=round(
                sum(row.outstanding_payable for row in vendor_ledger), 2
            ),
            pending_bills_count=sum(
                1
                for b in bill_responses
                if b.status == VendorBillStatus.PENDING_APPROVAL
            ),
            overdue_bills_count=sum(1 for b in bill_responses if b.is_overdue),
            vendor_ledger=vendor_ledger,
            purchase_orders=[
                to_po_response(
                    po, include_rates=True, received_by_material=received_by_po_mat.get(po.id)
                )
                for po in pos
            ],
            eligible_grns=eligible_grns,
            bills=bill_responses,
            payments=[to_vendor_payment_response(p) for p in payments],
        )
