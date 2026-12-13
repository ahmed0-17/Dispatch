import csv
import io
import json
from pathlib import Path
from typing import Any
from app.domain.exceptions import DocumentParsingError

ALLOWED_EXTENSIONS = {".csv", ".json"}


def parse_document(filename: str, content: bytes) -> dict[str, Any]:
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise DocumentParsingError("Only CSV and JSON files are supported")
    try:
        text = content.decode("utf-8-sig")
        if suffix == ".json":
            parsed = json.loads(text)
            if not isinstance(parsed, (dict, list)):
                raise DocumentParsingError("JSON root must be an object or array")
            return {"format": "json", "content": parsed}
        rows = list(csv.DictReader(io.StringIO(text)))
        return {"format": "csv", "content": rows}
    except (UnicodeDecodeError, json.JSONDecodeError, csv.Error) as exc:
        raise DocumentParsingError("Unable to parse document; expected valid UTF-8 CSV/JSON") from exc
