from unittest.mock import MagicMock

from app.db.models.buyer import Buyer
from app.db.models.buyer_payment import BuyerPayment
from app.db.models.demand_letter import DemandLetter
from app.db.repositories.buyer_payment_repository import BuyerPaymentRepository
from app.db.repositories.buyer_repository import BuyerRepository
from app.db.repositories.demand_letter_repository import DemandLetterRepository


def test_buyer_repository_queries() -> None:
    mock_db = MagicMock()
    mock_db.scalar.return_value = Buyer(id=1, full_name="Rajesh", phone="9999001122")
    mock_db.scalars.return_value.all.return_value = [
        Buyer(id=1, full_name="Rajesh", phone="9999001122")
    ]

    repo = BuyerRepository(mock_db)
    assert repo.get_by_unit_id(42) is not None
    assert len(repo.list_for_project(1)) == 1


def test_demand_letter_repository_queries() -> None:
    mock_db = MagicMock()
    mock_db.scalar.side_effect = [
        2,
        DemandLetter(id=1, demand_number="DEM-SPR-IH-0001"),
        DemandLetter(id=1, demand_number="DEM-SPR-IH-0001"),
    ]
    mock_db.scalars.return_value.all.return_value = [
        DemandLetter(id=1, demand_number="DEM-SPR-IH-0001")
    ]

    repo = DemandLetterRepository(mock_db)
    assert repo.count_for_project(1) == 2
    assert repo.get_by_schedule_item_id(10) is not None
    assert repo.get_with_relations(1) is not None
    assert len(repo.list_for_project(1)) == 1


def test_buyer_payment_repository_queries() -> None:
    mock_db = MagicMock()
    mock_db.scalar.side_effect = [
        4,
        250000.0,
        150000.0,
        BuyerPayment(id=1, receipt_number="RCPT-SPR-IH-0001"),
    ]
    mock_db.scalars.return_value.all.return_value = [
        BuyerPayment(id=1, receipt_number="RCPT-SPR-IH-0001")
    ]

    repo = BuyerPaymentRepository(mock_db)
    assert repo.count_for_project(1) == 4
    assert repo.sum_for_unit(42) == 250000.0
    assert repo.sum_for_demand(1) == 150000.0
    assert repo.get_with_relations(1) is not None
    assert len(repo.list_for_project(1)) == 1
