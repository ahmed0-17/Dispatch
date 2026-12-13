from uuid import UUID
from pydantic import BaseModel, Field
from app.schemas.common import ORMModel


class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    description: str | None = None


class WorkspaceResponse(ORMModel):
    id: UUID
    name: str
    description: str | None
