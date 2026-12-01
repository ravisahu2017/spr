from datetime import date, datetime, timezone
from unittest.mock import MagicMock

from app.db.models.boq_budget import BOQBudget
from app.db.models.goods_receipt_note import GoodsReceiptNote, GRNVerificationStatus
from app.db.models.material import Material
from app.db.models.material_consumption import MaterialConsumption
from app.db.models.purchase_order import POStatus, PurchaseOrder
from app.db.repositories.boq_budget_repository import BOQBudgetRepository
from app.db.repositories.goods_receipt_note_repository import GoodsReceiptNoteRepository
from app.db.repositories.material_consumption_repository import MaterialConsumptionRepository
from app.db.repositories.material_repository import MaterialRepository
from app.db.repositories.purchase_order_repository import PurchaseOrderRepository


def test_material_and_boq_repositories() -> None:
    mock_db = MagicMock()
    mat = Material(
        id=1,
        code="MAT-CEM-PPC",
        name="Cement",
        category="Cement",
        unit="bags",
        default_reorder_level=150,
    )
    mat_repo = MaterialRepository(mock_db)
    mock_db.scalar.return_value = mat
    assert mat_repo.get_by_code("MAT-CEM-PPC") is mat
    mock_db.scalars.return_value.all.return_value = [mat]
    assert mat_repo.list_active() == [mat]

    boq = BOQBudget(
        id=2,
        project_id=1,
        material_id=1,
        estimated_quantity=2000,
        estimated_unit_rate=395,
        low_stock_threshold=150,
    )
    boq_repo = BOQBudgetRepository(mock_db)
    mock_db.scalar.return_value = boq
    assert boq_repo.get_by_project_and_material(1, 1) is boq
    mock_db.scalars.return_value.all.return_value = [boq]
    assert boq_repo.list_for_project(1) == [boq]


def test_po_grn_and_consumption_repositories() -> None:
    mock_db = MagicMock()
    po = PurchaseOrder(
        id=1,
        po_number="PO-SPR-IH-0001",
        project_id=1,
        material_id=1,
        vendor_name="Vendor",
        ordered_quantity=500,
        unit_rate=390,
        status=POStatus.ORDERED.value,
        created_by_user_id=1,
    )
    po_repo = PurchaseOrderRepository(mock_db)
    mock_db.scalar.return_value = 1
    assert po_repo.count_for_project(1) == 1
    mock_db.scalars.return_value.all.return_value = [po]
    assert po_repo.list_for_project(1) == [po]

    grn = GoodsReceiptNote(
        id=1,
        grn_number="GRN-SPR-IH-0001",
        project_id=1,
        material_id=1,
        received_quantity=300,
        challan_number="CH-1",
        challan_photo_storage_key="k.png",
        challan_photo_filename="k.png",
        challan_photo_content_type="image/png",
        received_by_user_id=2,
        received_at=datetime.now(timezone.utc),
        verification_status=GRNVerificationStatus.PENDING_VERIFICATION.value,
    )
    grn_repo = GoodsReceiptNoteRepository(mock_db)
    mock_db.scalar.return_value = 300.0
    assert grn_repo.sum_received_for_material(1, 1) == 300.0
    mock_db.execute.return_value.all.return_value = [(1, 300.0)]
    assert grn_repo.sum_by_material(1) == {1: 300.0}
    mock_db.scalars.return_value.all.return_value = [grn]
    assert grn_repo.list_for_project(1) == [grn]

    cons = MaterialConsumption(
        id=1,
        project_id=1,
        material_id=1,
        consumption_date=date.today(),
        quantity_consumed=120,
        logged_by_user_id=2,
    )
    cons_repo = MaterialConsumptionRepository(mock_db)
    mock_db.scalar.return_value = 120.0
    assert cons_repo.sum_consumed_for_material(1, 1) == 120.0
    mock_db.execute.return_value.all.return_value = [(1, 120.0)]
    assert cons_repo.sum_by_material(1) == {1: 120.0}
    mock_db.scalars.return_value.all.return_value = [cons]
    assert cons_repo.list_for_project(1) == [cons]
