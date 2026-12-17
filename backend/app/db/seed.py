"""Idempotent master data seeding CLI (`python -m app.db.seed`)."""

import base64
from datetime import date, timedelta
from sqlalchemy.orm import Session

from app.db.models.building_floor import FloorType
from app.db.models.contractor_bill import ContractorBillType
from app.db.models.contractor_payment import ContractorPaymentMode
from app.db.models.goods_receipt_note import GRNVerificationStatus
from app.db.models.project import Project, ProjectStatus
from app.db.models.unit import UnitStatus, UnitType
from app.db.models.vendor_contractor import VendorContractor
from app.db.repositories.building_floor_repository import BuildingFloorRepository
from app.db.repositories.project_repository import ProjectRepository
from app.db.repositories.site_progress_log_repository import SiteProgressLogRepository
from app.db.repositories.user_repository import UserRepository
from app.db.seed_data import (
    SAMPLE_GHAZIABAD_PROJECTS,
    SAMPLE_VENDORS_CONTRACTORS,
    STANDARD_CONSTRUCTION_STAGES,
    STANDARD_MATERIALS_CATALOG,
)
from app.db.session import SessionLocal
from app.models.construction import SiteProgressLogCreateRequest
from app.models.contractor import (
    ContractorBillCreateRequest,
    ContractorPaymentCreateRequest,
    ContractorWorkOrderCreateRequest,
)
from app.models.inventory import (
    BOQBudgetUpsertRequest,
    GRNVerifyRequest,
    MaterialConsumptionCreateRequest,
    PurchaseOrderCreateRequest,
)
from app.models.unit import (
    UnitCreateRequest,
    UnitHoldRequest,
    UnitTransitionRequest,
)
from app.services.auth_service import AuthService
from app.services.construction_service import ConstructionService
from app.services.contractor_service import ContractorService
from app.services.faq_service import FaqService
from app.services.inventory_service import InventoryService
from app.services.master_service import MasterService
from app.services.notification_service import NotificationService
from app.services.project_service import build_standard_floors
from app.services.sales_service import SalesService
from app.services.storage_service import get_storage_service
from app.services.unit_service import UnitService

_SAMPLE_PNG_BYTES = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)


def _seed_sample_construction_progress(
    db: Session,
    construction_service: ConstructionService,
    project: Project,
) -> int:
    """Populate initial realistic milestone progress if a project has no logs yet."""
    log_repo = SiteProgressLogRepository(db)
    if log_repo.list_for_project(project.id, limit=1):
        return 0

    user_repo = UserRepository(db)
    engineer = user_repo.get_by_phone("9999000002")
    owner = user_repo.get_by_phone("9999000001")
    if not engineer or not owner:
        return 0

    milestones = construction_service.initialize_project_milestones(project.id)
    logs_created = 0

    if project.code == "SPR-IH":
        targets = {
            ("Excavation", None): (100, True, "Site cleared & excavation completed"),
            ("Foundation / Footing", None): (100, True, "RCC footing cured"),
            ("Plinth Beam", None): (100, True, "Plinth beam casting verified"),
            ("Column & Beam Casting", 1): (100, True, "1st floor columns shuttering stripped"),
            ("Slab Casting", 1): (100, False, "1st floor slab casting completed"),
            ("Column & Beam Casting", 2): (65, False, "2nd floor column reinforcement underway"),
        }
        for m in milestones:
            floor_num = m.floor.floor_number if m.floor else None
            key = (m.stage_name, floor_num)
            if key in targets:
                pct, verify, note = targets[key]
                construction_service.log_progress(
                    project.id,
                    SiteProgressLogCreateRequest(
                        milestone_id=m.id,
                        log_date=date.today(),
                        completion_percentage=pct,
                        masons_count=12,
                        helpers_count=18,
                        electricians_count=2,
                        plumbers_count=2,
                        notes=note,
                    ),
                    engineer,
                )
                logs_created += 1
                if verify:
                    construction_service.verify_milestone(project.id, m.id, owner)
    elif project.status == ProjectStatus.COMPLETED.value:
        for m in milestones[:4]:
            construction_service.log_progress(
                project.id,
                SiteProgressLogCreateRequest(
                    milestone_id=m.id,
                    log_date=date.today(),
                    completion_percentage=100,
                    masons_count=6,
                    helpers_count=8,
                    notes="Completed prior to project handover",
                ),
                engineer,
            )
            construction_service.verify_milestone(project.id, m.id, owner)
            logs_created += 1

    return logs_created


