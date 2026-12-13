from pydantic import BaseModel, Field


class TicketTriageResult(BaseModel):
    intent: str = Field(description="Short customer request category")
    urgency: str = Field(pattern="^(low|medium|high|critical)$")
    sentiment: str = Field(pattern="^(positive|neutral|negative)$")
    entities: dict[str, str | int | float | bool | None] = Field(default_factory=dict)
    rationale: str = Field(max_length=500)
