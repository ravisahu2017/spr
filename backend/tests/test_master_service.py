from datetime import datetime, timezone

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_current_user
from app.db.base import Base
from app.db.master_seed_data import DEFAULT_MASTER_OPTIONS
from app.db.models.building_floor import BuildingFloor, FloorType
from app.db.models.construction_stage import StageScope
from app.db.models.master_option import MasterCategory
from app.db.models.material import Material
from app.db.models.project import Project, ProjectStatus
from app.db.models.user import User, UserRole
from app.db.models.vendor_contractor import VendorContractor
from app.db.session import get_db
from app.main import app
from app.models.construction import ConstructionStageCreateRequest, ConstructionStageUpdateRequest
from app.models.contractor import VendorContractorCreateRequest
from app.models.inventory import MaterialUpdateRequest
from app.models.master import MasterOptionCreateRequest, MasterOptionUpdateRequest
from app.models.unit import UnitCreateRequest
from app.services.construction_service import ConstructionService
from app.services.contractor_service import ContractorService
from app.services.inventory_service import InventoryService
from app.services.master_service import MasterService
from app.services.unit_service import UnitService


def _user(role: UserRole, user_id: int = 1) -> User:
    now = datetime.now(timezone.utc)
    return User(
        id=user_id,
        full_name="Test Staff",
        phone=f"999900000{user_id}",
        role=role.value,
        password_hash="scrypt$00$00",
        assigned_project_ids=[],
        is_active=True,
        created_at=now,
        updated_at=now,
    )


def _sqlite_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    return SessionLocal()


def test_ensure_default_options_seeds_all_categories_idempotently() -> None:
    db = _sqlite_session()
    try:
        service = MasterService(db)
        inserted_first = service.ensure_default_options()
        assert inserted_first == len(DEFAULT_MASTER_OPTIONS)
        assert service.ensure_default_options() == 0

        all_opts = service.list_options(None, True, _user(UserRole.OWNER))
        categories_present = {opt.category for opt in all_opts}
        assert categories_present == set(MasterCategory)
    finally:
        db.close()


def test_master_option_owner_crud_guards_and_safe_delete() -> None:
    db = _sqlite_session()
    try:
        owner = _user(UserRole.OWNER)
        accounts = _user(UserRole.ACCOUNTS_SALES, user_id=2)
        service = MasterService(db)
        service.ensure_default_options()

        # Non-owner blocked from include_inactive and mutations
        with pytest.raises(HTTPException) as exc:
            service.list_options(MasterCategory.UNIT_TYPE, True, accounts)
        assert exc.value.status_code == 403

        with pytest.raises(HTTPException) as exc:
            service.create_option(
                MasterOptionCreateRequest(
                    category=MasterCategory.CONTRACTOR_TRADE,
                    code="paint_contractor",
                    label="Paint Contractor",
                ),
                accounts,
            )
        assert exc.value.status_code == 403

        # Hold duration & GST slab numeric checks
        with pytest.raises(HTTPException):
            service.create_option(
                MasterOptionCreateRequest(
                    category=MasterCategory.HOLD_DURATION,
                    code="two_days",
                    label="Two Days",
                ),
                owner,
            )
        with pytest.raises(HTTPException):
            service.create_option(
                MasterOptionCreateRequest(
                    category=MasterCategory.GST_SLAB,
                    code="125",
                    label="125%",
                ),
                owner,
            )

        # Owner creates & edits custom contractor trade
        created = service.create_option(
            MasterOptionCreateRequest(
                category=MasterCategory.CONTRACTOR_TRADE,
                code="paint_contractor",
                label="Paint & Putty Contractor",
                sort_order=60,
            ),
            owner,
        )
        assert created.code == "paint_contractor"

        # Duplicate blocked
        with pytest.raises(HTTPException) as dup:
            service.create_option(
                MasterOptionCreateRequest(
                    category=MasterCategory.CONTRACTOR_TRADE,
                    code="paint_contractor",
                    label="Duplicate",
                ),
                owner,
            )
        assert dup.value.status_code == 409

        # In-use option cannot be deleted
        db.add(
            VendorContractor(
                name="Verma Painters",
                vendor_type="paint_contractor",
                phone="9876500111",
                city="Ghaziabad",
                is_active=True,
            )
        )
        db.commit()
        with pytest.raises(HTTPException) as in_use:
            service.delete_option(created.id, owner)
        assert in_use.value.status_code == 409

        # Deactivation works when other active options remain
        updated = service.update_option(
            created.id, MasterOptionUpdateRequest(is_active=False), owner
        )
        assert updated.is_active is False

        # Unused option deletes cleanly
        unused = service.create_option(
            MasterOptionCreateRequest(
                category=MasterCategory.UNIT_FACING,
                code="Club Facing",
                label="Club Facing",
            ),
            owner,
        )
        service.delete_option(unused.id, owner)
        assert service.options.get(unused.id) is None

        # Cannot deactivate or delete the last active option in a category
        gst_opts = service.list_options(MasterCategory.GST_SLAB, False, owner)
        for opt in gst_opts[1:]:
            service.update_option(opt.id, MasterOptionUpdateRequest(is_active=False), owner)
        with pytest.raises(HTTPException) as last_deact:
            service.update_option(
                gst_opts[0].id, MasterOptionUpdateRequest(is_active=False), owner
            )
        assert last_deact.value.status_code == 409
        with pytest.raises(HTTPException) as last_del:
            service.delete_option(gst_opts[0].id, owner)
        assert last_del.value.status_code == 409
    finally:
        db.close()