def _seed_sample_inventory(
    db: Session,
    inventory_service: InventoryService,
    project: Project,
) -> int:
    """Seed BOQ budgets, POs, GRNs, and consumption entries for SPR-IH if empty."""
    if project.code != "SPR-IH" or inventory_service.boqs.list_for_project(project.id):
        return 0

    user_repo = UserRepository(db)
    owner = user_repo.get_by_phone("9999000001")
    engineer = user_repo.get_by_phone("9999000002")
    if not owner or not engineer:
        return 0

    materials = {m.code: m for m in inventory_service.ensure_default_materials()}
    storage = get_storage_service()

    boq_specs = [
        ("MAT-CEM-PPC", 2500.0, 395.0, 150.0, "Estimated bags through superstructure"),
        ("MAT-TMT-12", 18000.0, 64.0, 2500.0, "12mm primary reinforcement steel"),
        ("MAT-BRK-AAC", 22000.0, 58.0, 2000.0, "AAC blocks for floors 1-5"),
        ("MAT-SND-RVR", 6000.0, 62.0, 800.0, "Washed river sand"),
    ]
    for code, est_qty, rate, threshold, note in boq_specs:
        mat = materials.get(code)
        if mat:
            inventory_service.upsert_boq_budget(
                project.id,
                BOQBudgetUpsertRequest(
                    material_id=mat.id,
                    estimated_quantity=est_qty,
                    estimated_unit_rate=rate,
                    low_stock_threshold=threshold,
                    notes=note,
                ),
                owner,
            )

    vendors = {v.name: v for v in inventory_service.vendors.list_suppliers(active_only=True)}
    steel_cement_vendor = vendors.get("Noida-GZB Steel & Cement Traders")
    aac_vendor = vendors.get("Ghaziabad Infra & AAC Block Suppliers") or steel_cement_vendor

    cement = materials.get("MAT-CEM-PPC")
    steel12 = materials.get("MAT-TMT-12")
    aac = materials.get("MAT-BRK-AAC")
    created_records = 0

    if cement and steel_cement_vendor:
        po_cem = inventory_service.create_purchase_order(
            project.id,
            PurchaseOrderCreateRequest(
                material_id=cement.id,
                vendor_id=steel_cement_vendor.id,
                ordered_quantity=800.0,
                unit_rate=390.0,
                expected_delivery_date=date.today() + timedelta(days=2),
                notes="PPC batch for 1st and 2nd floor slabs",
            ),
            owner,
        )
        grn_cem = inventory_service.record_grn(
            project_id=project.id,
            material_id=cement.id,
            received_quantity=500.0,
            challan_number="CH-GZB-4412",
            vehicle_number="UP14HT8821",
            purchase_order_id=po_cem.id,
            notes="Gate 1 weighbridge verified",
            filename="challan_cement.png",
            content_type="image/png",
            photo_bytes=_SAMPLE_PNG_BYTES,
            user=engineer,
            storage=storage,
        )
        inventory_service.verify_grn(
            grn_cem.id,
            GRNVerifyRequest(
                verification_status=GRNVerificationStatus.VERIFIED,
                notes="Matched against invoice #INV-902",
            ),
            owner,
        )
        inventory_service.log_consumption(
            project.id,
            MaterialConsumptionCreateRequest(
                material_id=cement.id,
                consumption_date=date.today(),
                quantity_consumed=380.0,
                purpose_notes="1st floor slab & 2nd floor column concrete batching",
            ),
            engineer,
        )
        created_records += 3

    if steel12 and steel_cement_vendor:
        po_stl = inventory_service.create_purchase_order(
            project.id,
            PurchaseOrderCreateRequest(
                material_id=steel12.id,
                vendor_id=steel_cement_vendor.id,
                ordered_quantity=6000.0,
                unit_rate=63.5,
                expected_delivery_date=date.today() + timedelta(days=3),
            ),
            owner,
        )
        inventory_service.record_grn(
            project_id=project.id,
            material_id=steel12.id,
            received_quantity=4500.0,
            challan_number="CH-GZB-4489",
            vehicle_number="UP16AT3310",
            purchase_order_id=po_stl.id,
            notes="Pending accounts weighbridge slip match",
            filename="challan_steel.png",
            content_type="image/png",
            photo_bytes=_SAMPLE_PNG_BYTES,
            user=engineer,
            storage=storage,
        )
        inventory_service.log_consumption(
            project.id,
            MaterialConsumptionCreateRequest(
                material_id=steel12.id,
                consumption_date=date.today(),
                quantity_consumed=1600.0,
                purpose_notes="2nd floor column reinforcement cage",
            ),
            engineer,
        )
        created_records += 3

    if aac and aac_vendor:
        inventory_service.create_purchase_order(
            project.id,
            PurchaseOrderCreateRequest(
                material_id=aac.id,
                vendor_id=aac_vendor.id,
                ordered_quantity=5000.0,
                unit_rate=57.0,
                expected_delivery_date=date.today() + timedelta(days=5),
            ),
            owner,
        )
        created_records += 1

    return created_records


