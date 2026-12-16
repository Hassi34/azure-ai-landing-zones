"""Infrastructure values for the release tools (ska ADR-0113).

The pipeline saves `terraform output -json` of infra/ as an artifact; the tools read the `release_settings`
output from it. A plain JSON object with the same keys also works (local runs, tests).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

REQUIRED_KEYS = (
    "environment",
    "foundry_project_endpoint",
    "foundry_project_name",
    "model_prefix",
    "search_name",
    "search_endpoint",
    "search_connection_name",
    "documents_storage_name",
    "documents_blob_endpoint",
    "documents_storage_id",
    "documents_containers",
    "ai_gateway_endpoint",
)


class SettingsError(ValueError):
    """Raised when the infrastructure outputs are missing or incomplete."""


def load_release_settings(path: str | Path, environment: str | None = None) -> dict[str, Any]:
    """Load release settings from `terraform output -json` (or a flat JSON object) and validate them."""
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise SettingsError(f"Infrastructure outputs not found: {path}") from exc

    if "release_settings" in raw:
        node = raw["release_settings"]
        settings = node.get("value", node) if isinstance(node, dict) else node
    else:
        settings = raw
    if not isinstance(settings, dict):
        raise SettingsError("release_settings is not an object.")

    missing = [k for k in REQUIRED_KEYS if settings.get(k) in (None, "", [])]
    if missing:
        raise SettingsError(f"release_settings lacks: {', '.join(missing)}")
    if environment is not None and settings["environment"] != environment:
        raise SettingsError(
            f"Outputs are for environment {settings['environment']!r}, not {environment!r} — wrong artifact?"
        )
    return settings
