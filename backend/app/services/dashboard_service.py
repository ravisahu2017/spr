from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models.contractor_bill import ContractorBillStatus
from app.db.models.contractor_work_order import WorkOrderStatus
from app.db.models.goods_receipt_note import GRNVerificationStatus
from app.db.models.project import ProjectStatus
from app.db.models.user import User, UserRole
from app.db.models.vendor_bill import VendorBillStatus, VendorBillType
from app.db.repositories.project_milestone_repository import ProjectMilestoneRepository
from app.db.repositories.project_repository import ProjectRepository
from app.db.repositories.site_photo_repository import SitePhotoRepository
from app.models.dashboard import (
    DashboardSitePhotoItem,
    KeyStockAlertSummary,
    OwnerDashboardResponse,
    PendingBillSummary,
    ProjectProgressSummary,
)
from app.services.contractor_service import ContractorService
from app.services.inventory_service import InventoryService, _po_effective_items
from app.services.rbac_service import RBACService
from app.services.vendor_service import VendorService

KEY_STOCK_CATEGORIES = {"Cement", "Steel", "Masonry"}


class DashboardService:
    """Executive Owner Dashboard aggregation across all Ghaziabad projects."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.projects = ProjectRepository(db)
        self.milestones = ProjectMilestoneRepository(db)
        self.photos = SitePhotoRepository(db)
        self.inventory = InventoryService(db)
        self.contractors = ContractorService(db)
        self.vendors = VendorService(db)

    def get_owner_dashboard(self, user: User) -> OwnerDashboardResponse:
        RBACService.require_roles(user, (UserRole.OWNER,))

        all_projects = self.projects.list_projects(limit=200)
        project_by_id = {p.id: p for p in all_projects}

        project_summaries: list[ProjectProgressSummary] = []
        key_stock_items: list[KeyStockAlertSummary] = []
        pending_bills: list[PendingBillSummary] = []

        total_boq_and_wo_budget = 0.0
        total_material_spend = 0.0
        total_contractor_paid = 0.0
        total_vendor_paid = 0.0
        total_low_stock = 0
        total_overruns = 0
        total_pending_grns = 0

        for project in all_projects:
            milestones = self.milestones.list_for_project(project.id)
            total_m = len(milestones)
            completed_m = sum(1 for m in milestones if m.completion_percentage >= 100)
            in_progress_m = sum(
                1 for m in milestones if 0 < m.completion_percentage < 100
            )
            overall_pct = (
                round(sum(m.completion_percentage for m in milestones) / total_m)
                if total_m > 0
                else 0
            )

            inv_board = self.inventory.get_project_inventory_board(project.id, user)
            boqs = self.inventory.boqs.list_for_project(project.id)
            pos = self.inventory.pos.list_for_project(project.id)
            grns = self.inventory.grns.list_for_project(project.id)

            boq_budget = round(
                sum(b.estimated_quantity * b.estimated_unit_rate for b in boqs), 2
            )
            po_rate_by_item = {
                (po.id, mat_id): rate
                for po in pos
                for _, mat_id, _, rate, _ in _po_effective_items(po)
            }
            boq_rate_by_mat = {b.material_id: b.estimated_unit_rate for b in boqs}
            grn_spend = round(
                sum(
                    g.received_quantity
                    * (
                        po_rate_by_item.get((g.purchase_order_id, g.material_id))
                        if g.purchase_order_id
                        and po_rate_by_item.get((g.purchase_order_id, g.material_id))
                        else boq_rate_by_mat.get(g.material_id, 0.0)
                    )
                    for g in grns
                    if g.verification_status != GRNVerificationStatus.FLAGGED.value
                ),
                2,
            )

            cont_board = self.contractors.get_project_contractor_board(project.id, user)
            vendor_board = self.vendors.get_project_vendor_board(project.id, user)

            vendor_invoice_paid = sum(
                b.amount_paid
                for b in vendor_board.bills
                if b.bill_type == VendorBillType.INVOICE
                and b.status != VendorBillStatus.REJECTED
            )
            vendor_advance_paid = sum(
                b.amount_paid
                for b in vendor_board.bills
                if b.bill_type == VendorBillType.ADVANCE
                and b.status != VendorBillStatus.REJECTED
            )
            vendor_advance_adjusted = sum(
                b.advance_adjusted
                for b in vendor_board.bills
                if b.bill_type == VendorBillType.INVOICE
                and b.status != VendorBillStatus.REJECTED
            )
            unadjusted_vendor_advances = max(
                0.0, vendor_advance_paid - vendor_advance_adjusted
            )
            mat_spend = round(
                max(grn_spend, vendor_invoice_paid) + unadjusted_vendor_advances, 2
            )

            wo_value = round(
                sum(
                    wo.contract_amount
                    for wo in cont_board.work_orders
                    if wo.status != WorkOrderStatus.CANCELLED
                ),
                2,
            )
            proj_est_budget = round(boq_budget + wo_value, 2)
            proj_spend = round(mat_spend + cont_board.total_paid_amount, 2)

            actionable_contractor_bills = [
                b
                for b in cont_board.bills
                if b.status
                in {
                    ContractorBillStatus.PENDING_APPROVAL,
                    ContractorBillStatus.APPROVED,
                    ContractorBillStatus.PARTIALLY_PAID,
                }
                and b.balance_remaining > 0
            ]
            actionable_vendor_bills = [
                b
                for b in vendor_board.bills
                if b.status
                in {
                    VendorBillStatus.PENDING_APPROVAL,
                    VendorBillStatus.APPROVED,
                    VendorBillStatus.PARTIALLY_PAID,
                }
                and b.balance_remaining > 0
            ]
            proj_pending_bills_count = len(actionable_contractor_bills) + len(
                actionable_vendor_bills
            )
            proj_pending_bills_amt = round(
                sum(b.balance_remaining for b in actionable_contractor_bills)
                + sum(b.balance_remaining for b in actionable_vendor_bills),
                2,
            )

            total_boq_and_wo_budget += proj_est_budget
            total_material_spend += mat_spend
            total_contractor_paid += cont_board.total_paid_amount
            total_vendor_paid += vendor_board.total_paid_amount
            total_low_stock += inv_board.low_stock_alerts_count
            total_overruns += inv_board.boq_overrun_alerts_count
            total_pending_grns += inv_board.pending_grns_count

            project_summaries.append(
                ProjectProgressSummary(
                    project_id=project.id,
                    project_name=project.name,
                    project_code=project.code,
                    status=ProjectStatus(project.status),
                    plot_address=project.plot_address,
                    floor_count=len(project.floors or []),
                    overall_completion_percentage=overall_pct,
                    completed_milestones=completed_m,
                    in_progress_milestones=in_progress_m,
                    total_milestones=total_m,
                    boq_estimated_budget=boq_budget,
                    contractor_contract_value=wo_value,
                    total_estimated_budget=proj_est_budget,
                    material_procurement_spend=mat_spend,
                    contractor_paid_amount=cont_board.total_paid_amount,
                    vendor_paid_amount=vendor_board.total_paid_amount,
                    total_expenditure_to_date=proj_spend,
                    low_stock_alerts_count=inv_board.low_stock_alerts_count,
                    boq_overrun_alerts_count=inv_board.boq_overrun_alerts_count,
                    pending_bills_count=proj_pending_bills_count,
                    pending_bills_amount=proj_pending_bills_amt,
                )
            )

            for item in inv_board.stock_items:
                if (
                    item.category in KEY_STOCK_CATEGORIES
                    or item.is_low_stock
                    or item.is_boq_overrun
                ):
                    key_stock_items.append(
                        KeyStockAlertSummary(
                            project_id=project.id,
                            project_code=project.code,
                            project_name=project.name,
                            material_id=item.material_id,
                            material_code=item.material_code,
                            material_name=item.material_name,
                            category=item.category,
                            unit=item.unit,
                            live_stock_qty=item.live_stock_qty,
                            low_stock_threshold=item.low_stock_threshold,
                            is_low_stock=item.is_low_stock,
                            is_boq_overrun=item.is_boq_overrun,
                        )
                    )

            for bill in actionable_contractor_bills:
                pending_bills.append(
                    PendingBillSummary(
                        bill_id=bill.id,
                        bill_number=bill.bill_number,
                        bill_category="contractor",
                        project_id=project.id,
                        project_code=project.code,
                        vendor_name=bill.vendor_name,
                        bill_type=bill.bill_type,
                        bill_date=bill.bill_date,
                        net_payable=bill.net_payable,
                        balance_remaining=bill.balance_remaining,
                        status=bill.status,
                        milestone_label=bill.milestone_label,
                        milestone_gate_passed=bill.milestone_gate_passed,
                    )
                )

            for vbill in actionable_vendor_bills:
                pending_bills.append(
                    PendingBillSummary(
                        bill_id=vbill.id,
                        bill_number=vbill.bill_number,
                        bill_category="vendor",
                        project_id=project.id,
                        project_code=project.code,
                        vendor_name=vbill.vendor_name,
                        bill_type=vbill.bill_type,
                        bill_date=vbill.bill_date,
                        net_payable=vbill.net_payable,
                        balance_remaining=vbill.balance_remaining,
                        status=vbill.status,
                        milestone_label=f"PO: {vbill.po_number}"
                        if vbill.po_number
                        else "Supplier Bill",
                        milestone_gate_passed=True,
                    )
                )

        recent_photo_rows = self.photos.list_recent_all(limit=12)
        recent_photos: list[DashboardSitePhotoItem] = []
        for photo in recent_photo_rows:
            proj = project_by_id.get(photo.project_id)
            log = photo.progress_log
            milestone = log.milestone if log else None
            floor = milestone.floor if milestone else None
            recent_photos.append(
                DashboardSitePhotoItem(
                    photo_id=photo.id,
                    project_id=photo.project_id,
                    project_code=proj.code if proj else "",
                    project_name=proj.name if proj else "",
                    stage_name=milestone.stage_name if milestone else "Site Update",
                    floor_name=floor.name if floor else None,
                    caption=photo.caption,
                    captured_at=photo.captured_at,
                    image_url=f"{settings.API_V1_PREFIX}/construction/photos/{photo.id}",
                    uploaded_by_name=log.logged_by.full_name
                    if log and log.logged_by
                    else "Site Engineer",
                )
            )

        active_projects = [
            p
            for p in project_summaries
            if p.status == ProjectStatus.UNDER_CONSTRUCTION
        ]
        avg_completion = (
            round(
                sum(p.overall_completion_percentage for p in active_projects)
                / len(active_projects)
            )
            if active_projects
            else (
                round(
                    sum(p.overall_completion_percentage for p in project_summaries)
                    / len(project_summaries)
                )
                if project_summaries
                else 0
            )
        )

        return OwnerDashboardResponse(
            total_projects=len(project_summaries),
            active_projects_count=len(active_projects),
            average_completion_percentage=avg_completion,
            total_estimated_budget=round(total_boq_and_wo_budget, 2),
            total_expenditure_to_date=round(
                total_material_spend + total_contractor_paid, 2
            ),
            total_material_spend=round(total_material_spend, 2),
            total_contractor_paid=round(total_contractor_paid, 2),
            total_vendor_paid=round(total_vendor_paid, 2),
            total_low_stock_alerts=total_low_stock,
            total_boq_overruns=total_overruns,
            total_pending_bills_count=len(pending_bills),
            total_pending_bills_amount=round(
                sum(b.balance_remaining for b in pending_bills), 2
            ),
            total_pending_grns_count=total_pending_grns,
            projects=project_summaries,
            key_stock_summary=key_stock_items,
            pending_bills=pending_bills,
            recent_photos=recent_photos,
        )
