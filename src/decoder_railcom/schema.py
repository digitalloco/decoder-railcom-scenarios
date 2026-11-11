"""A JSON Schema validator for the subset schema/scenario.schema.json uses.

Standard library only, so the schema file stays the one definition of
the format without a third-party validator. Supported keywords: type,
required, properties, additionalProperties (false), enum, const,
pattern, minLength, minimum, maximum, minItems, minProperties, items,
oneOf and local $ref. Any other keyword in the schema is an error, so
the schema cannot silently ask for a check this code does not make.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

SCHEMA_PATH = Path(__file__).resolve().parents[2] / "schema" / "scenario.schema.json"

_KNOWN = {
    "$schema", "$id", "$defs", "$ref", "title", "description", "type", "required",
    "properties", "additionalProperties", "enum", "const", "pattern", "minLength",
    "minimum", "maximum", "minItems", "minProperties", "items", "oneOf",
}  # fmt: skip


def _type_ok(value: Any, name: str) -> bool:
    match name:
        case "object":
            return isinstance(value, dict)
        case "array":
            return isinstance(value, list)
        case "string":
            return isinstance(value, str)
        case "boolean":
            return isinstance(value, bool)
        case "integer":
            return isinstance(value, int) and not isinstance(value, bool)
    raise ValueError(f"schema type {name!r} not supported")


class Validator:
    def __init__(self, schema: dict[str, Any]) -> None:
        self.root = schema

    def errors(self, value: Any) -> list[str]:
        out: list[str] = []
        self._check(value, self.root, "$", out)
        return out

    def _resolve(self, ref: str) -> dict[str, Any]:
        if not ref.startswith("#/"):
            raise ValueError(f"only local $ref supported, got {ref!r}")
        node: Any = self.root
        for part in ref[2:].split("/"):
            node = node[part]
        assert isinstance(node, dict)
        return node

    def _check(self, v: Any, s: dict[str, Any], at: str, out: list[str]) -> None:
        unknown = set(s) - _KNOWN
        if unknown:
            raise ValueError(f"schema keyword(s) not supported: {sorted(unknown)}")
        if "$ref" in s:
            self._check(v, self._resolve(s["$ref"]), at, out)
            return
        if "type" in s and not _type_ok(v, s["type"]):
            out.append(f"{at}: expected {s['type']}")
            return
        if "const" in s and v != s["const"]:
            out.append(f"{at}: expected {s['const']!r}")
        if "enum" in s and v not in s["enum"]:
            out.append(f"{at}: {v!r} not one of {s['enum']}")
        if "oneOf" in s:
            passing = [sub for sub in s["oneOf"] if not self._sub_errors(v, sub, at)]
            if len(passing) != 1:
                out.append(f"{at}: matches {len(passing)} of the oneOf choices, not 1")
        if isinstance(v, str):
            if "minLength" in s and len(v) < s["minLength"]:
                out.append(f"{at}: shorter than {s['minLength']}")
            if "pattern" in s and re.search(s["pattern"], v) is None:
                out.append(f"{at}: {v!r} does not match {s['pattern']}")
        if isinstance(v, int) and not isinstance(v, bool):
            if "minimum" in s and v < s["minimum"]:
                out.append(f"{at}: below {s['minimum']}")
            if "maximum" in s and v > s["maximum"]:
                out.append(f"{at}: above {s['maximum']}")
        if isinstance(v, list):
            if "minItems" in s and len(v) < s["minItems"]:
                out.append(f"{at}: fewer than {s['minItems']} items")
            if "items" in s:
                for i, item in enumerate(v):
                    self._check(item, s["items"], f"{at}[{i}]", out)
        if isinstance(v, dict):
            if "minProperties" in s and len(v) < s["minProperties"]:
                out.append(f"{at}: fewer than {s['minProperties']} properties")
            out.extend(
                f"{at}: missing {key!r}"
                for key in s.get("required", [])
                if key not in v
            )
            props: dict[str, Any] = s.get("properties", {})
            for key, item in v.items():
                if key in props:
                    self._check(item, props[key], f"{at}.{key}", out)
                elif s.get("additionalProperties") is False:
                    out.append(f"{at}: unexpected property {key!r}")

    def _sub_errors(self, v: Any, s: dict[str, Any], at: str) -> list[str]:
        out: list[str] = []
        self._check(v, s, at, out)
        return out


def load_validator(path: Path = SCHEMA_PATH) -> Validator:
    schema = json.loads(path.read_text())
    assert isinstance(schema, dict)
    return Validator(schema)
