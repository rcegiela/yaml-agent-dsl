"""YAML spec loading with simple import support."""

from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any

import yaml


class LoaderError(ValueError):
    """Raised when a YAML spec or import cannot be loaded."""


def load_spec(path: str | Path) -> dict[str, Any]:
    """Load a YAML spec and merge top-level imports.

    Imports are relative to the importing file and may contain partial specs,
    typically `schemas:` and `prompts:` sections.
    """
    root_path = Path(path).resolve()
    return _load_spec_recursive(root_path, seen=set())


def _load_spec_recursive(path: Path, seen: set[Path]) -> dict[str, Any]:
    if path in seen:
        raise LoaderError(f"Cyclic import detected for {path}")
    seen.add(path)

    with path.open("r", encoding="utf-8") as handle:
        loaded = yaml.safe_load(handle) or {}
    if not isinstance(loaded, dict):
        raise LoaderError(f"YAML root must be a map/object in {path}")

    merged: dict[str, Any] = {}
    imports = loaded.get("imports", [])
    if imports is None:
        imports = []
    if not isinstance(imports, list) or not all(isinstance(item, str) for item in imports):
        raise LoaderError(f"imports must be a list of file paths in {path}")

    for import_item in imports:
        import_path = (path.parent / import_item).resolve()
        imported = _load_spec_recursive(import_path, seen)
        merged = _merge_specs(merged, imported)

    local = dict(loaded)
    local.pop("imports", None)
    merged = _merge_specs(merged, local)
    seen.remove(path)
    return merged


def _merge_specs(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    result = deepcopy(base)
    for key, value in override.items():
        if key in {"schemas", "prompts", "tools", "agents", "flows", "state", "runtime"}:
            if not isinstance(value, dict):
                result[key] = deepcopy(value)
                continue
            existing = result.get(key, {})
            if not isinstance(existing, dict):
                existing = {}
            result[key] = _deep_merge(existing, value)
        else:
            result[key] = deepcopy(value)
    return result


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    result = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = deepcopy(value)
    return result
