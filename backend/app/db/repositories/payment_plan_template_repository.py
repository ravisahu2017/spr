from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models.payment_plan_template import PaymentPlanTemplate
from app.db.repositories.base import BaseRepository


class PaymentPlanTemplateRepository(BaseRepository[PaymentPlanTemplate]):
    """Database operations for reusable CLP and Time-Linked payment plan templates."""

    def __init__(self, db: Session) -> None:
        super().__init__(PaymentPlanTemplate, db)

    def get_by_name(self, name: str) -> PaymentPlanTemplate | None:
        stmt = (
            select(PaymentPlanTemplate)
            .options(selectinload(PaymentPlanTemplate.milestones))
            .where(PaymentPlanTemplate.name == name)
        )
        return self.db.scalar(stmt)

    def get_with_milestones(self, template_id: int) -> PaymentPlanTemplate | None:
        stmt = (
            select(PaymentPlanTemplate)
            .options(selectinload(PaymentPlanTemplate.milestones))
            .where(PaymentPlanTemplate.id == template_id)
        )
        return self.db.scalar(stmt)

    def list_active(self) -> list[PaymentPlanTemplate]:
        stmt = (
            select(PaymentPlanTemplate)
            .options(selectinload(PaymentPlanTemplate.milestones))
            .where(PaymentPlanTemplate.is_active.is_(True))
            .order_by(
                PaymentPlanTemplate.is_default.desc(),
                PaymentPlanTemplate.id.asc(),
            )
        )
        return list(self.db.scalars(stmt).all())
