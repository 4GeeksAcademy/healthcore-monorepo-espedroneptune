"""Common API response schemas."""

from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    """Machine-readable API error information."""

    code: str
    message: str
    details: dict[str, object] = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    """Consistent error envelope for application-level failures."""

    error: ErrorDetail


class PaginatedResponse(BaseModel):
    """Generic pagination envelope shape for future collection endpoints."""

    total: int
    page: int
    page_size: int
    data: list[object]