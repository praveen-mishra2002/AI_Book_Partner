import unittest
from io import BytesIO

from docx import Document

from manuscript_import import (
    MAX_MANUSCRIPT_BYTES,
    parse_manuscript,
    validate_manuscript_size,
    validate_manuscript_start,
)
from workflow_state import seed_imported_chapters, validate_outline


class ManuscriptImportTests(unittest.TestCase):
    def test_parses_markdown_chapters_and_front_matter(self):
        manuscript = parse_manuscript(
            "draft.md",
            b"Book introduction\n\n# Chapter 1: Foundations\nFirst chapter text.\n\n"
            b"## Chapter 2: Practice\nSecond chapter text.",
        )

        self.assertEqual(manuscript["front_matter"], "Book introduction")
        self.assertEqual(
            [(chapter["number"], chapter["title"]) for chapter in manuscript["chapters"]],
            [(1, "Foundations"), (2, "Practice")],
        )
        self.assertEqual(manuscript["chapters"][1]["text"], "Second chapter text.")

    def test_parses_docx_heading_styles(self):
        document = Document()
        document.add_paragraph("Chapter – 1: Foundations", style="Heading 1")
        document.add_paragraph("First chapter body.")
        document.add_paragraph("Chapter-2: Practice", style="Heading 1")
        document.add_paragraph("Second chapter body.")
        document.add_paragraph("Bibliography", style="Heading 1")
        document.add_paragraph("References do not become a chapter.")
        buffer = BytesIO()
        document.save(buffer)

        parsed = parse_manuscript("draft.docx", buffer.getvalue())

        self.assertEqual(parsed["chapters"][0]["title"], "Foundations")
        self.assertEqual(parsed["chapters"][0]["text"], "First chapter body.")
        self.assertEqual(parsed["chapters"][1]["title"], "Practice")
        self.assertEqual(parsed["chapters"][1]["text"], "Second chapter body.")
        self.assertIn("References do not become a chapter.", parsed["back_matter"])

    def test_rejects_duplicate_or_missing_chapter_headings(self):
        with self.assertRaisesRegex(ValueError, "duplicate chapter numbers"):
            parse_manuscript(
                "draft.txt", b"Chapter 1: First\nBody\nChapter 1: Duplicate\nBody",
            )
        with self.assertRaisesRegex(ValueError, "No numbered chapter headings"):
            parse_manuscript("draft.txt", b"A book without chapter markers")

    def test_validates_start_chapter_and_earlier_chapters(self):
        manuscript = parse_manuscript(
            "draft.txt", b"Chapter 1: One\nBody one\nChapter 3: Three\nBody three",
        )
        with self.assertRaisesRegex(ValueError, "Missing: 2"):
            validate_manuscript_start(manuscript, 5, 4)
        with self.assertRaisesRegex(ValueError, "above the requested total"):
            validate_manuscript_start(manuscript, 2, 1)

    def test_manuscript_upload_limit_is_twenty_mb(self):
        validate_manuscript_size("book.docx", b"x" * MAX_MANUSCRIPT_BYTES)
        with self.assertRaisesRegex(ValueError, "20 MB manuscript limit"):
            validate_manuscript_size("book.docx", b"x" * (MAX_MANUSCRIPT_BYTES + 1))

    def test_outline_keeps_uploaded_titles_and_seeds_prior_chapters(self):
        outline = {"chapters": [
            {"number": 1, "title": "Foundations"},
            {"number": 2, "title": "Practice"},
            {"number": 3, "title": "Next Steps"},
        ]}
        manuscript = {
            "chapters": [
                {"number": 1, "title": "Foundations", "text": "Chapter one."},
                {"number": 2, "title": "Practice", "text": "Chapter two."},
            ],
        }

        validate_outline(outline, 3, manuscript["chapters"])
        seeded = seed_imported_chapters(outline, manuscript, 2)

        self.assertEqual([chapter["status"] for chapter in seeded], ["approved", "imported"])
        self.assertEqual(seeded[1]["chapter_index"], 1)
        self.assertEqual(seeded[1]["draft"], "Chapter two.")

    def test_outline_rejects_changed_imported_title(self):
        outline = {"chapters": [{"number": 1, "title": "New title"}]}
        imported = [{"number": 1, "title": "Author title"}]

        with self.assertRaisesRegex(ValueError, "changed the title"):
            validate_outline(outline, 1, imported)


if __name__ == "__main__":
    unittest.main()