def _seed_sample_contractors(
    db: Session,
    contractor_service: ContractorService,
    construction_service: ConstructionService,
    project: Project,
) -> int:
    """Seed sample work orders, milestone-linked bills, and payouts on SPR-IH."""
    if project.code != "SPR-IH" or contractor_service.work_orders.list_for_project(project.id):
        return 0

    user_repo = UserRepository(db)
    owner = user_repo.get_by_phone("9999000001")
    if not owner:
        return 0

    vendors = {v.name: v for v in contractor_service.ensure_default_vendors()}
    civil = vendors.get("Shree Balaji Civil Works")
    mep = vendors.get("Verma Electrical & Plumbing Co.")
    if not civil:
        return 0

    milestones = construction_service.milestones.list_for_project(project.id)
    verified_col_m = next(
        (m for m in milestones if m.stage_name == "Column & Beam Casting" and m.is_verified),
        None,
    )
    unverified_slab_m = next(
        (m for m in milestones if m.stage_name == "Slab Casting" and not m.is_verified),
        None,
    )

    wo_civil = contractor_service.create_work_order(
        project.id,
        ContractorWorkOrderCreateRequest(
            vendor_id=civil.id,
            scope_description="RCC Superstructure, Brickwork & External Plaster",
            contract_amount=2400000.0,
            retention_percentage=5.0,
        ),
        owner,
    )
    created_count = 1

    # Mobilization advance (paid)
    adv_bill = contractor_service.create_bill(
        project.id,
        ContractorBillCreateRequest(
            work_order_id=wo_civil.id,
            bill_type=ContractorBillType.ADVANCE,
            bill_date=date.today() - timedelta(days=20),
            gross_amount=200000.0,
            notes="Mobilization advance for shuttering & labor",
        ),
        owner,
    )
    contractor_service.approve_bill(adv_bill.id, owner)
    contractor_service.record_payment(
        project.id,
        ContractorPaymentCreateRequest(
            bill_id=adv_bill.id,
            payment_date=date.today() - timedelta(days=19),
            amount_paid=200000.0,
            payment_mode=ContractorPaymentMode.NEFT_RTGS,
            reference_number="UTR-HDFC-882104",
        ),
        owner,
    )
    created_count += 2

    # Verified milestone tranche (approved + partially paid)
    if verified_col_m:
        m_bill = contractor_service.create_bill(
            project.id,
            ContractorBillCreateRequest(
                work_order_id=wo_civil.id,
                linked_milestone_id=verified_col_m.id,
                bill_type=ContractorBillType.MILESTONE_TRANCHE,
                bill_date=date.today() - timedelta(days=5),
                gross_amount=400000.0,
                advance_adjusted=50000.0,
                notes="1st floor columns verified tranche",
            ),
            owner,
        )
        contractor_service.approve_bill(m_bill.id, owner)
        contractor_service.record_payment(
            project.id,
            ContractorPaymentCreateRequest(
                bill_id=m_bill.id,
                payment_date=date.today() - timedelta(days=3),
                amount_paid=250000.0,
                payment_mode=ContractorPaymentMode.NEFT_RTGS,
                reference_number="UTR-HDFC-889310",
            ),
            owner,
        )
        created_count += 2

    # Pending tranche gated on unverified 1st floor slab
    if unverified_slab_m:
        contractor_service.create_bill(
            project.id,
            ContractorBillCreateRequest(
                work_order_id=wo_civil.id,
                linked_milestone_id=unverified_slab_m.id,
                bill_type=ContractorBillType.MILESTONE_TRANCHE,
                bill_date=date.today(),
                gross_amount=350000.0,
                notes="Awaiting Owner verification of 1st Floor Slab Casting",
            ),
            owner,
        )
        created_count += 1

    if mep:
        contractor_service.create_work_order(
            project.id,
            ContractorWorkOrderCreateRequest(
                vendor_id=mep.id,
                scope_description="Concealed Electrical Conduiting & CPVC/SWR Plumbing",
                contract_amount=850000.0,
                retention_percentage=5.0,
            ),
            owner,
        )
        created_count += 1

    return created_count