def test_dynamic_master_codes_accepted_in_contractors_and_units() -> None:
    db = _sqlite_session()
    try:
        owner = _user(UserRole.OWNER)
        masters = MasterService(db)
        masters.ensure_default_options()
        masters.create_option(
            MasterOptionCreateRequest(
                category=MasterCategory.CONTRACTOR_TRADE,
                code="waterproofing_contractor",
                label="Waterproofing Specialist",
            ),
            owner,
        )
        masters.create_option(
            MasterOptionCreateRequest(
                category=MasterCategory.UNIT_TYPE,
                code="penthouse",
                label="Penthouse",
            ),
            owner,
        )

        # Register contractor with custom trade & list includes it
        c_service = ContractorService(db)
        contractor = c_service.create_vendor(
            VendorContractorCreateRequest(
                name="Shield Waterproofing Co",
                vendor_type="waterproofing_contractor",
                phone="9899112233",
            ),
            owner,
        )
        assert contractor.vendor_type == "waterproofing_contractor"
        listed_names = {c.name for c in c_service.list_vendors(owner)}
        assert "Shield Waterproofing Co" in listed_names

        # Register unit with custom unit_type & validate invalid option fails
        project = Project(
            name="SPR Test Tower",
            code="SPR-TST",
            plot_address="Raj Nagar Ext, Ghaziabad",
            total_plot_area_sqft=10000,
            total_floors=3,
            status=ProjectStatus.UNDER_CONSTRUCTION.value,
        )
        db.add(project)
        db.commit()
        db.refresh(project)
        floor = BuildingFloor(
            project_id=project.id,
            name="1st Floor",
            floor_number=1,
            floor_type=FloorType.RESIDENTIAL_FLOOR.value,
            sort_order=1,
            total_units_planned=2,
        )
        db.add(floor)
        db.commit()
        db.refresh(floor)

        u_service = UnitService(db)
        unit = u_service.create_unit(
            project.id,
            UnitCreateRequest(
                floor_id=floor.id,
                unit_number="PH-101",
                unit_type="penthouse",
                carpet_area_sqft=1800,
                super_built_up_area_sqft=2300,
                facing="North-East",
                rate_per_sqft=6500,
            ),
            owner,
        )
        assert unit.unit_type == "penthouse"

        with pytest.raises(HTTPException) as bad_type:
            u_service.create_unit(
                project.id,
                UnitCreateRequest(
                    floor_id=floor.id,
                    unit_number="PH-102",
                    unit_type="non_existent_type",
                    carpet_area_sqft=1200,
                    super_built_up_area_sqft=1500,
                ),
                owner,
            )
        assert bad_type.value.status_code == 400
    finally:
        db.close()


