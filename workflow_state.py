from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def validate_outline(outline: dict[str, Any], expected_chapter_count: int) -> list[dict[str, Any]]:
    chapters = outline.get("chapters") if isinstance(outline, dict) else None
    if not isinstance(chapters, list) or len(chapters) != expected_chapter_count:
        actual_count = len(chapters) if isinstance(chapters, list) else 0
        raise ValueError(
            f"The architect returned {actual_count} chapters; "
            f"the requested count was {expected_chapter_count}."
        )
    return chapters


def qualification_needs_refinement(
    qualification: dict[str, Any], completed_refinements: int, max_refinements: int,
) -> bool:
    status = str(qualification.get("overall_status", "REVISE")).upper()
    return status != "PASS" and completed_refinements < max(0, max_refinements)


def has_prepared_chapter(state: dict[str, Any]) -> bool:
    index = int(state.get("next_chapter_index", 0))
    chapters = state.get("chapters", [])
    return (
        isinstance(chapters, list)
        and 0 <= index < len(chapters)
        and chapters[index].get("status") == "awaiting_author"
    )


def approve_chapter(state: dict[str, Any], chapter_index: int, finished_at: str | None = None) -> bool:
    """Approve only the current awaiting chapter; return whether the book is complete."""
    expected_index = int(state.get("next_chapter_index", 0))
    chapters = state.get("chapters", [])
    outline_chapters = state.get("outline", {}).get("chapters", [])
    if chapter_index != expected_index or not has_prepared_chapter(state):
        raise ValueError("Only the current chapter awaiting author review can be approved.")

    chapters[chapter_index]["status"] = "approved"
    state["next_chapter_index"] = chapter_index + 1
    book_complete = state["next_chapter_index"] >= len(outline_chapters)
    if book_complete:
        state["status"] = "completed"
        state["finished_at"] = finished_at or datetime.now(timezone.utc).isoformat()
    else:
        state["status"] = "chapter_approved"
    return book_complete
