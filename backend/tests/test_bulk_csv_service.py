from pathlib import Path
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_current_user
from app.db.base import Base
from app.db.models.user import User, UserRole
from app.db.session import get_db
from app.main import app
from app.services.storage_service import LocalStorageService, get_storage_service


def _make_db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(
        bind=engine, autoflush=False, autocommit=False, expire_on_commit=False
    )
    return SessionLocal()


def _user(role: UserRole, uid: int = 1) -> User:
    return User(
        id=uid,
        full_name=f"Test {role.value}",
        phone=f"999900000{uid}",
        role=role.value,
        password_hash="scrypt$00$00",
        assigned_project_ids=[],
        is_active=True,
    )


def test_materials_csv_export_import_and_owner_only_rbac() -> None:
    db = _make_db()
    owner = _user(UserRole.OWNER, 1)
    accounts = _user(UserRole.ACCOUNTS_SALES, 2)
    eng = _user(UserRole.SITE_ENGINEER, 3)

    app.dependency_overrides[get_db] = lambda: db
    try:
        client = TestClient(app)

        # Non-owner blocked on materials export & import
        for forbidden in (accounts, eng):
            app.dependency_overrides[get_current_user] = lambda u=forbidden: u
            assert client.get("/api/v1/inventory/materials/export").status_code == 403
            res = client.post(
                "/api/v1/inventory/materials/import",
                files={"file": ("m.csv", b"name,category,unit\nTest,Cement,bags\n", "text/csv")},
            )
            assert res.status_code == 403

        # Owner downloads template & full list
        app.dependency_overrides[get_current_user] = lambda: owner
        tpl = client.get("/api/v1/inventory/materials/export?template_only=true")
        assert tpl.status_code == 200
        assert tpl.content.startswith(b"\xef\xbb\xbf")
        assert "reference_unit_price" in tpl.text

        # Owner uploads 3 rows: 1 valid with auto-code, 1 valid with explicit code, 1 invalid negative price
        csv_body = (
            "code,name,category,unit,default_reorder_level,reference_unit_price,is_active\n"
            ",Bulk PPC Cement,Cement,bags,75,395,true\n"
            "MAT-BULK-01,Bulk River Sand,Aggregates,cft,500,62.5,true\n"
            "MAT-BAD-01,Bad Negative Price,Cement,bags,10,-50,true\n"
        ).encode("utf-8")
        imp = client.post(
            "/api/v1/inventory/materials/import",
            data={"update_existing": "false"},
            files={"file": ("materials.csv", csv_body, "text/csv")},
        )
        assert imp.status_code == 200
        data = imp.json()
        assert data["created_count"] == 2
        assert data["updated_count"] == 0
        assert data["skipped_count"] == 0
        assert len(data["errors"]) == 1
        assert data["errors"][0]["row_number"] == 4

        # Re-uploading without update_existing skips existing rows
        imp_skip = client.post(
            "/api/v1/inventory/materials/import",
            data={"update_existing": "false"},
            files={
                "file": (
                    "materials.csv",
                    b"code,name,category,unit,default_reorder_level,reference_unit_price\nMAT-BULK-01,Bulk River Sand,Aggregates,cft,500,70\n",
                    "text/csv",
                )
            },
        )
        assert imp_skip.status_code == 200
        assert imp_skip.json()["skipped_count"] == 1
        assert imp_skip.json()["updated_count"] == 0

        # Re-uploading WITH update_existing=true updates reference_unit_price
        imp_upd = client.post(
            "/api/v1/inventory/materials/import",
            data={"update_existing": "true"},
            files={
                "file": (
                    "materials.csv",
                    b"code,name,category,unit,default_reorder_level,reference_unit_price\nMAT-BULK-01,Bulk River Sand,Aggregates,cft,600,72.5\n",
                    "text/csv",
                )
            },
        )
        assert imp_upd.status_code == 200
        assert imp_upd.json()["updated_count"] == 1

        exp = client.get("/api/v1/inventory/materials/export")
        assert exp.status_code == 200
        assert "Bulk PPC Cement" in exp.text
        assert "72.5" in exp.text
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_suppliers_and_contractors_csv_export_import_validation_and_rbac() -> None:
    db = _make_db()
    accounts = _user(UserRole.ACCOUNTS_SALES, 2)
    eng = _user(UserRole.SITE_ENGINEER, 3)

    app.dependency_overrides[get_db] = lambda: db
    try:
        client = TestClient(app)

        # Site engineer blocked with 403
        app.dependency_overrides[get_current_user] = lambda: eng
        assert client.get("/api/v1/vendors/suppliers/export").status_code == 403
        assert client.get("/api/v1/contractors/vendors/export").status_code == 403
        assert (
            client.post(
                "/api/v1/vendors/suppliers/import",
                files={"file": ("s.csv", b"name,phone\nA,9810200101\n", "text/csv")},
            ).status_code
            == 403
        )
        assert (
            client.post(
                "/api/v1/contractors/vendors/import",
                files={"file": ("c.csv", b"name,phone\nB,9810200102\n", "text/csv")},
            ).status_code
            == 403
        )

        # Accounts & Sales can import & export suppliers
        app.dependency_overrides[get_current_user] = lambda: accounts
        sup_csv = (
            "name,phone,contact_person,email,supplied_categories,credit_terms_days,pan_number,gst_number,bank_name,bank_account_number,bank_ifsc,agreed_rate_summary,city,is_active\n"
            "Bulk Steel Depot,9810200155,Amit,amit@steel.in,TMT Steel,21,ABCDE1234F,09ABCDE1234F1Z5,HDFC,1234567890,HDFC0001245,₹63/kg,Ghaziabad,true\n"
            "Bad Phone Supplier,12345,Bad,,,30,,,,,,,,true\n"
        ).encode("utf-8")
        s_imp = client.post(
            "/api/v1/vendors/suppliers/import",
            data={"update_existing": "false"},
            files={"file": ("suppliers.csv", sup_csv, "text/csv")},
        )
        assert s_imp.status_code == 200
        s_data = s_imp.json()
        assert s_data["created_count"] == 1
        assert len(s_data["errors"]) == 1
        assert s_data["errors"][0]["row_number"] == 3

        s_exp = client.get("/api/v1/vendors/suppliers/export")
        assert s_exp.status_code == 200
        assert "Bulk Steel Depot" in s_exp.text

        # Importing same name as Contractor fails cleanly with cross-type error, while valid contractor succeeds
        con_csv = (
            "name,vendor_type,phone,contact_person,email,pan_number,gst_number,bank_name,bank_account_number,bank_ifsc,agreed_rate_summary,city,is_active\n"
            "Bulk Civil Works,civil_contractor,9810200166,Raj,raj@civil.in,AAJFS4321K,,SBI,9876543210,SBIN0004120,₹240/sqft,Ghaziabad,true\n"
            "Bulk Steel Depot,civil_contractor,9810200177,,,,,,,,,,true\n"
        ).encode("utf-8")
        c_imp = client.post(
            "/api/v1/contractors/vendors/import",
            data={"update_existing": "true"},
            files={"file": ("contractors.csv", con_csv, "text/csv")},
        )
        assert c_imp.status_code == 200
        c_data = c_imp.json()
        assert c_data["created_count"] == 1
        assert len(c_data["errors"]) == 1
        assert "Material Supplier" in c_data["errors"][0]["reason"]

        c_exp = client.get("/api/v1/contractors/vendors/export")
        assert c_exp.status_code == 200
        assert "Bulk Civil Works" in c_exp.text
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_vendor_bills_csv_export_import_3way_match_and_rbac(tmp_path: Path) -> None:
    db = _make_db()
    owner = _user(UserRole.OWNER, 1)
    accounts = _user(UserRole.ACCOUNTS_SALES, 2)
    eng = _user(UserRole.SITE_ENGINEER, 3)
    unassigned_po = User(
        id=4,
        full_name="Unassigned PO",
        phone="9999000004",
        role=UserRole.PROJECT_OWNER.value,
        password_hash="scrypt$00$00",
        assigned_project_ids=[999],
        is_active=True,
    )
    db.add_all([owner, accounts, eng, unassigned_po])
    db.commit()

    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_storage_service] = lambda: LocalStorageService(
        root_dir=tmp_path
    )
    try:
        client = TestClient(app)
        app.dependency_overrides[get_current_user] = lambda: owner

        # Setup Project, Material, Supplier, PO, Verified GRN
        p_res = client.post(
            "/api/v1/projects",
            json={
                "name": "SPR Bill CSV Project",
                "code": "SPR-BCSV",
                "plot_address": "Indirapuram, Ghaziabad",
                "total_plot_area_sqft": 5000,
                "total_floors": 4,
            },
        )
        assert p_res.status_code == 201
        project_id = p_res.json()["id"]

        m_res = client.post(
            "/api/v1/inventory/materials",
            json={"code": "MAT-BCSV-01", "name": "CSV Cement", "category": "Cement", "unit": "bags"},
        )
        assert m_res.status_code == 201
        mat_id = m_res.json()["id"]

        s_res = client.post(
            "/api/v1/vendors",
            json={"name": "CSV Cement Supplier", "phone": "9810200191"},
        )
        assert s_res.status_code == 201
        sup_id = s_res.json()["id"]

        po_res = client.post(
            f"/api/v1/inventory/projects/{project_id}/pos",
            json={
                "vendor_id": sup_id,
                "items": [{"material_id": mat_id, "ordered_quantity": 100, "unit_rate": 400}],
            },
        )
        assert po_res.status_code == 201
        po_id = po_res.json()["id"]
        po_number = po_res.json()["po_number"]

        grn_res = client.post(
            f"/api/v1/inventory/projects/{project_id}/grns",
            data={
                "purchase_order_id": str(po_id),
                "material_id": str(mat_id),
                "received_quantity": "60",
                "challan_number": "CH-BCSV-01",
                "vehicle_number": "UP14AB1234",
            },
            files={"file": ("challan.jpg", b"\xff\xd8\xff\xe0test-jpeg", "image/jpeg")},
        )
        assert grn_res.status_code == 201
        grn_id = grn_res.json()["id"]
        grn_number = grn_res.json()["grn_number"]

        ver_res = client.post(
            f"/api/v1/inventory/grns/{grn_id}/verify",
            json={"verification_status": "verified"},
        )
        assert ver_res.status_code == 200

        # RBAC: site_engineer & unassigned project_owner blocked (403)
        for forbidden in (eng, unassigned_po):
            app.dependency_overrides[get_current_user] = lambda u=forbidden: u
            assert client.get(f"/api/v1/vendors/projects/{project_id}/bills/export").status_code == 403
            assert (
                client.post(
                    f"/api/v1/vendors/projects/{project_id}/bills/import",
                    files={
                        "file": (
                            "vb.csv",
                            b"po_number,vendor_invoice_number,bill_date,base_amount\nPO-1,INV-1,2026-12-20,1000\n",
                            "text/csv",
                        )
                    },
                ).status_code
                == 403
            )

        # Accounts & Sales can download template and import bills
        app.dependency_overrides[get_current_user] = lambda: accounts
        tpl = client.get(f"/api/v1/vendors/projects/{project_id}/bills/export?template_only=true")
        assert tpl.status_code == 200
        assert tpl.content.startswith(b"\xef\xbb\xbf")
        assert po_number in tpl.text
        assert f"{grn_number}:60" in tpl.text

        csv_body = (
            "po_number,bill_type,vendor_invoice_number,bill_date,grn_allocations,base_amount,gst_amount,notes\n"
            f"{po_number},invoice,INV-CSV-001,2026-12-20,{grn_number}:50,20000,3600,First CSV bill\n"
            f"{po_number},advance,ADV-CSV-001,2026-12-20,,5000,0,PO advance via CSV\n"
            f"{po_number},invoice,INV-NO-GRN,2026-12-20,,4000,0,Missing GRN fails 3-way match\n"
            "PO-UNKNOWN-999,invoice,INV-BAD-PO,2026-12-20,,1000,0,Bad PO\n"
        ).encode("utf-8")
        imp = client.post(
            f"/api/v1/vendors/projects/{project_id}/bills/import",
            files={"file": ("supplier_bills.csv", csv_body, "text/csv")},
        )
        assert imp.status_code == 200
        data = imp.json()
        assert data["created_count"] == 2
        assert data["skipped_count"] == 0
        assert len(data["errors"]) == 2

        # Export contains both created bills and re-importing skips both cleanly
        exp = client.get(f"/api/v1/vendors/projects/{project_id}/bills/export")
        assert exp.status_code == 200
        assert "INV-CSV-001" in exp.text
        assert "ADV-CSV-001" in exp.text
        assert f"{grn_number}:50" in exp.text

        re_imp = client.post(
            f"/api/v1/vendors/projects/{project_id}/bills/import",
            files={"file": ("reimport.csv", exp.content, "text/csv")},
        )
        assert re_imp.status_code == 200
        assert re_imp.json()["created_count"] == 0
        assert re_imp.json()["skipped_count"] == 2
        assert len(re_imp.json()["errors"]) == 0
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_contractor_bills_csv_export_import_and_rbac() -> None:
    db = _make_db()
    owner = _user(UserRole.OWNER, 1)
    accounts = _user(UserRole.ACCOUNTS_SALES, 2)
    eng = _user(UserRole.SITE_ENGINEER, 3)
    unassigned_po = User(
        id=4,
        full_name="Unassigned PO",
        phone="9999000004",
        role=UserRole.PROJECT_OWNER.value,
        password_hash="scrypt$00$00",
        assigned_project_ids=[999],
        is_active=True,
    )
    db.add_all([owner, accounts, eng, unassigned_po])
    db.commit()

    app.dependency_overrides[get_db] = lambda: db
    try:
        client = TestClient(app)
        app.dependency_overrides[get_current_user] = lambda: owner

        p_res = client.post(
            "/api/v1/projects",
            json={
                "name": "SPR Contractor CSV",
                "code": "SPR-CCSV",
                "plot_address": "Vaishali, Ghaziabad",
                "total_plot_area_sqft": 4000,
                "total_floors": 3,
            },
        )
        assert p_res.status_code == 201
        project_id = p_res.json()["id"]

        c_res = client.post(
            "/api/v1/contractors/vendors",
            json={
                "name": "CSV Civil Contractor",
                "vendor_type": "civil_contractor",
                "phone": "9810200192",
            },
        )
        assert c_res.status_code == 201
        con_id = c_res.json()["id"]

        wo_res = client.post(
            f"/api/v1/contractors/projects/{project_id}/work-orders",
            json={
                "vendor_id": con_id,
                "scope_description": "Brickwork and plaster",
                "contract_amount": 500000,
                "retention_percentage": 5.0,
            },
        )
        assert wo_res.status_code == 201
        wo_number = wo_res.json()["work_order_number"]

        # RBAC: site_engineer & unassigned project_owner blocked (403)
        for forbidden in (eng, unassigned_po):
            app.dependency_overrides[get_current_user] = lambda u=forbidden: u
            assert client.get(f"/api/v1/contractors/projects/{project_id}/bills/export").status_code == 403
            assert (
                client.post(
                    f"/api/v1/contractors/projects/{project_id}/bills/import",
                    files={
                        "file": (
                            "cb.csv",
                            b"work_order_number,bill_date,gross_amount\nWO-1,2026-12-20,50000\n",
                            "text/csv",
                        )
                    },
                ).status_code
                == 403
            )

        # Accounts & Sales can download template and import bills
        app.dependency_overrides[get_current_user] = lambda: accounts
        tpl = client.get(f"/api/v1/contractors/projects/{project_id}/bills/export?template_only=true")
        assert tpl.status_code == 200
        assert tpl.content.startswith(b"\xef\xbb\xbf")
        assert wo_number in tpl.text

        csv_body = (
            "work_order_number,bill_type,bill_date,gross_amount,retention_held,advance_adjusted,notes\n"
            f"{wo_number},milestone_tranche,2026-12-20,100000,,0,First RA bill via CSV\n"
            f"{wo_number},advance,2026-12-21,25000,0,0,Mobilization advance\n"
            "WO-BAD-999,milestone_tranche,2026-12-20,10000,,0,Unknown WO\n"
            f"{wo_number},bad_type,2026-12-20,10000,,0,Invalid type\n"
        ).encode("utf-8")
        imp = client.post(
            f"/api/v1/contractors/projects/{project_id}/bills/import",
            files={"file": ("contractor_bills.csv", csv_body, "text/csv")},
        )
        assert imp.status_code == 200
        data = imp.json()
        assert data["created_count"] == 2
        assert data["skipped_count"] == 0
        assert len(data["errors"]) == 2

        exp = client.get(f"/api/v1/contractors/projects/{project_id}/bills/export")
        assert exp.status_code == 200
        assert "First RA bill via CSV" in exp.text
        assert "Mobilization advance" in exp.text

        # Re-importing exported CSV skips already-existing bill_numbers cleanly
        re_imp = client.post(
            f"/api/v1/contractors/projects/{project_id}/bills/import",
            files={"file": ("reimport.csv", exp.content, "text/csv")},
        )
        assert re_imp.status_code == 200
        assert re_imp.json()["created_count"] == 0
        assert re_imp.json()["skipped_count"] == 2
        assert len(re_imp.json()["errors"]) == 0

        # [T5.21] Date range filtering on contractor bills export
        dec20_only = client.get(
            f"/api/v1/contractors/projects/{project_id}/bills/export?from_date=2026-12-20&to_date=2026-12-20"
        )
        assert dec20_only.status_code == 200
        assert "First RA bill via CSV" in dec20_only.text
        assert "Mobilization advance" not in dec20_only.text

        bad_range = client.get(
            f"/api/v1/contractors/projects/{project_id}/bills/export?from_date=2026-12-25&to_date=2026-12-20"
        )
        assert bad_range.status_code == 400
    finally:
        app.dependency_overrides.clear()
        db.close()


