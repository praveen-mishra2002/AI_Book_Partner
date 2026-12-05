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
    chapters = state.get("chapters", [])
    return isinstance(chapters, list) and any(
        isinstance(chapter, dict) and chapter.get("status") == "awaiting_author"
        for chapter in chapters
    )


def approve_chapter(state: dict[str, Any], chapter_index: int, finished_at: str | None = None) -> bool:
    """Approve an awaiting chapter; return whether every planned chapter is approved."""
    chapters = state.get("chapters", [])
    outline_chapters = state.get("outline", {}).get("chapters", [])
    chapter = next(
        (item for position, item in enumerate(chapters)
         if isinstance(item, dict) and item.get("chapter_index", position) == chapter_index),
        None,
    )
    if chapter is None or chapter.get("status") != "awaiting_author":
        raise ValueError("Only the current chapter awaiting author review can be approved.")

    chapter["status"] = "approved"
    approved_indices = {
        int(item.get("chapter_index", position)) for position, item in enumerate(chapters)
        if isinstance(item, dict) and item.get("status") == "approved"
    }
    next_index = next((i for i in range(len(outline_chapters)) if i not in approved_indices), len(outline_chapters))
    state["next_chapter_index"] = next_index
    book_complete = next_index >= len(outline_chapters)
    if book_complete:
        state["status"] = "completed"
        state["finished_at"] = finished_at or datetime.now(timezone.utc).isoformat()
    else:
        state["status"] = "chapter_approved"
    return book_complete
