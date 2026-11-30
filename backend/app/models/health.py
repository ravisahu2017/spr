from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Health check response schema."""

    status: str
    environment: str
    database: str
    storage_backend: str
    storage_ready: bool
