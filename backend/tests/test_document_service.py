from datetime import date, datetime, timezone
from io import BytesIO
from unittest.mock import MagicMock

import pytest
from docx import Document
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.api.deps import get_current_user
from app.db.models.building_floor import BuildingFloor, FloorType
from app.db.models.buyer import Buyer
from app.db.models.buyer_payment import BuyerPayment
from app.db.models.contractor_payment import ContractorPaymentMode
from app.db.models.generated_document import GeneratedDocument, LegalDocumentType
from app.db.models.project import Project, ProjectStatus
from app.db.models.unit import Unit, UnitStatus, UnitType
from app.db.models.unit_cost_sheet import UnitCostSheet
from app.db.models.user import User, UserRole
from app.db.repositories.generated_document_repository import (
    GeneratedDocumentRepository,
)
from app.db.session import get_db
from app.main import app
from app.models.document import LegalDocumentGenerateRequest
from app.services.document_service import DocumentService
from app.services.storage_service import LocalStorageService


def _user(role: UserRole = UserRole.ACCOUNTS_SALES) -> User:
    return User(
        id=3,
        full_name="Sales Lead",
        phone="9999000003",
        role=role.value,
        password_hash="scrypt$00$00",
        assigned_project_ids=[],
        is_active=True,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


def _project() -> Project:
    return Project(
        id=1,
        name="SPR Imperial Heights",
        code="SPR-IH",
        plot_address="Indirapuram, Ghaziabad",
        total_plot_area_sqft=18500.0,
        total_floors=5,
        status=ProjectStatus.UNDER_CONSTRUCTION.value,
    )


def _floor() -> BuildingFloor:
    return BuildingFloor(
        id=12,
        project_id=1,
        name="2nd Floor",
        floor_type=FloorType.RESIDENTIAL_FLOOR.value,
        floor_number=2,
        sort_order=3,
        total_units_planned=4,
    )


def _unit(status_val: UnitStatus = UnitStatus.BOOKED) -> Unit:
    return Unit(
        id=42,
        project_id=1,
        floor_id=12,
        unit_number="201",
        unit_type=UnitType.THREE_BHK.value,
        carpet_area_sqft=1240.0,
        super_built_up_area_sqft=1580.0,
        facing="North-East",
        rate_per_sqft=6000.0,
        plc_amount=200000.0,
        parking_charges=250000.0,
        status=status_val.value,
        buyer_name_ref="Amit Gupta",
        floor=_floor(),
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


def _buyer() -> Buyer:
    return Buyer(
        id=7,
        project_id=1,
        unit_id=42,
        full_name="Amit Gupta",
        phone="9810998877",
        pan_number="ABCPG1234K",
        aadhaar_last4="4321",
        address="Indirapuram, Ghaziabad, UP",
        co_applicant_name="Neha Gupta",
    )


def test_generated_document_repository_queries() -> None:
    mock_db = MagicMock()
    mock_db.scalar.side_effect = [
        4,
        2,
        GeneratedDocument(id=1, document_number="DOC-SPR-IH-0001"),
    ]
    mock_db.scalars.return_value.all.return_value = [
        GeneratedDocument(id=1, document_number="DOC-SPR-IH-0001")
    ]

    repo = GeneratedDocumentRepository(mock_db)
    assert repo.count_for_project(1) == 4
    assert repo.max_version_for_unit_and_type(42, "allotment_letter") == 2
    assert repo.get_with_relations(1) is not None
    assert len(repo.list_for_project(1)) == 1


def test_readiness_guardrails_reject_missing_kyc_status_noc_and_balance(
    local_storage: LocalStorageService,
) -> None:
    mock_db = MagicMock()
    service = DocumentService(mock_db)
    service.projects = MagicMock()
    service.units = MagicMock()
    service.buyers = MagicMock()
    service.cost_sheets = MagicMock()
    service.schedules = MagicMock()
    service.payments = MagicMock()
    service.documents = MagicMock()

    service.projects.get.return_value = _project()
    service.units.get_with_relations.return_value = _unit(UnitStatus.BOOKED)

    # 1. Missing Buyer KYC
    service.buyers.get_by_unit_id.return_value = None
    with pytest.raises(HTTPException) as exc_kyc:
        service.generate_document(
            1,
            LegalDocumentGenerateRequest(
                unit_id=42, document_type=LegalDocumentType.ALLOTMENT_LETTER
            ),
            _user(),
            local_storage,
        )
    assert exc_kyc.value.status_code == 400
    assert "Buyer KYC" in exc_kyc.value.detail

    # 2. Unbooked (available) unit rejected
    service.buyers.get_by_unit_id.return_value = _buyer()
    service.units.get_with_relations.return_value = _unit(UnitStatus.AVAILABLE)
    with pytest.raises(HTTPException) as exc_avail:
        service.generate_document(
            1,
            LegalDocumentGenerateRequest(
                unit_id=42, document_type=LegalDocumentType.BBA
            ),
            _user(),
            local_storage,
        )
    assert exc_avail.value.status_code == 400

    # 3. Bank NOC missing bank/branch/loan ref
    service.units.get_with_relations.return_value = _unit(UnitStatus.BOOKED)
    with pytest.raises(HTTPException) as exc_noc:
        service.generate_document(
            1,
            LegalDocumentGenerateRequest(
                unit_id=42,
                document_type=LegalDocumentType.BANK_NOC,
                bank_name="HDFC Bank",
            ),
            _user(),
            local_storage,
        )
    assert exc_noc.value.status_code == 400
    assert "Bank Home Loan NOC" in exc_noc.value.detail

    # 4. Possession Letter blocked when outstanding balance > 0 without Owner override
    service.cost_sheets.list_for_unit.return_value = [
        UnitCostSheet(
            id=10,
            quote_number="CS-SPR-IH-0001",
            project_id=1,
            unit_id=42,
            unit_area_sqft=1580.0,
            base_rate_per_sqft=6000.0,
            effective_rate_per_sqft=6000.0,
            base_price=9480000.0,
            taxable_subtotal=9930000.0,
            gst_percentage=5.0,
            gst_amount=496500.0,
            maintenance_deposit=50000.0,
            total_payable=5000000.0,
            created_by_user_id=3,
        )
    ]
    service.schedules.list_for_unit.return_value = []
    service.payments.list_for_project.return_value = []

    with pytest.raises(HTTPException) as exc_poss:
        service.generate_document(
            1,
            LegalDocumentGenerateRequest(
                unit_id=42, document_type=LegalDocumentType.POSSESSION_LETTER
            ),
            _user(UserRole.ACCOUNTS_SALES),
            local_storage,
        )
    assert exc_poss.value.status_code == 400

    with pytest.raises(HTTPException) as exc_poss_role:
        service.generate_document(
            1,
            LegalDocumentGenerateRequest(
                unit_id=42,
                document_type=LegalDocumentType.POSSESSION_LETTER,
                override_balance_warning=True,
            ),
            _user(UserRole.ACCOUNTS_SALES),
            local_storage,
        )
    assert exc_poss_role.value.status_code == 403


def test_generate_all_five_templates_creates_valid_docx_and_pdf_with_versioning(
    local_storage: LocalStorageService,
) -> None:
    mock_db = MagicMock()
    service = DocumentService(mock_db)
    service.projects = MagicMock()
    service.units = MagicMock()
    service.buyers = MagicMock()
    service.cost_sheets = MagicMock()
    service.schedules = MagicMock()
    service.payments = MagicMock()
    service.documents = MagicMock()

    proj = _project()
    unit = _unit(UnitStatus.BOOKED)
    buyer = _buyer()
    sheet = UnitCostSheet(
        id=10,
        quote_number="CS-SPR-IH-0001",
        project_id=1,
        unit_id=42,
        unit_area_sqft=1580.0,
        base_rate_per_sqft=6000.0,
        effective_rate_per_sqft=6000.0,
        base_price=9480000.0,
        taxable_subtotal=9930000.0,
        gst_percentage=5.0,
        gst_amount=496500.0,
        maintenance_deposit=50000.0,
        total_payable=2000000.0,
        created_by_user_id=3,
    )
    pay = BuyerPayment(
        id=1,
        receipt_number="RCPT-SPR-IH-0001",
        project_id=1,
        unit_id=42,
        buyer_id=7,
        payment_date=date(2026, 12, 1),
        amount_received=2000000.0,
        payment_mode=ContractorPaymentMode.NEFT_RTGS.value,
        reference_number="UTR-4455",
        recorded_by_user_id=3,
    )

    service.projects.get.return_value = proj
    service.units.get_with_relations.return_value = unit
    service.buyers.get_by_unit_id.return_value = buyer
    service.cost_sheets.list_for_unit.return_value = [sheet]
    service.schedules.list_for_unit.return_value = []
    service.payments.list_for_project.return_value = [pay]
    service.documents.get_with_relations.return_value = None

    for idx, doc_type in enumerate(LegalDocumentType):
        service.documents.max_version_for_unit_and_type.return_value = idx
        service.documents.count_for_project.return_value = idx
        service.documents.create.side_effect = lambda d: setattr(d, "id", 100 + idx) or d

        created = service.generate_document(
            1,
            LegalDocumentGenerateRequest(
                unit_id=42,
                document_type=doc_type,
                bank_name="SBI Home Loans" if doc_type == LegalDocumentType.BANK_NOC else None,
                bank_branch="Raj Nagar, Ghaziabad" if doc_type == LegalDocumentType.BANK_NOC else None,
                loan_reference="SBI-HL-99021" if doc_type == LegalDocumentType.BANK_NOC else None,
            ),
            _user(UserRole.OWNER),
            local_storage,
        )
        assert created.version == idx + 1
        assert created.document_number == f"DOC-SPR-IH-{idx + 1:04d}"

        service.documents.get_with_relations.return_value = created
        _, docx_bytes = service.get_document_file(
            created.id, "docx", _user(UserRole.ACCOUNTS_SALES), local_storage
        )
        _, pdf_bytes = service.get_document_file(
            created.id, "pdf", _user(UserRole.ACCOUNTS_SALES), local_storage
        )
        service.documents.get_with_relations.return_value = None

        assert pdf_bytes.startswith(b"%PDF-1.4")
        assert pdf_bytes.endswith(b"%%EOF\n")
        assert b"Amit Gupta" in pdf_bytes

        parsed_doc = Document(BytesIO(docx_bytes))
        full_text = "\n".join(p.text for p in parsed_doc.paragraphs)
        assert "SPR INFRA HOMES PVT. LTD." in full_text
        assert "Amit Gupta" in full_text


def test_documents_endpoints_block_site_engineer() -> None:
    mock_db = MagicMock()
    app.dependency_overrides[get_db] = lambda: mock_db
    try:
        client = TestClient(app)
        assert client.get("/api/v1/documents/projects/1").status_code == 401
        app.dependency_overrides[get_current_user] = lambda: _user(
            UserRole.SITE_ENGINEER
        )
        assert client.get("/api/v1/documents/projects/1").status_code == 403
        assert client.get("/api/v1/documents/1/docx").status_code == 403
        assert client.get("/api/v1/documents/1/pdf").status_code == 403
    finally:
        app.dependency_overrides.clear()