def test_material_and_stage_owner_crud_and_safe_delete() -> None:
    db = _sqlite_session()
    try:
        owner = _user(UserRole.OWNER)
        accounts = _user(UserRole.ACCOUNTS_SALES, user_id=2)
        MasterService(db).ensure_default_options()

        # Material edit & safe-delete
        inv = InventoryService(db)
        inv.ensure_default_materials()
        unused_mat = inv.materials.create(
            Material(
                code="TST-01",
                name="Test Epoxy Grout",
                category="Finishing",
                unit="Kg",
                default_reorder_level=10,
                is_active=True,
            )
        )
        with pytest.raises(HTTPException) as exc:
            inv.update_material(unused_mat.id, MaterialUpdateRequest(name="Nope"), accounts)
        assert exc.value.status_code == 403

        edited = inv.update_material(
            unused_mat.id,
            MaterialUpdateRequest(default_reorder_level=25, is_active=False),
            owner,
        )
        assert edited.default_reorder_level == 25
        assert edited.is_active is False
        assert all(m.id != unused_mat.id for m in inv.list_materials(False, owner))
        assert any(m.id == unused_mat.id for m in inv.list_materials(True, owner))
        inv.delete_material(unused_mat.id, owner)
        assert inv.materials.get(unused_mat.id) is None

        # Construction stage create/edit/deactivate/delete
        con = ConstructionService(db)
        con.ensure_default_stages()
        stage = con.create_stage(
            ConstructionStageCreateRequest(
                name="Solar Roof Setup",
                scope=StageScope.PROJECT,
                sequence_order=95,
            ),
            owner,
        )
        assert stage.is_active is True
        updated_stage = con.update_stage(
            stage.id,
            ConstructionStageUpdateRequest(sequence_order=96, is_active=False),
            owner,
        )
        assert updated_stage.sequence_order == 96
        assert updated_stage.is_active is False
        con.delete_stage(stage.id, owner)
        assert con.stages.get(stage.id) is None
    finally:
        db.close()


def test_master_endpoints_rbac_and_status_codes() -> None:
    db = _sqlite_session()
    owner = _user(UserRole.OWNER)
    engineer = _user(UserRole.SITE_ENGINEER, user_id=3)
    active_user = {"current": engineer}

    def override_db():
        yield db

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = lambda: active_user["current"]
    try:
        client = TestClient(app)

        # Site engineer can read active options
        res = client.get("/api/v1/masters/options?category=unit_type")
        assert res.status_code == 200
        assert any(item["code"] == "2_bhk" for item in res.json())

        # Site engineer cannot mutate options, materials, or stages
        assert (
            client.post(
                "/api/v1/masters/options",
                json={
                    "category": "unit_type",
                    "code": "villa",
                    "label": "Villa",
                },
            ).status_code
            == 403
        )
        assert (
            client.post(
                "/api/v1/construction/stages",
                json={"name": "Custom Stage", "scope": "project", "sequence_order": 99},
            ).status_code
            == 403
        )

        # Owner can create, update, and delete
        active_user["current"] = owner
        create_res = client.post(
            "/api/v1/masters/options",
            json={"category": "unit_type", "code": "studio", "label": "Studio Flat"},
        )
        assert create_res.status_code == 201
        opt_id = create_res.json()["id"]

        patch_res = client.patch(
            f"/api/v1/masters/options/{opt_id}",
            json={"label": "Studio Apartment", "sort_order": 5},
        )
        assert patch_res.status_code == 200
        assert patch_res.json()["label"] == "Studio Apartment"

        del_res = client.delete(f"/api/v1/masters/options/{opt_id}")
        assert del_res.status_code == 204
    finally:
        app.dependency_overrides.clear()
        db.close()
