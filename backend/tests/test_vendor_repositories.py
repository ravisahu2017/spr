from unittest.mock import MagicMock

from app.db.models.vendor_bill import VendorBill
from app.db.models.vendor_contractor import VendorContractor
from app.db.models.vendor_payment import VendorPayment
from app.db.repositories.vendor_bill_repository import VendorBillRepository
from app.db.repositories.vendor_contractor_repository import VendorContractorRepository
from app.db.repositories.vendor_payment_repository import VendorPaymentRepository


def test_vendor_contractor_repository_filters() -> None:
    mock_db = MagicMock()
    mock_db.scalars.return_value.all.return_value = [
        VendorContractor(id=1, name="C1", vendor_type="civil_contractor", phone="999")
    ]
    repo = VendorContractorRepository(mock_db)

    assert len(repo.list_contractors(active_only=True)) == 1
    assert len(repo.list_suppliers(active_only=True)) == 1
    assert mock_db.scalars.call_count == 2


def test_vendor_bill_repository_queries() -> None:
    mock_db = MagicMock()
    mock_db.scalar.side_effect = [2, VendorBill(id=1), 120.0]
    mock_db.scalars.return_value.all.return_value = [VendorBill(id=1)]
    mock_db.execute.return_value.all.return_value = [(21, 150.0)]

    repo = VendorBillRepository(mock_db)
    assert repo.count_for_project(1) == 2
    assert repo.get_with_relations(1) is not None
    assert repo.sum_billed_qty_for_grn(21) == 120.0
    assert len(repo.list_for_project(1)) == 1
    assert repo.sum_billed_qty_by_grn(1) == {21: 150.0}

    repo.create_grn_links([])
    mock_db.add_all.assert_not_called()


def test_vendor_payment_repository_queries() -> None:
    mock_db = MagicMock()
    mock_db.scalar.side_effect = [3, 45000.0]
    mock_db.scalars.return_value.all.return_value = [VendorPayment(id=1)]

    repo = VendorPaymentRepository(mock_db)
    assert repo.count_for_project(1) == 3
    assert repo.sum_for_bill(5) == 45000.0
    assert len(repo.list_for_project(1)) == 1
