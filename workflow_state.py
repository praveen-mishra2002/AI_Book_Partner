from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def validate_outline(
    outline: dict[str, Any],
    expected_chapter_count: int,
    existing_chapters: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    chapters = outline.get("chapters") if isinstance(outline, dict) else None
    if not isinstance(chapters, list) or len(chapters) != expected_chapter_count:
        actual_count = len(chapters) if isinstance(chapters, list) else 0
        raise ValueError(
            f"The architect returned {actual_count} chapters; "
            f"the requested count was {expected_chapter_count}."
        )
    if existing_chapters:
        numbers = [
            int(chapter.get("number", index + 1)) if isinstance(chapter, dict) else None
            for index, chapter in enumerate(chapters)
        ]
        if numbers != list(range(1, expected_chapter_count + 1)):
            raise ValueError("Imported manuscripts require sequential outline numbers starting at 1.")
        by_number = {
            int(chapter.get("number", index + 1)): chapter
            for index, chapter in enumerate(chapters)
            if isinstance(chapter, dict)
        }
        for imported in existing_chapters:
            number = int(imported["number"])
            planned = by_number.get(number)
            if planned is None:
                raise ValueError(f"The outline does not contain imported chapter {number}.")
            if str(planned.get("title", "")).strip() != str(imported["title"]).strip():
                raise ValueError(
                    f"The outline changed the title of imported chapter {number}. "
                    "Retry planning or update the manuscript heading."
                )
    return chapters


def seed_imported_chapters(
    outline: dict[str, Any], manuscript: dict[str, Any], start_chapter: int,
) -> list[dict[str, Any]]:
    """Map uploaded text to the generated outline and mark earlier chapters approved."""
    plan_by_number = {
        int(chapter.get("number", index + 1)): chapter
        for index, chapter in enumerate(outline.get("chapters", []))
    }
    imported = []
    for chapter in manuscript.get("chapters", []):
        number = int(chapter["number"])
        plan = plan_by_number.get(number)
        if plan is None:
            raise ValueError(f"The outline does not contain uploaded chapter {number}.")
        imported.append({
            "chapter_index": number - 1,
            "number": number,
            "title": str(plan.get("title", chapter["title"])),
            "draft": chapter["text"],
            "chapter_plan": plan,
            "source": "imported",
            "status": "approved" if number < start_chapter else "imported",
        })
    return imported


def seed_skipped_chapters(outline: dict[str, Any], start_chapter: int) -> list[dict[str, Any]]:
    """Mark master chapters before the selected start point as intentionally skipped."""
    return [
        {
            "chapter_index": index,
            "number": int(chapter.get("number", index + 1)),
            "title": str(chapter.get("title", f"Chapter {index + 1}")),
            "chapter_plan": chapter,
            "draft": "",
            "source": "chapter_master",
            "status": "skipped",
        }
        for index, chapter in enumerate(outline.get("chapters", [])[: max(0, start_chapter - 1)])
    ]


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
        if isinstance(item, dict) and item.get("status") in {"approved", "skipped"}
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
