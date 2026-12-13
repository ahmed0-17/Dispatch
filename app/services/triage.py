import json
import logging
from groq import APIConnectionError, APIStatusError, APITimeoutError
from pydantic import ValidationError
from app.domain.exceptions import ProviderError, ProviderTimeoutError, ProviderRateLimitError
from app.schemas.triage import TicketTriageResult

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You classify incoming B2B customer support tickets.
Return only JSON matching the requested schema. Do not invent facts.
Extract intent, urgency (low/medium/high/critical), sentiment (positive/neutral/negative),
entities (only explicitly present facts), and a brief rationale."""


async def classify_ticket(client, model: str, subject: str, description: str) -> TicketTriageResult:
    if client is None:
        raise ProviderError("LLM provider is not configured")
    try:
        response = await client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Subject: {subject}\nMessage: {description}"},
            ],
            temperature=0,
            response_format={"type": "json_object"},
        )
        content = response.choices[0].message.content
        if not content:
            raise ProviderError("LLM returned an empty response")
        return TicketTriageResult.model_validate(json.loads(content))
    except APITimeoutError as exc:
        raise ProviderTimeoutError("LLM provider timed out") from exc
    except APIStatusError as exc:
        if exc.status_code == 429:
            raise ProviderRateLimitError("LLM provider rate limit reached") from exc
        raise ProviderError(f"LLM provider returned HTTP {exc.status_code}") from exc
    except (APIConnectionError, json.JSONDecodeError, ValidationError) as exc:
        logger.exception("ticket_triage_failed")
        raise ProviderError("Unable to obtain a valid structured triage response") from exc
