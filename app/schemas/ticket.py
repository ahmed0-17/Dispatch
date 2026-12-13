from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field
from app.schemas.common import ORMModel


class TicketCreate(BaseModel):
    workspace_id: UUID
    subject: str = Field(min_length=3, max_length=240)
    description: str = Field(min_length=3, max_length=20000)


class TicketUpdate(BaseModel):
    status: str | None = Field(default=None, pattern="^(open|in_progress|resolved|closed)$")
    subject: str | None = Field(default=None, min_length=3, max_length=240)
    description: str | None = Field(default=None, min_length=3, max_length=20000)


class TicketResponse(ORMModel):
    id: UUID
    workspace_id: UUID
    subject: str
    description: str
    status: str
    triage: dict | None
    created_at: datetime
    updated_at: datetime