def test_opening_balance_and_chronological_party_ledger_csv_export(tmp_path: Path) -> None:
    db = _make_db()
    owner = _user(UserRole.OWNER, 1)
    accounts = _user(UserRole.ACCOUNTS_SALES, 2)
    eng = _user(UserRole.SITE_ENGINEER, 3)
    db.add_all([owner, accounts, eng])
    db.commit()

    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_storage_service] = lambda: LocalStorageService(
        root_dir=tmp_path
    )
    try:
        client = TestClient(app)
        app.dependency_overrides[get_current_user] = lambda: owner

        p_res = client.post(
            "/api/v1/projects",
            json={
                "name": "SPR Ledger Project",
                "code": "SPR-LED",
                "plot_address": "Indirapuram, Ghaziabad",
                "total_plot_area_sqft": 5000,
                "total_floors": 4,
            },
        )
        assert p_res.status_code == 201
        project_id = p_res.json()["id"]

        # Create Supplier with Opening Balance ₹1,50,000
        s_res = client.post(
            "/api/v1/vendors",
            json={
                "name": "AK Concrete RMC",
                "phone": "9810200199",
                "opening_balance": 150000,
                "opening_balance_date": "2026-12-01",
                "opening_balance_notes": "B.Bal per statement",
            },
        )
        assert s_res.status_code == 201
        sup = s_res.json()
        sup_id = sup["id"]
        assert sup["opening_balance"] == 150000.0
        assert sup["opening_balance_date"] == "2026-12-01"

        # Create Contractor with negative Opening Balance (opening advance ₹20,000)
        c_res = client.post(
            "/api/v1/contractors/vendors",
            json={
                "name": "Sharma Civil Ledger",
                "vendor_type": "civil_contractor",
                "phone": "9810200198",
                "opening_balance": -20000,
                "opening_balance_date": "2026-12-01",
                "opening_balance_notes": "Advance carried forward",
            },
        )
        assert c_res.status_code == 201
        con_id = c_res.json()["id"]

        # Raise Contractor Work Order + Bill (₹1,00,000 gross, 0% ret -> ₹1,00,000 net), approve & pay ₹30,000
        wo_res = client.post(
            f"/api/v1/contractors/projects/{project_id}/work-orders",
            json={
                "vendor_id": con_id,
                "scope_description": "Plastering",
                "contract_amount": 300000,
                "retention_percentage": 0.0,
            },
        )
        assert wo_res.status_code == 201
        wo_id = wo_res.json()["id"]

        cb_res = client.post(
            f"/api/v1/contractors/projects/{project_id}/bills",
            json={
                "work_order_id": wo_id,
                "bill_type": "milestone_tranche",
                "bill_date": "2026-12-10",
                "gross_amount": 100000,
                "retention_held": 0,
                "advance_adjusted": 0,
                "notes": "Dec RA bill",
            },
        )
        assert cb_res.status_code == 201
        cb_id = cb_res.json()["id"]
        assert client.post(f"/api/v1/contractors/bills/{cb_id}/approve").status_code == 200
        assert (
            client.post(
                f"/api/v1/contractors/projects/{project_id}/payments",
                json={
                    "bill_id": cb_id,
                    "payment_date": "2026-12-15",
                    "amount_paid": 30000,
                    "payment_mode": "neft_rtgs",
                    "reference_number": "UTR-LED-001",
                },
            ).status_code
            == 201
        )

        # Verify contractor board ledger reflects opening_balance (-20000) + net_payable (70000) = 50000
        board = client.get(f"/api/v1/contractors/projects/{project_id}").json()
        assert board["vendor_ledger"][0]["opening_balance"] == -20000.0
        assert board["vendor_ledger"][0]["net_balance_payable"] == 50000.0

        # Download chronological contractor party ledger CSV: -20000 + 100000 - 30000 = 50000
        c_led = client.get(f"/api/v1/contractors/vendors/{con_id}/ledger/export")
        assert c_led.status_code == 200
        assert c_led.content.startswith(b"\xef\xbb\xbf")
        assert "Opening Balance" in c_led.text
        assert "UTR-LED-001" in c_led.text
        assert "Closing Balance" in c_led.text
        assert "50000.0" in c_led.text

        # Download supplier party ledger CSV (even with 0 bills, shows Opening & Closing 150000)
        s_led = client.get(f"/api/v1/vendors/{sup_id}/ledger/export")
        assert s_led.status_code == 200
        assert "150000.0" in s_led.text
        assert "B.Bal per statement" in s_led.text

        # Summary ledger CSV exports work for Accounts & Sales
        app.dependency_overrides[get_current_user] = lambda: accounts
        assert client.get(f"/api/v1/vendors/projects/{project_id}/ledger/export").status_code == 200
        c_sum = client.get(f"/api/v1/contractors/projects/{project_id}/ledger/export")
        assert c_sum.status_code == 200
        assert "Sharma Civil Ledger" in c_sum.text

        # Site Engineer blocked (403) on all ledger exports
        app.dependency_overrides[get_current_user] = lambda: eng
        assert client.get(f"/api/v1/vendors/{sup_id}/ledger/export").status_code == 403
        assert client.get(f"/api/v1/contractors/vendors/{con_id}/ledger/export").status_code == 403
        assert client.get(f"/api/v1/vendors/projects/{project_id}/ledger/export").status_code == 403
        assert client.get(f"/api/v1/contractors/projects/{project_id}/ledger/export").status_code == 403
    finally:
        app.dependency_overrides.clear()
        db.close()
