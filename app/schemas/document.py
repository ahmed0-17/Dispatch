from datetime import datetime
from uuid import UUID
from app.schemas.common import ORMModel


class DocumentResponse(ORMModel):
    id: UUID
    workspace_id: UUID
    filename: str
    content_type: str
    created_at: datetime
