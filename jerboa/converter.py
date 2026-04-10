"""Core format conversion logic for jerboa."""

from __future__ import annotations

import csv
import io
import json
import sys
from typing import Any, Iterator

import yaml

try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib  # type: ignore[no-redef]

import tomli_w

FORMATS = ("csv", "tsv", "json", "ndjson", "yaml", "toml")

EXTENSION_MAP: dict[str, str] = {
    ".csv": "csv",
    ".tsv": "tsv",
    ".json": "json",
    ".ndjson": "ndjson",
    ".jsonl": "ndjson",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".toml": "toml",
}


def detect_format_from_extension(filename: str) -> str | None:
    """Detect format from file extension."""
    import os

    _, ext = os.path.splitext(filename)
    return EXTENSION_MAP.get(ext.lower())


def detect_format_from_content(content: str) -> str:
    """Best-effort format detection from content."""
    stripped = content.lstrip()
    lines = stripped.splitlines()

    # NDJSON: multiple lines each starting with {
    if len(lines) > 1 and all(l.lstrip().startswith("{") for l in lines[:5] if l.strip()):
        return "ndjson"

    # JSON: starts with { or [ (but [word] is TOML section)
    if stripped.startswith("{"):
        return "json"
    if stripped.startswith("[") and not _looks_like_toml(stripped):
        return "json"

    # TOML: key = value at top level
    if _looks_like_toml(stripped):
        return "toml"

    # YAML: contains --- or key: value patterns
    if stripped.startswith("---") or _looks_like_yaml(stripped):
        return "yaml"

    # CSV/TSV heuristic
    if "\t" in (lines[0] if lines else ""):
        return "tsv"

    return "csv"


def _looks_like_toml(text: str) -> bool:
    """Check if text looks like TOML."""
    import re

    for line in text.splitlines()[:10]:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        # TOML section headers look like [word] not [{ (JSON)
        if re.match(r"\[[\w\-\".]+\]", line):
            return True
        if "=" in line and not line.startswith("-"):
            return True
        break
    return False


def _looks_like_yaml(text: str) -> bool:
    """Check if text looks like YAML (key: value)."""
    for line in text.splitlines()[:10]:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if ": " in line or line.endswith(":"):
            return True
        if line.startswith("- "):
            return True
        break
    return False


# --- Readers ---


def read_csv(content: str) -> list[dict[str, Any]]:
    """Read CSV content into list of dicts."""
    reader = csv.DictReader(io.StringIO(content))
    return list(reader)


def read_tsv(content: str) -> list[dict[str, Any]]:
    """Read TSV content into list of dicts."""
    reader = csv.DictReader(io.StringIO(content), delimiter="\t")
    return list(reader)


def read_json(content: str) -> Any:
    """Read JSON content."""
    return json.loads(content)


def read_ndjson(content: str) -> list[dict[str, Any]]:
    """Read NDJSON content into list of dicts."""
    return [json.loads(line) for line in content.splitlines() if line.strip()]


def read_ndjson_streaming(stream: io.TextIOBase) -> Iterator[dict[str, Any]]:
    """Stream NDJSON line by line without loading all into memory."""
    for line in stream:
        line = line.strip()
        if line:
            yield json.loads(line)


def read_yaml(content: str) -> Any:
    """Read YAML content."""
    return yaml.safe_load(content)


def read_toml(content: str) -> dict[str, Any]:
    """Read TOML content."""
    return tomllib.loads(content)


READERS: dict[str, Any] = {
    "csv": read_csv,
    "tsv": read_tsv,
    "json": read_json,
    "ndjson": read_ndjson,
    "yaml": read_yaml,
    "toml": read_toml,
}


# --- Writers ---


def write_csv(data: Any) -> str:
    """Write data as CSV."""
    records = _ensure_records(data)
    if not records:
        return ""
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=list(records[0].keys()))
    writer.writeheader()
    writer.writerows(records)
    return output.getvalue()


def write_tsv(data: Any) -> str:
    """Write data as TSV."""
    records = _ensure_records(data)
    if not records:
        return ""
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=list(records[0].keys()), delimiter="\t")
    writer.writeheader()
    writer.writerows(records)
    return output.getvalue()


def write_json(data: Any) -> str:
    """Write data as JSON."""
    return json.dumps(data, indent=2, default=str) + "\n"


def write_ndjson(data: Any) -> str:
    """Write data as NDJSON."""
    records = _ensure_records(data)
    return "".join(json.dumps(r, default=str) + "\n" for r in records)


def write_ndjson_streaming(records: Iterator[dict[str, Any]], stream: io.TextIOBase) -> None:
    """Stream write NDJSON line by line."""
    for record in records:
        stream.write(json.dumps(record, default=str) + "\n")


def write_yaml(data: Any) -> str:
    """Write data as YAML."""
    return yaml.dump(data, default_flow_style=False, allow_unicode=True, sort_keys=False)


def write_toml(data: Any) -> str:
    """Write data as TOML."""
    if isinstance(data, list):
        data = {"items": data}
    if not isinstance(data, dict):
        raise ValueError("TOML output requires a mapping (dict) at the top level")
    return tomli_w.dumps(data)


WRITERS: dict[str, Any] = {
    "csv": write_csv,
    "tsv": write_tsv,
    "json": write_json,
    "ndjson": write_ndjson,
    "yaml": write_yaml,
    "toml": write_toml,
}


# --- Helpers ---


def _ensure_records(data: Any) -> list[dict[str, Any]]:
    """Ensure data is a list of flat dicts for tabular formats."""
    if isinstance(data, dict):
        # Single record or nested dict — try to make it a list
        if all(isinstance(v, dict) for v in data.values()):
            # Dict of dicts — flatten to list with key as id
            return [{"_key": k, **v} for k, v in data.items()]
        return [_flatten_dict(data)]
    if isinstance(data, list):
        result = []
        for item in data:
            if isinstance(item, dict):
                result.append(_flatten_dict(item))
            else:
                result.append({"value": item})
        return result
    return [{"value": data}]


def _flatten_dict(d: dict[str, Any], prefix: str = "") -> dict[str, Any]:
    """Flatten nested dict into dot-notation keys for tabular output."""
    items: dict[str, Any] = {}
    for k, v in d.items():
        key = f"{prefix}{k}" if not prefix else f"{prefix}.{k}"
        if isinstance(v, dict):
            items.update(_flatten_dict(v, key))
        elif isinstance(v, list):
            items[key] = json.dumps(v)
        else:
            items[key] = v
    return items


def convert(content: str, from_format: str, to_format: str) -> str:
    """Convert content from one format to another."""
    if from_format not in READERS:
        raise ValueError(f"Unsupported input format: {from_format}")
    if to_format not in WRITERS:
        raise ValueError(f"Unsupported output format: {to_format}")

    data = READERS[from_format](content)
    return WRITERS[to_format](data)
