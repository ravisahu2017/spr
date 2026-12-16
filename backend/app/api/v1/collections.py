from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models.user import User
from app.db.session import get_db
from app.models.collection import (
    BuyerKycResponse,
    BuyerKycUpsertRequest,
    BuyerPaymentCreateRequest,
    BuyerPaymentResponse,
    DemandTriggerSummaryResponse,
    ProjectCollectionBoardResponse,
)
from app.services.collection_service import (
    CollectionService,
    to_buyer_payment_response,
    to_buyer_response,
)

router = APIRouter(prefix="/collections", tags=["collections"])


@router.get("/projects/{project_id}", response_model=ProjectCollectionBoardResponse)
def get_project_collections_board(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectCollectionBoardResponse:
    """Fetch Buyer Collection Ledger, Demand Letters, KYC profiles, and Receipts."""
    return CollectionService(db).get_project_collections_board(
        project_id, current_user
    )


@router.post(
    "/projects/{project_id}/buyers",
    response_model=BuyerKycResponse,
    status_code=status.HTTP_200_OK,
)
def upsert_buyer_kyc(
    project_id: int,
    payload: BuyerKycUpsertRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BuyerKycResponse:
    """Create or update Buyer & co-applicant KYC linked to a unit."""
    buyer = CollectionService(db).upsert_buyer_kyc(project_id, payload, current_user)
    return to_buyer_response(buyer)


@router.post(
    "/projects/{project_id}/run-demand-trigger",
    response_model=DemandTriggerSummaryResponse,
)
def run_project_demand_trigger(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DemandTriggerSummaryResponse:
    """Sync verified Sprint 1 milestones & due Time-Linked schedules into Demand Letters."""
    return CollectionService(db).run_project_demand_check(project_id, current_user)


@router.get("/demand-letters/{demand_id}/pdf")
def download_demand_letter_pdf(
    demand_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Download a branded SPR Infra Homes Payment Demand Letter PDF."""
    demand, pdf_bytes = CollectionService(db).render_demand_letter_pdf(
        demand_id, current_user
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="DemandLetter-{demand.demand_number}.pdf"',
        },
    )


@router.post(
    "/projects/{project_id}/payments",
    response_model=BuyerPaymentResponse,
    status_code=status.HTTP_201_CREATED,
)
def record_buyer_payment(
    project_id: int,
    payload: BuyerPaymentCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BuyerPaymentResponse:
    """Record a split-mode buyer payment and issue a sequential receipt number."""
    payment = CollectionService(db).record_payment(project_id, payload, current_user)
    return to_buyer_payment_response(payment)


@router.get("/payments/{payment_id}/receipt.pdf")
def download_payment_receipt_pdf(
    payment_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Download a branded SPR Infra Homes sequential Payment Receipt PDF."""
    payment, pdf_bytes = CollectionService(db).render_payment_receipt_pdf(
        payment_id, current_user
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="Receipt-{payment.receipt_number}.pdf"',
        },
    )
