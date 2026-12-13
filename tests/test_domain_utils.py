import pytest
from app.domain.decorators import retry
from app.utils.batch import process_batch
from app.utils.document_loader import parse_document
from app.domain.exceptions import DocumentParsingError


def test_parse_json():
    result = parse_document("records.json", b'{"ok": true}')
    assert result == {"format": "json", "content": {"ok": True}}


def test_parse_csv():
    result = parse_document("records.csv", b"name,team\\nAda,Engineering\\n")
    assert result["content"][0]["name"] == "Ada"


def test_reject_unsupported_document():
    with pytest.raises(DocumentParsingError):
        parse_document("script.exe", b"no")


@pytest.mark.asyncio
async def test_batch_collects_success_and_failure():
    async def processor(value):
        if value == 2:
            raise ValueError("bad item")
        return value * 2
    result = await process_batch([1, 2, 3], processor, concurrency=2)
    assert result.succeeded == 2
    assert result.failed == 1
    assert result.results == [2, 6]


def test_retry_decorator_retries():
    attempts = {"count": 0}
    @retry(attempts=3, delay_seconds=0, exceptions=(ValueError,))
    def unstable():
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise ValueError("retry")
        return "ok"
    assert unstable() == "ok"
    assert attempts["count"] == 3