def _seed_sample_units(
    db: Session,
    unit_service: UnitService,
    project: Project,
) -> int:
    """Idempotently seed realistic 1-5 BHK flats and ground shops across projects."""
    if unit_service.units.list_for_project(project.id):
        return 0

    user_repo = UserRepository(db)
    owner = user_repo.get_by_phone("9999000001")
    sales = user_repo.get_by_phone("9999000003") or owner
    if not owner or not sales:
        return 0

    floors = unit_service.floors.list_for_project(project.id)
    facings = ["North-East", "Park Facing", "East", "Main Road"]
    created = 0

    for floor in floors:
        if floor.floor_type in {FloorType.STILT_BASEMENT.value, FloorType.TERRACE.value}:
            continue
        unit_count = max(1, floor.total_units_planned or 2)
        for idx in range(unit_count):
            if floor.floor_type == FloorType.GROUND_SHOPS.value:
                unit_num = f"G-{idx + 1:02d}"
                u_type = UnitType.SHOP
                carpet = 320.0 + idx * 40.0
                sba = 420.0 + idx * 50.0
                rate = 11500.0
                plc = 150000.0 if idx == 0 else 0.0
                parking = 0.0
            else:
                unit_num = f"{floor.floor_number}{idx + 1:02d}"
                if project.code == "SPR-CS":
                    u_type = UnitType.ONE_BHK if idx % 2 == 0 else UnitType.TWO_BHK
                    carpet, sba, rate = (520.0, 680.0, 5600.0) if u_type == UnitType.ONE_BHK else (780.0, 1020.0, 5750.0)
                elif project.code == "SPR-GR":
                    u_type = UnitType.FIVE_BHK if idx == 0 else UnitType.THREE_BHK
                    carpet, sba, rate = (2250.0, 2850.0, 6400.0) if u_type == UnitType.FIVE_BHK else (1320.0, 1680.0, 6100.0)
                else:
                    u_type = UnitType.FOUR_BHK if idx % 2 == 0 else UnitType.THREE_BHK
                    carpet, sba, rate = (1650.0, 2100.0, 6350.0) if u_type == UnitType.FOUR_BHK else (1240.0, 1580.0, 6150.0)
                plc = 200000.0 if idx == 0 else 0.0
                parking = 250000.0

            unit = unit_service.create_unit(
                project.id,
                UnitCreateRequest(
                    floor_id=floor.id,
                    unit_number=unit_num,
                    unit_type=u_type,
                    carpet_area_sqft=carpet,
                    super_built_up_area_sqft=sba,
                    facing=facings[idx % len(facings)],
                    rate_per_sqft=rate,
                    plc_amount=plc,
                    parking_charges=parking,
                ),
                owner,
            )
            created += 1

            # Seed realistic lifecycle states on SPR-IH and completed SPR-SF
            if project.code == "SPR-SF":
                booked = unit_service.transition_status(
                    unit.id,
                    UnitTransitionRequest(
                        target_status=UnitStatus.BOOKED,
                        buyer_name_ref=f"Rajesh Sharma ({unit_num})",
                    ),
                    owner,
                )
                unit_service.transition_status(
                    booked.id,
                    UnitTransitionRequest(target_status=UnitStatus.SOLD),
                    owner,
                )
            elif project.code == "SPR-IH":
                if floor.floor_type == FloorType.GROUND_SHOPS.value and idx == 0:
                    booked = unit_service.transition_status(
                        unit.id,
                        UnitTransitionRequest(
                            target_status=UnitStatus.BOOKED,
                            buyer_name_ref="Agarwal Medicos & Mart",
                        ),
                        owner,
                    )
                    unit_service.transition_status(
                        booked.id,
                        UnitTransitionRequest(target_status=UnitStatus.SOLD),
                        owner,
                    )
                elif floor.floor_number == 1 and idx in {0, 1}:
                    unit_service.transition_status(
                        unit.id,
                        UnitTransitionRequest(
                            target_status=UnitStatus.BOOKED,
                            buyer_name_ref="Ankit & Neha Garg" if idx == 0 else "Vikram Malhotra",
                        ),
                        sales,
                    )
                elif floor.floor_number == 2 and idx == 0:
                    unit_service.place_hold(
                        unit.id,
                        UnitHoldRequest(
                            prospect_name="Priya & Rohit Saxena",
                            prospect_phone="9811223344",
                            hold_hours=48,
                            hold_notes="Token cheque verification in progress",
                        ),
                        sales,
                    )

    return created


