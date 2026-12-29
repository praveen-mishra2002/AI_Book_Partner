from __future__ import annotations

import re
from io import BytesIO
from pathlib import Path

from docx import Document


CHAPTER_HEADING = re.compile(
    r"^\s{0,3}(?:#{1,3}\s*)?chapter\s*(?:[-‐‑‒–—]\s*)?(\d+)\s*(?:(?::|[.\-])\s*(.*?))?\s*$",
    re.IGNORECASE,
)
BACK_MATTER_HEADING = re.compile(r"^\s{0,3}#{1,3}\s*(?:bibliography|references)\s*$", re.IGNORECASE)
MAX_MANUSCRIPT_BYTES = 20_000_000


def validate_manuscript_size(filename: str, raw: bytes) -> None:
    """Reject manuscript uploads larger than the configured 20 MB limit."""
    if len(raw) > MAX_MANUSCRIPT_BYTES:
        raise ValueError(f"{filename} is larger than the 20 MB manuscript limit.")


def _read_upload(filename: str, raw: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if suffix in {".txt", ".md"}:
        return raw.decode("utf-8-sig")
    if suffix == ".docx":
        document = Document(BytesIO(raw))
        lines = []
        for paragraph in document.paragraphs:
            text = paragraph.text.strip()
            if not text:
                continue
            style_name = getattr(paragraph.style, "name", "")
            heading_match = re.fullmatch(r"Heading\s+(\d+)", style_name, flags=re.IGNORECASE)
            if heading_match:
                level = min(int(heading_match.group(1)), 3)
                lines.append(f"{'#' * level} {text}")
            else:
                lines.append(text)
        return "\n\n".join(lines)
    raise ValueError("Upload an existing manuscript as .docx, .md, or .txt.")


def parse_manuscript(filename: str, raw: bytes) -> dict:
    """Extract front matter and numbered chapter bodies from a manuscript upload."""
    content = _read_upload(filename, raw).strip()
    if not content:
        raise ValueError("The manuscript does not contain readable text.")

    front_matter_lines: list[str] = []
    back_matter_lines: list[str] = []
    chapters: list[dict] = []
    current: dict | None = None
    in_back_matter = False
    for line in content.splitlines():
        match = CHAPTER_HEADING.match(line)
        if match:
            if current is not None:
                current["text"] = "\n".join(current.pop("_lines")).strip()
                chapters.append(current)
            number = int(match.group(1))
            title = (match.group(2) or "").strip()
            current = {"number": number, "title": title or f"Chapter {number}", "_lines": []}
        elif current is not None and BACK_MATTER_HEADING.match(line):
            current["text"] = "\n".join(current.pop("_lines")).strip()
            chapters.append(current)
            current = None
            in_back_matter = True
            back_matter_lines.append(line.lstrip("# ").strip())
        elif in_back_matter:
            back_matter_lines.append(line)
        elif current is None:
            front_matter_lines.append(line)
        else:
            current["_lines"].append(line)

    if current is not None:
        current["text"] = "\n".join(current.pop("_lines")).strip()
        chapters.append(current)
    if not chapters:
        raise ValueError(
            "No numbered chapter headings were found. Use headings such as 'Chapter 1: Title'."
        )

    numbers = [chapter["number"] for chapter in chapters]
    if any(number < 1 for number in numbers):
        raise ValueError("Chapter numbers must start at 1.")
    if len(numbers) != len(set(numbers)):
        raise ValueError("The manuscript contains duplicate chapter numbers.")
    if numbers != sorted(numbers):
        raise ValueError("Manuscript chapters must appear in ascending chapter-number order.")
    if any(not chapter["text"] for chapter in chapters):
        empty = next(chapter["number"] for chapter in chapters if not chapter["text"])
        raise ValueError(f"Chapter {empty} has a heading but no readable body text.")

    return {
        "filename": Path(filename).name,
        "front_matter": "\n".join(front_matter_lines).strip(),
        "back_matter": "\n".join(back_matter_lines).strip(),
        "chapters": chapters,
    }


def validate_manuscript_start(manuscript: dict, chapter_count: int, start_chapter: int) -> None:
    """Ensure the imported outline and chosen start chapter can be mapped safely."""
    if not 1 <= start_chapter <= chapter_count:
        raise ValueError("The first AI chapter must be within the requested chapter count.")

    chapters = manuscript.get("chapters", [])
    numbers = [int(chapter["number"]) for chapter in chapters]
    if any(number > chapter_count for number in numbers):
        raise ValueError(
            f"The manuscript has a chapter above the requested total of {chapter_count}. "
            "Increase the book chapter count or remove the extra chapter from the upload."
        )
    required = set(range(1, start_chapter))
    missing = sorted(required - set(numbers))
    if missing:
        missing_text = ", ".join(str(number) for number in missing)
        raise ValueError(
            f"To start AI work at chapter {start_chapter}, the upload must contain every earlier "
            f"chapter. Missing: {missing_text}."
        )
