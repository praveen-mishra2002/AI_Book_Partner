import tempfile
import unittest
from io import BytesIO
from pathlib import Path

from docx import Document

from chapter_master import (
    MAX_CHAPTER_MASTER_BYTES,
    load_chapter_master,
    parse_chapter_master,
    save_chapter_master,
)


def make_master(rows):
    document = Document()
    table = document.add_table(rows=1, cols=4)
    for cell, value in zip(table.rows[0].cells, ("Chapter Number", "Chapter Name", "Intent", "Concept")):
        cell.text = value
    for row in rows:
        cells = table.add_row().cells
        for cell, value in zip(cells, row):
            cell.text = str(value)
    stream = BytesIO()
    document.save(stream)
    return stream.getvalue()


class ChapterMasterTests(unittest.TestCase):
    def test_parses_chapter_master_table(self):
        parsed = parse_chapter_master(make_master([(1, "Foundations", "Explain the need", "Core concepts")] ))
        self.assertEqual(parsed["chapters"], [{
            "number": 1, "name": "Foundations", "intent": "Explain the need", "concept": "Core concepts",
        }])

    def test_rejects_missing_fields_and_nonsequential_numbers(self):
        with self.assertRaisesRegex(ValueError, "missing: concept"):
            parse_chapter_master(make_master([(1, "Foundations", "Explain the need", "")]))
        with self.assertRaisesRegex(ValueError, "start at 1"):
            parse_chapter_master(make_master([(2, "Foundations", "Intent", "Concept")]))

    def test_rejects_chapter_master_larger_than_two_mb(self):
        with self.assertRaisesRegex(ValueError, "2 MB chapter master limit"):
            parse_chapter_master(b"x" * (MAX_CHAPTER_MASTER_BYTES + 1))

    def test_saved_master_persists_and_new_upload_replaces_it(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            save_chapter_master(workspace, "first.docx", make_master([(1, "One", "Intent 1", "Concept 1")]))
            self.assertEqual(load_chapter_master(workspace)["chapters"][0]["name"], "One")
            save_chapter_master(workspace, "updated.docx", make_master([
                (1, "Updated", "New intent", "New concept"), (2, "Two", "Intent 2", "Concept 2"),
            ]))
            loaded = load_chapter_master(workspace)
            self.assertEqual(loaded["filename"], "updated.docx")
            self.assertEqual([chapter["name"] for chapter in loaded["chapters"]], ["Updated", "Two"])
            self.assertTrue((workspace / "chapter_master.docx").is_file())


if __name__ == "__main__":
    unittest.main()
