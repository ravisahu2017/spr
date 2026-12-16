from unittest.mock import MagicMock

from app.db.models.payment_plan_template import PaymentPlanTemplate
from app.db.models.unit_cost_sheet import UnitCostSheet
from app.db.models.unit_payment_schedule import UnitPaymentSchedule
from app.db.repositories.payment_plan_template_repository import (
    PaymentPlanTemplateRepository,
)
from app.db.repositories.unit_cost_sheet_repository import UnitCostSheetRepository
from app.db.repositories.unit_payment_schedule_repository import (
    UnitPaymentScheduleRepository,
)


def test_unit_cost_sheet_repository_queries() -> None:
    mock_db = MagicMock()
    mock_db.scalar.side_effect = [3, UnitCostSheet(id=1)]
    mock_db.scalars.return_value.all.return_value = [UnitCostSheet(id=1)]

    repo = UnitCostSheetRepository(mock_db)
    assert repo.count_for_project(1) == 3
    assert repo.get_with_relations(1) is not None
    assert len(repo.list_for_unit(10)) == 1
    assert len(repo.list_for_project(1)) == 1


def test_payment_plan_template_repository_queries() -> None:
    mock_db = MagicMock()
    mock_db.scalar.side_effect = [
        PaymentPlanTemplate(id=1, name="Standard CLP"),
        PaymentPlanTemplate(id=1, name="Standard CLP"),
    ]
    mock_db.scalars.return_value.all.return_value = [
        PaymentPlanTemplate(id=1, name="Standard CLP")
    ]

    repo = PaymentPlanTemplateRepository(mock_db)
    assert repo.get_by_name("Standard CLP") is not None
    assert repo.get_with_milestones(1) is not None
    assert len(repo.list_active()) == 1


def test_unit_payment_schedule_repository_queries() -> None:
    mock_db = MagicMock()
    mock_db.scalar.return_value = 2
    mock_db.scalars.return_value.all.return_value = [UnitPaymentSchedule(id=1)]

    repo = UnitPaymentScheduleRepository(mock_db)
    assert len(repo.list_for_unit(10)) == 1
    assert len(repo.list_for_cost_sheet(5)) == 1
    assert repo.count_for_template(1) == 2

    replaced = repo.replace_unit_schedule(10, [UnitPaymentSchedule(id=2)])
    assert len(replaced) == 1
    mock_db.execute.assert_called_once()
    mock_db.add_all.assert_called_once()
