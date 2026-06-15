from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError


class SchemaValidationError(ValueError):
    """Raised when a payload does not match a canonical schema."""


SCHEMA_ROOT = Path(__file__).resolve().parents[3] / "schemas" / "v0.1"


@lru_cache(maxsize=None)
def load_schema(name: str) -> dict[str, Any]:
    schema_path = SCHEMA_ROOT / f"{name}.schema.json"
    with schema_path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def validate_schema(name: str, payload: dict[str, Any]) -> None:
    schema = load_schema(name)
    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(payload), key=lambda error: error.path)
    if errors:
        raise SchemaValidationError(_format_error(errors[0]))


def _format_error(error: ValidationError) -> str:
    path = ".".join(str(part) for part in error.absolute_path) or "<root>"
    return f"{path}: {error.message}"
