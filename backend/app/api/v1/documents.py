from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models.user import User
from app.db.session import get_db
from app.models.document import (
    GeneratedDocumentResponse,
    LegalDocumentGenerateRequest,
    ProjectDocumentCenterResponse,
)
from app.services.document_service import (
    DocumentService,
    to_generated_document_response,
)
from app.services.storage_service import StorageService, get_storage_service

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("/projects/{project_id}", response_model=ProjectDocumentCenterResponse)
def get_project_document_center(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProjectDocumentCenterResponse:
    """List unit readiness and generated legal document audit register."""
    return DocumentService(db).get_project_document_center(project_id, current_user)


@router.post(
    "/projects/{project_id}/generate",
    response_model=GeneratedDocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
def generate_legal_document(
    project_id: int,
    payload: LegalDocumentGenerateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: StorageService = Depends(get_storage_service),
) -> GeneratedDocumentResponse:
    """Validate prerequisites and generate both .docx and .pdf legal documents."""
    doc = DocumentService(db).generate_document(
        project_id, payload, current_user, storage
    )
    return to_generated_document_response(doc)


@router.get("/{doc_id}/docx")
def download_legal_docx(
    doc_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: StorageService = Depends(get_storage_service),
) -> Response:
    """Download editable .docx version of a generated legal document."""
    doc, content = DocumentService(db).get_document_file(
        doc_id, "docx", current_user, storage
    )
    return Response(
        content=content,
        media_type=(
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        ),
        headers={
            "Content-Disposition": (
                f'attachment; filename="{doc.document_number}-{doc.document_type}-v{doc.version}.docx"'
            ),
        },
    )


@router.get("/{doc_id}/pdf")
def download_legal_pdf(
    doc_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: StorageService = Depends(get_storage_service),
) -> Response:
    """Download print-ready .pdf version of a generated legal document."""
    doc, content = DocumentService(db).get_document_file(
        doc_id, "pdf", current_user, storage
    )
    return Response(
        content=content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{doc.document_number}-{doc.document_type}-v{doc.version}.pdf"'
            ),
        },
    )
