from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_current_user
from app.db.base import Base
from app.db.models.user import User, UserRole
from app.db.session import get_db
from app.main import app


def _make_db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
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
