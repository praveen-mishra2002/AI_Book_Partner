from __future__ import annotations

import json
import re
from io import BytesIO
from pathlib import Path
from typing import Any

from docx import Document

MAX_CHAPTER_MASTER_BYTES = 2_000_000


def parse_chapter_master(raw: bytes, filename: str = "chapter_master.docx") -> dict[str, Any]:
    """Read chapter metadata from a DOCX table with a labeled header row."""
    if Path(filename).suffix.lower() != ".docx":
        raise ValueError("Chapter master must be uploaded as a Word .docx document.")
    if len(raw) > MAX_CHAPTER_MASTER_BYTES:
        raise ValueError(f"{filename} is larger than the 2 MB chapter master limit.")
    try:
        document = Document(BytesIO(raw))
    except Exception as exc:
        raise ValueError("The chapter master is not a readable Word document.") from exc

    chapters: list[dict[str, Any]] = []
    for table in document.tables:
        if not table.rows:
            continue
        headers = [cell.text.strip().casefold() for cell in table.rows[0].cells]
        columns = {
            "number": next((i for i, value in enumerate(headers) if value in {"chapter number", "number", "chapter no."}), None),
            "name": next((i for i, value in enumerate(headers) if value in {"chapter name", "name of chapter", "name", "title"}), None),
            "intent": next((i for i, value in enumerate(headers) if value == "intent"), None),
            "concept": next((i for i, value in enumerate(headers) if value in {"concept", "concept of chapter"}), None),
        }
        if any(index is None for index in columns.values()):
            continue
        for row in table.rows[1:]:
            cells = [cell.text.strip() for cell in row.cells]
            if all(index < len(cells) for index in columns.values()):
                chapters.append({key: cells[index] for key, index in columns.items()})

    if not chapters:
        current: dict[str, str] | None = None
        for paragraph in document.paragraphs:
            text = paragraph.text.strip()
            match = re.match(r"^chapter\s+(\d+)\s*[:.\-–]\s*(.+)$", text, re.IGNORECASE)
            if match:
                if current:
                    chapters.append(current)
                current = {"number": match.group(1), "name": match.group(2), "intent": "", "concept": ""}
            elif current:
                field = re.match(r"^(intent|concept)\s*:\s*(.*)$", text, re.IGNORECASE)
                if field:
                    current[field.group(1).lower()] = field.group(2).strip()
        if current:
            chapters.append(current)

    normalized = []
    for item in chapters:
        try:
            number = int(str(item["number"]).strip())
        except (TypeError, ValueError):
            raise ValueError(f"Invalid chapter number: {item.get('number', '')!r}.")
        normalized.append({
            "number": number, "name": str(item.get("name", "")).strip(),
            "intent": str(item.get("intent", "")).strip(),
            "concept": str(item.get("concept", "")).strip(),
        })
    if not normalized:
        raise ValueError("No chapter rows found. Include chapter number, chapter name, intent, and concept.")
    numbers = [item["number"] for item in normalized]
    if numbers != list(range(1, len(numbers) + 1)):
        raise ValueError("Chapter numbers must be unique, in order, and start at 1.")
    for item in normalized:
        missing = [key for key in ("name", "intent", "concept") if not item[key]]
        if missing:
            raise ValueError(f"Chapter {item['number']} is missing: {', '.join(missing)}.")
    return {"filename": Path(filename).name, "chapters": normalized}


def save_chapter_master(workspace: Path, filename: str, raw: bytes) -> dict[str, Any]:
    """Persist the original DOCX and parsed chapter master for app-wide reuse."""
    master = parse_chapter_master(raw, filename)
    workspace.mkdir(parents=True, exist_ok=True)
    docx_path, json_path = workspace / "chapter_master.docx", workspace / "chapter_master.json"
    docx_tmp, json_tmp = workspace / "chapter_master.docx.tmp", workspace / "chapter_master.json.tmp"
    docx_tmp.write_bytes(raw)
    json_tmp.write_text(json.dumps(master, ensure_ascii=False, indent=2), encoding="utf-8")
    docx_tmp.replace(docx_path)
    json_tmp.replace(json_path)
    return master


def load_chapter_master(workspace: Path) -> dict[str, Any] | None:
    path = workspace / "chapter_master.json"
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data.get("chapters"), list) or not data["chapters"]:
        raise ValueError("The saved chapter master is empty or malformed. Upload it again.")
    return data
