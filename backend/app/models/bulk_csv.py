from pydantic import BaseModel, Field


class BulkCsvRowError(BaseModel):
    """Single row failure encountered during bulk CSV upload."""

    row_number: int
    identifier: str
    reason: str


class BulkCsvImportResponse(BaseModel):
    """Structured summary returned after processing a bulk CSV upload."""

    created_count: int = 0
    updated_count: int = 0
    skipped_count: int = 0
    errors: list[BulkCsvRowError] = Field(default_factory=list)
