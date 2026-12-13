from uuid import UUID
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user
from app.api.v1.workspaces import get_owned_workspace
from app.core.config import settings
from app.core.database import get_db
from app.domain.exceptions import DocumentParsingError
from app.models import AuditLog, Document, User
from app.schemas.document import DocumentResponse
from app.utils.document_loader import parse_document

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(workspace_id: UUID = Form(...), file: UploadFile = File(...),
                          db: AsyncSession = Depends(get_db),
                          user: User = Depends(get_current_user)):
    await get_owned_workspace(workspace_id, user, db)
    content = await file.read(settings.MAX_UPLOAD_BYTES + 1)
    if len(content) > settings.MAX_UPLOAD_BYTES:
        raise HTTPException(413, "File exceeds the upload size limit")
    try:
        parsed = parse_document(file.filename or "upload", content)
    except DocumentParsingError as exc:
        raise HTTPException(422, str(exc)) from exc
    document = Document(
        organization_id=user.organization_id, workspace_id=workspace_id,
        filename=file.filename or "upload", content_type=file.content_type or "application/octet-stream",
        parsed_content=parsed, uploaded_by=user.id,
    )
    db.add(document)
    await db.flush()
    db.add(AuditLog(organization_id=user.organization_id, actor_user_id=user.id,
                    action="document.uploaded", resource_type="document",
                    resource_id=str(document.id), details={"filename": document.filename}))
    await db.commit()
    await db.refresh(document)
    return document


@router.get("", response_model=list[DocumentResponse])
async def list_documents(workspace_id: UUID, db: AsyncSession = Depends(get_db),
                         user: User = Depends(get_current_user)):
    await get_owned_workspace(workspace_id, user, db)
    result = await db.scalars(select(Document).where(
        Document.workspace_id == workspace_id,
        Document.organization_id == user.organization_id,
    ).order_by(Document.created_at.desc()))
    return list(result.all())
