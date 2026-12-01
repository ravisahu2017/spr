from datetime import date
from unittest.mock import MagicMock

from app.db.models.contractor_bill import (
    ContractorBill,
    ContractorBillStatus,
    ContractorBillType,
)
from app.db.models.contractor_payment import ContractorPayment, ContractorPaymentMode
from app.db.models.contractor_work_order import ContractorWorkOrder, WorkOrderStatus
from app.db.models.vendor_contractor import VendorContractor, VendorType
from app.db.repositories.contractor_bill_repository import ContractorBillRepository
from app.db.repositories.contractor_payment_repository import ContractorPaymentRepository
from app.db.repositories.contractor_work_order_repository import (
    ContractorWorkOrderRepository,
)
from app.db.repositories.vendor_contractor_repository import VendorContractorRepository


def test_vendor_and_work_order_repositories() -> None:
    mock_db = MagicMock()
    vendor = VendorContractor(
        id=1,
        name="Shree Balaji Civil Works",
        vendor_type=VendorType.CIVIL_CONTRACTOR.value,
        phone="9810200101",
    )
    v_repo = VendorContractorRepository(mock_db)
    mock_db.scalar.return_value = vendor
    assert v_repo.get_by_name("Shree Balaji Civil Works") is vendor
    mock_db.scalars.return_value.all.return_value = [vendor]
    assert v_repo.list_vendors(active_only=True) == [vendor]

    wo = ContractorWorkOrder(
        id=2,
        work_order_number="WO-SPR-IH-0001",
        project_id=1,
        vendor_id=1,
        scope_description="RCC work",
        contract_amount=1000000.0,
        status=WorkOrderStatus.ACTIVE.value,
    )
    wo_repo = ContractorWorkOrderRepository(mock_db)
    mock_db.scalar.return_value = 1
    assert wo_repo.count_for_project(1) == 1
    mock_db.scalars.return_value.all.return_value = [wo]
    assert wo_repo.list_for_project(1) == [wo]


def test_contractor_bill_and_payment_repositories() -> None:
    mock_db = MagicMock()
    bill = ContractorBill(
        id=3,
        bill_number="BILL-SPR-IH-0001",
        project_id=1,
        work_order_id=2,
        vendor_id=1,
        bill_type=ContractorBillType.MILESTONE_TRANCHE.value,
        bill_date=date.today(),
        gross_amount=100000.0,
        retention_held=5000.0,
        advance_adjusted=0.0,
        net_payable=95000.0,
        status=ContractorBillStatus.APPROVED.value,
    )
    bill_repo = ContractorBillRepository(mock_db)
    mock_db.scalar.return_value = bill
    assert bill_repo.get_with_relations(3) is bill
    mock_db.scalars.return_value.all.return_value = [bill]
    assert bill_repo.list_for_project(1) == [bill]

    payment = ContractorPayment(
        id=4,
        payment_number="PAY-SPR-IH-0001",
        project_id=1,
        vendor_id=1,
        bill_id=3,
        payment_date=date.today(),
        amount_paid=95000.0,
        payment_mode=ContractorPaymentMode.NEFT_RTGS.value,
        recorded_by_user_id=1,
    )
    pay_repo = ContractorPaymentRepository(mock_db)
    mock_db.scalar.return_value = 95000.0
    assert pay_repo.sum_for_bill(3) == 95000.0
    mock_db.scalars.return_value.all.return_value = [payment]
    assert pay_repo.list_for_project(1) == [payment]
