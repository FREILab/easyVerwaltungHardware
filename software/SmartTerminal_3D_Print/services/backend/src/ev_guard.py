"""Guardrail für alle Aufrufe gegen easyVerwaltung.

Solange EASYVERWALTUNG_READONLY aktiv ist (Default: true), dürfen nur lesende
Endpunkte die Instanz erreichen. Alles andere (charge, authorize, cancel,
machine/power, ...) wird lokal abgefangen, geloggt und als Dry-Run beantwortet.
Erst EASYVERWALTUNG_READONLY=false erlaubt schreibende Aufrufe.
"""

from __future__ import annotations

import logging
import os
from typing import Any

logger = logging.getLogger("st3d.ev_guard")

READONLY_ALLOWED_PATHS: frozenset[str] = frozenset(
    {
        "/api/service/health",
        "/api/service/metadata",
    }
)


def readonly_enabled() -> bool:
    raw = os.getenv("EASYVERWALTUNG_READONLY", "").strip().lower()
    if not raw:
        return True
    return raw not in {"0", "false", "no", "off"}


def is_allowed(path: str) -> bool:
    if not readonly_enabled():
        return True
    return path.split("?", 1)[0].rstrip("/") in READONLY_ALLOWED_PATHS


def block(method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    """Log a blocked write call and return a dry-run marker (payload keys only, no values)."""
    keys = sorted((payload or {}).keys())
    logger.warning(
        "EASYVERWALTUNG_READONLY: %s %s blockiert (Dry-Run, payload keys=%s)", method, path, keys
    )
    return {"dryRun": True, "blocked": True, "method": method, "path": path}