def seed_master_data(db: Session) -> dict[str, int]:
    """Idempotently seed staff users, Ghaziabad projects, floors, stages, inventory, and contractors."""
    AuthService(db).seed_default_dev_users()
    faqs_created = FaqService(db).ensure_default_faqs()
    master_options_created = MasterService(db).ensure_default_options()
    notification_rules_created = NotificationService(db).ensure_default_rules()
    payment_templates = SalesService(db).ensure_default_templates()

    project_repo = ProjectRepository(db)
    floor_repo = BuildingFloorRepository(db)
    construction_service = ConstructionService(db)
    inventory_service = InventoryService(db)
    contractor_service = ContractorService(db)
    unit_service = UnitService(db)
    stages = construction_service.ensure_default_stages()
    materials = inventory_service.ensure_default_materials()
    for item in SAMPLE_VENDORS_CONTRACTORS:
        name = str(item["name"])
        if not contractor_service.vendors.get_by_name(name):
            contractor_service.vendors.create(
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
    vendors = contractor_service.vendors.list_vendors()

    projects_created = 0
    floors_created = 0
    milestones_created = 0
    sample_logs_created = 0
    inventory_records_created = 0
    contractor_records_created = 0
    units_created = 0

    for item in SAMPLE_GHAZIABAD_PROJECTS:
        project = project_repo.get_by_code(str(item["code"]))
        if not project:
            project = project_repo.create(
                Project(
                    name=str(item["name"]),
                    code=str(item["code"]),
                    plot_address=str(item["plot_address"]),
                    total_plot_area_sqft=float(item["total_plot_area_sqft"]),
                    total_floors=int(item["total_floors"]),
                    start_date=item["start_date"],
                    target_completion_date=item["target_completion_date"],
                    status=item["status"].value,
                    description=str(item["description"]),
                )
            )
            projects_created += 1

            floors = build_standard_floors(
                project_id=project.id,
                total_floors=int(item["total_floors"]),
                include_stilt_basement=bool(item["include_stilt_basement"]),
                include_ground_shops=bool(item["include_ground_shops"]),
                default_units_per_floor=int(item["default_units_per_floor"]),
            )
            floor_repo.create_many(floors)
            floors_created += len(floors)

        existing_milestones = construction_service.milestones.list_for_project(project.id)
        if not existing_milestones:
            created_m = construction_service.initialize_project_milestones(project.id)
            milestones_created += len(created_m)

        sample_logs_created += _seed_sample_construction_progress(
            db, construction_service, project
        )
        inventory_records_created += _seed_sample_inventory(
            db, inventory_service, project
        )
        contractor_records_created += _seed_sample_contractors(
            db, contractor_service, construction_service, project
        )
        units_created += _seed_sample_units(db, unit_service, project)

    return {
        "projects_created": projects_created,
        "floors_created": floors_created,
        "milestones_created": milestones_created,
        "sample_logs_created": sample_logs_created,
        "inventory_records_created": inventory_records_created,
        "contractor_records_created": contractor_records_created,
        "units_created": units_created,
        "faqs_created": faqs_created,
        "master_options_created": master_options_created,
        "notification_rules_created": notification_rules_created,
        "payment_templates_count": len(payment_templates),
        "stages_catalog_count": len(stages) or len(STANDARD_CONSTRUCTION_STAGES),
        "materials_catalog_count": len(materials) or len(STANDARD_MATERIALS_CATALOG),
        "vendors_catalog_count": len(vendors) or len(SAMPLE_VENDORS_CONTRACTORS),
    }


def main() -> None:
    db = SessionLocal()
    try:
        summary = seed_master_data(db)
        print(f"Seed complete: {summary}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
