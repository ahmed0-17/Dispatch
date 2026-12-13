from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID


@dataclass(frozen=True, slots=True)
class TicketTriage:
    intent: str
    urgency: str
    sentiment: str
    entities: dict[str, Any] = field(default_factory=dict)
    rationale: str = ""


@dataclass(frozen=True, slots=True)
class BatchResult:
    succeeded: int
    failed: int
    results: list[Any]
    errors: list[str]


@dataclass(frozen=True, slots=True)
class TenantContext:
    organization_id: UUID
    user_id: UUID
    role: str
    workspace_ids: tuple[UUID, ...] = ()
