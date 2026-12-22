from datetime import date
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.db.models.contractor_bill import ContractorBillStatus, ContractorBillType
from app.db.models.goods_receipt_note import GRNVerificationStatus
from app.db.models.user import User, UserRole
from app.db.models.vendor_bill import VendorBillStatus, VendorBillType
from app.db.repositories.contractor_bill_repository import ContractorBillRepository
from app.db.repositories.vendor_bill_repository import VendorBillRepository
from app.models.approval import (
    ApprovalBillItemResponse,
    ApprovalProjectSummary,
    ApprovalQueueResponse,
    BatchApproveBlockedItem,
    BatchApproveRequest,
    BatchApproveResponse,
    BatchPayRequest,
    BatchPayResponse,
)
from app.models.contractor import ContractorPaymentCreateRequest
from app.models.vendor import VendorPaymentCreateRequest
from app.services.contractor_service import (
    ContractorService,
    _milestone_gate_passed,
    to_bill_response,
)
from app.services.project_service import ProjectService
from app.services.rbac_service import RBACService
from app.services.vendor_service import VendorService, to_vendor_bill_response


class ApprovalService:
    """Unified multi-project Contractor & Supplier payment approval and consolidated payout hub."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.contractor_bills = ContractorBillRepository(db)
        self.vendor_bills = VendorBillRepository(db)

    @staticmethod
    def _require_approval_access(user: User) -> None:
        RBACService.require_roles(user, (UserRole.OWNER, UserRole.PROJECT_OWNER))

    def list_queue(
        self,
        user: User,
        project_ids: list[int] | None = None,
    ) -> ApprovalQueueResponse:
        self._require_approval_access(user)
        accessible = ProjectService(self.db).list_projects(user)
        project_summaries = [
            ApprovalProjectSummary(id=p.id, code=p.code, name=p.name)
            for p in accessible
        ]
        project_by_id = {p.id: p for p in accessible}

        if project_ids:
            selected_ids = list(dict.fromkeys(project_ids))
            for pid in selected_ids:
                ProjectService._ensure_project_access(user, pid)
                if pid not in project_by_id:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail=f"Project #{pid} not found.",
                    )
        else:
            selected_ids = [p.id for p in accessible]

        today = date.today()
        items: list[ApprovalBillItemResponse] = []

        for pid in selected_ids:
            proj = project_by_id[pid]
            for cb in self.contractor_bills.list_for_project(pid):
                dto = to_bill_response(cb)
                gate_summary: str | None = None
                if dto.milestone_label:
                    ver = "Verified" if dto.milestone_is_verified else "Unverified"
                    gate_summary = f"{dto.milestone_label} ({dto.milestone_completion_percentage or 0}% · {ver})"
                elif dto.bill_type == ContractorBillType.ADVANCE:
                    gate_summary = "Mobilization Advance (No stage lock)"
                items.append(
                    ApprovalBillItemResponse(
                        key=f"contractor:{dto.id}",
                        bill_kind="contractor",
                        bill_id=dto.id,
                        bill_number=dto.bill_number,
                        project_id=proj.id,
                        project_code=proj.code,
                        project_name=proj.name,
                        vendor_id=dto.vendor_id,
                        vendor_name=dto.vendor_name,
                        reference_label=dto.work_order_number,
                        bill_type=dto.bill_type.value,
                        bill_date=dto.bill_date,
                        due_date=None,
                        gross_amount=dto.gross_amount,
                        deductions_amount=round(
                            dto.retention_held + dto.advance_adjusted, 2
                        ),
                        net_payable=dto.net_payable,
                        amount_paid=dto.amount_paid,
                        balance_remaining=dto.balance_remaining,
                        status=dto.status.value,
                        is_overdue=False,
                        gate_passed=dto.milestone_gate_passed,
                        gate_summary=gate_summary,
                        notes=dto.notes,
                    )
                )

            for vb in self.vendor_bills.list_for_project(pid):
                vdto = to_vendor_bill_response(vb, today)
                if vdto.bill_type == VendorBillType.ADVANCE:
                    gate_passed = True
                    v_gate_summary = "PO Advance (No GRN lock)"
                elif not vdto.grn_links:
                    gate_passed = False
                    v_gate_summary = "No linked GRN slips"
                else:
                    unverified = [
                        g.grn_number
                        for g in vdto.grn_links
                        if g.verification_status != GRNVerificationStatus.VERIFIED
                    ]
                    gate_passed = len(unverified) == 0
                    if gate_passed:
                        v_gate_summary = (
                            f"3-Way Verified ({len(vdto.grn_links)} GRN"
                            f"{'s' if len(vdto.grn_links) > 1 else ''})"
                        )
                    else:
                        v_gate_summary = f"Blocked: {', '.join(unverified)} not verified"

                items.append(
                    ApprovalBillItemResponse(
                        key=f"vendor:{vdto.id}",
                        bill_kind="vendor",
                        bill_id=vdto.id,
                        bill_number=vdto.bill_number,
                        project_id=proj.id,
                        project_code=proj.code,
                        project_name=proj.name,
                        vendor_id=vdto.vendor_id,
                        vendor_name=vdto.vendor_name,
                        reference_label=f"{vdto.po_number} · Inv {vdto.vendor_invoice_number}",
                        bill_type=vdto.bill_type.value,
                        bill_date=vdto.bill_date,
                        due_date=vdto.due_date,
                        gross_amount=round(vdto.base_amount + vdto.gst_amount, 2),
                        deductions_amount=round(
                            vdto.tds_deducted
                            + vdto.debit_note_amount
                            + vdto.advance_adjusted,
                            2,
                        ),
                        net_payable=vdto.net_payable,
                        amount_paid=vdto.amount_paid,
                        balance_remaining=vdto.balance_remaining,
                        status=vdto.status.value,
                        is_overdue=vdto.is_overdue,
                        gate_passed=gate_passed,
                        gate_summary=v_gate_summary,
                        notes=vdto.notes,
                    )
                )

        items.sort(key=lambda row: (row.bill_date, row.bill_id), reverse=True)

        pending = [i for i in items if i.status == "pending_approval"]
        ready = [
            i
            for i in items
            if i.status in {"approved", "partially_paid"} and i.balance_remaining > 0
        ]
        overdue = [i for i in ready if i.is_overdue]

        return ApprovalQueueResponse(
            accessible_projects=project_summaries,
            selected_project_ids=selected_ids,
            pending_count=len(pending),
            pending_amount=round(sum(i.net_payable for i in pending), 2),
            pending_contractor_count=sum(
                1 for i in pending if i.bill_kind == "contractor"
            ),
            pending_vendor_count=sum(1 for i in pending if i.bill_kind == "vendor"),
            ready_to_pay_count=len(ready),
            ready_to_pay_amount=round(sum(i.balance_remaining for i in ready), 2),
            overdue_count=len(overdue),
            overdue_amount=round(sum(i.balance_remaining for i in overdue), 2),
            items=items,
        )

    def batch_approve(
        self, payload: BatchApproveRequest, user: User
    ) -> BatchApproveResponse:
        self._require_approval_access(user)
        contractor_svc = ContractorService(self.db)
        vendor_svc = VendorService(self.db)

        seen: set[tuple[str, int]] = set()
        approved_keys: list[str] = []
        blocked: list[BatchApproveBlockedItem] = []

        for ref in payload.items:
            pair = (ref.bill_kind, ref.bill_id)
            if pair in seen:
                continue
            seen.add(pair)

            if ref.bill_kind == "contractor":
                bill_obj = self.contractor_bills.get(ref.bill_id)
                bill_num = bill_obj.bill_number if bill_obj else f"BILL #{ref.bill_id}"
                try:
                    contractor_svc.approve_bill(ref.bill_id, user)
                    approved_keys.append(f"contractor:{ref.bill_id}")
                except HTTPException as exc:
                    blocked.append(
                        BatchApproveBlockedItem(
                            bill_kind="contractor",
                            bill_id=ref.bill_id,
                            bill_number=bill_num,
                            detail=str(exc.detail),
                        )
                    )
            else:
                vbill_obj = self.vendor_bills.get(ref.bill_id)
                vbill_num = (
                    vbill_obj.bill_number if vbill_obj else f"VBILL #{ref.bill_id}"
                )
                try:
                    vendor_svc.approve_bill(ref.bill_id, user)
                    approved_keys.append(f"vendor:{ref.bill_id}")
                except HTTPException as exc:
                    blocked.append(
                        BatchApproveBlockedItem(
                            bill_kind="vendor",
                            bill_id=ref.bill_id,
                            bill_number=vbill_num,
                            detail=str(exc.detail),
                        )
                    )

        return BatchApproveResponse(
            approved_count=len(approved_keys),
            approved_keys=approved_keys,
            blocked=blocked,
        )

    def batch_pay(self, payload: BatchPayRequest, user: User) -> BatchPayResponse:
        """Pay multiple approved bills for the SAME vendor/contractor with one shared Cheque/UTR."""
        self._require_approval_access(user)
        contractor_svc = ContractorService(self.db)
        vendor_svc = VendorService(self.db)

        bill_rows: list[tuple[int, int, str, float]] = []
        vendor_name = ""

        if payload.bill_kind == "contractor":
            for bid in payload.bill_ids:
                bill = self.contractor_bills.get_with_relations(bid)
                if not bill:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail=f"Contractor bill #{bid} not found.",
                    )
                ProjectService._ensure_project_access(user, bill.project_id)
                if bill.vendor_id != payload.vendor_id:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Bill '{bill.bill_number}' belongs to a different contractor. Select bills of a single contractor for a consolidated payment.",
                    )
                if bill.status not in {
                    ContractorBillStatus.APPROVED.value,
                    ContractorBillStatus.PARTIALLY_PAID.value,
                }:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Bill '{bill.bill_number}' must be approved before recording payment.",
                    )
                if (
                    bill.bill_type == ContractorBillType.MILESTONE_TRANCHE.value
                    and bill.linked_milestone_id is not None
                    and not _milestone_gate_passed(bill.linked_milestone)
                ):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Bill '{bill.bill_number}': linked milestone is not 100% verified.",
                    )
                paid = round(sum(p.amount_paid for p in bill.payments), 2)
                remaining = round(bill.net_payable - paid, 2)
                if remaining <= 0:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Bill '{bill.bill_number}' has no remaining payable balance.",
                    )
                vendor_name = bill.vendor.name if bill.vendor else vendor_name
                bill_rows.append((bill.id, bill.project_id, bill.bill_number, remaining))
        else:
            for bid in payload.bill_ids:
                vbill = self.vendor_bills.get_with_relations(bid)
                if not vbill:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail=f"Supplier bill #{bid} not found.",
                    )
                ProjectService._ensure_project_access(user, vbill.project_id)
                if vbill.vendor_id != payload.vendor_id:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Bill '{vbill.bill_number}' belongs to a different supplier. Select bills of a single supplier for a consolidated payment.",
                    )
                if vbill.status not in {
                    VendorBillStatus.APPROVED.value,
                    VendorBillStatus.PARTIALLY_PAID.value,
                }:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Supplier bill '{vbill.bill_number}' must be approved before recording payment.",
                    )
                paid = round(sum(p.amount_paid for p in vbill.payments), 2)
                remaining = round(vbill.net_payable - paid, 2)
                if remaining <= 0:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Supplier bill '{vbill.bill_number}' has no remaining payable balance.",
                    )
                vendor_name = vbill.vendor.name if vbill.vendor else vendor_name
                bill_rows.append((vbill.id, vbill.project_id, vbill.bill_number, remaining))

        total_remaining = round(sum(r[3] for r in bill_rows), 2)
        target_total = (
            round(payload.total_amount, 2)
            if payload.total_amount is not None
            else total_remaining
        )
        if target_total > total_remaining:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Consolidated payment ₹{target_total:,.2f} exceeds combined balance ₹{total_remaining:,.2f}.",
            )

        left_to_allocate = target_total
        payment_numbers: list[str] = []
        total_paid_now = 0.0
        clean_ref = payload.reference_number.strip() if payload.reference_number else None
        note_prefix = f"Consolidated payout ({len(bill_rows)} bills)"
        combined_notes = (
            f"{note_prefix}: {payload.notes.strip()}"
            if payload.notes and payload.notes.strip()
            else note_prefix
        )

        for bill_id, project_id, _bill_num, bill_rem in bill_rows:
            if left_to_allocate <= 0:
                break
            alloc = round(min(left_to_allocate, bill_rem), 2)
            if alloc <= 0:
                continue
            if payload.bill_kind == "contractor":
                created_c = contractor_svc.record_payment(
                    project_id,
                    ContractorPaymentCreateRequest(
                        bill_id=bill_id,
                        payment_date=payload.payment_date,
                        amount_paid=alloc,
                        payment_mode=payload.payment_mode,
                        reference_number=clean_ref,
                        notes=combined_notes,
                    ),
                    user,
                )
                payment_numbers.append(created_c.payment_number)
            else:
                created_v = vendor_svc.record_payment(
                    project_id,
                    VendorPaymentCreateRequest(
                        bill_id=bill_id,
                        payment_date=payload.payment_date,
                        amount_paid=alloc,
                        payment_mode=payload.payment_mode,
                        reference_number=clean_ref,
                        notes=combined_notes,
                    ),
                    user,
                )
                payment_numbers.append(created_v.payment_number)

            total_paid_now = round(total_paid_now + alloc, 2)
            left_to_allocate = round(left_to_allocate - alloc, 2)

        return BatchPayResponse(
            bill_kind=payload.bill_kind,
            vendor_id=payload.vendor_id,
            vendor_name=vendor_name or "Vendor",
            payment_mode=payload.payment_mode,
            reference_number=clean_ref,
            total_paid=total_paid_now,
            bills_paid_count=len(payment_numbers),
            payment_numbers=payment_numbers,
        )
