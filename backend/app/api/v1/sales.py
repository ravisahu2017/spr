from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models.user import User
from app.db.session import get_db
from app.models.sales import (
    AssignUnitPaymentScheduleRequest,
    CostSheetCreateRequest,
    CostSheetResponse,
    PaymentPlanTemplateCreateRequest,
    PaymentPlanTemplateResponse,
    UnitPaymentScheduleItemResponse,
    UnitSalesDetailResponse,
)
from app.services.sales_service import (
    SalesService,
    to_cost_sheet_response,
    to_payment_plan_template_response,
    to_schedule_item_response,
)

router = APIRouter(prefix="/sales", tags=["sales"])


@router.get("/units/{unit_id}", response_model=UnitSalesDetailResponse)
def get_unit_sales_detail(
    unit_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UnitSalesDetailResponse:
    """Fetch saved Cost Sheets and active Payment Schedule for a unit."""
    return SalesService(db).get_unit_sales_detail(unit_id, current_user)


@router.post(
    "/units/{unit_id}/cost-sheets",
    response_model=CostSheetResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_unit_cost_sheet(
    unit_id: int,
    payload: CostSheetCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CostSheetResponse:
    """Calculate and save an itemized unit Cost Sheet quotation."""
    sheet = SalesService(db).create_cost_sheet(unit_id, payload, current_user)
    return to_cost_sheet_response(sheet)


@router.get("/cost-sheets/{cost_sheet_id}/pdf")
def download_cost_sheet_pdf(
    cost_sheet_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Download a branded SPR Infra Homes PDF quotation for a saved Cost Sheet."""
    sheet, pdf_bytes = SalesService(db).render_cost_sheet_pdf(
        cost_sheet_id, current_user
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="CostSheet-{sheet.quote_number}.pdf"',
        },
    )


@router.get("/payment-plans", response_model=list[PaymentPlanTemplateResponse])
def list_payment_plan_templates(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PaymentPlanTemplateResponse]:
    """List active CLP and Time-Linked payment plan templates."""
    templates = SalesService(db).list_payment_plan_templates(current_user)
    return [to_payment_plan_template_response(t) for t in templates]


@router.post(
    "/payment-plans",
    response_model=PaymentPlanTemplateResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_payment_plan_template(
    payload: PaymentPlanTemplateCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaymentPlanTemplateResponse:
    """Create a custom CLP or Time-Linked payment plan template summing to 100%."""
    tpl = SalesService(db).create_payment_plan_template(payload, current_user)
    return to_payment_plan_template_response(tpl)


@router.delete(
    "/payment-plans/{template_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_payment_plan_template(
    template_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Delete or archive a custom payment plan template."""
    SalesService(db).delete_payment_plan_template(template_id, current_user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/units/{unit_id}/payment-schedule",
    response_model=list[UnitPaymentScheduleItemResponse],
    status_code=status.HTTP_201_CREATED,
)
def assign_unit_payment_schedule(
    unit_id: int,
    payload: AssignUnitPaymentScheduleRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[UnitPaymentScheduleItemResponse]:
    """Assign a PaymentPlanTemplate to a Unit bound to a saved Cost Sheet."""
    items = SalesService(db).assign_payment_schedule(unit_id, payload, current_user)
    return [to_schedule_item_response(item) for item in items]
