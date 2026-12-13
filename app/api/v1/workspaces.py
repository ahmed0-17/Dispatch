from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.models import User, Workspace
from app.schemas.workspace import WorkspaceCreate, WorkspaceResponse

router = APIRouter(prefix="/workspaces", tags=["Workspaces"])


@router.post("", response_model=WorkspaceResponse, status_code=status.HTTP_201_CREATED)
async def create_workspace(payload: WorkspaceCreate, db: AsyncSession = Depends(get_db),
                           user: User = Depends(require_roles("admin", "manager"))):
    workspace = Workspace(organization_id=user.organization_id, **payload.model_dump())
    db.add(workspace)
    await db.commit()
    await db.refresh(workspace)
    return workspace


@router.get("", response_model=list[WorkspaceResponse])
async def list_workspaces(db: AsyncSession = Depends(get_db),
                          user: User = Depends(get_current_user)):
    result = await db.scalars(select(Workspace).where(
        Workspace.organization_id == user.organization_id
    ).order_by(Workspace.created_at.desc()))
    return list(result.all())


async def get_owned_workspace(workspace_id, user: User, db: AsyncSession) -> Workspace:
    workspace = await db.scalar(select(Workspace).where(
        Workspace.id == workspace_id,
        Workspace.organization_id == user.organization_id,
    ))
    if workspace is None:
        raise HTTPException(404, "Workspace not found")
    return workspace
