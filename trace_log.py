from __future__ import annotations

import contextvars
import json
import logging
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4


logger = logging.getLogger(__name__)
_CONTEXT: contextvars.ContextVar[dict[str, str] | None] = contextvars.ContextVar(
    "book_partner_trace_context", default=None,
)
_WRITE_LOCK = threading.Lock()
_SECRET_KEYS = {"api_key", "openai_api_key", "authorization", "password", "secret", "access_token", "refresh_token"}


def set_trace_context(project_dir: Path, project_id: str | None = None) -> None:
    """Set the JSONL trace destination for the current Streamlit execution context."""
    resolved = Path(project_dir).resolve()
    _CONTEXT.set({"project_dir": str(resolved), "project_id": project_id or resolved.name})


def _json_value(value: Any) -> Any:
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, (set, tuple)):
        return list(value)
    if hasattr(value, "model_dump"):
        try:
            return value.model_dump(mode="json")
        except TypeError:
            return value.model_dump()
    if hasattr(value, "dict"):
        return value.dict()
    return str(value)


def _safe(value: Any, key: str | None = None) -> Any:
    if key and key.lower() in _SECRET_KEYS:
        return "[REDACTED]"
    if isinstance(value, dict):
        return {str(k): _safe(v, str(k)) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_safe(item) for item in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return _json_value(value)


def log_trace(event: str, **details: Any) -> None:
    """Append one structured event; tracing failures never interrupt authoring."""
    context = _CONTEXT.get()
    if context is None:
        return
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": event,
        "project_id": context["project_id"],
        "details": _safe(details),
    }
    path = Path(context["project_dir"]) / "workflow_trace.jsonl"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(record, ensure_ascii=False, default=_json_value, separators=(",", ":"))
        with _WRITE_LOCK, path.open("a", encoding="utf-8") as trace_file:
            trace_file.write(line + "\n")
    except OSError:
        logger.exception("Could not append workflow trace event %s", event)
