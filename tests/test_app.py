import os
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


class OptionalChapterMasterInputTests(unittest.TestCase):
    def test_project_setup_fields_follow_requested_order_and_uploaders_are_optional(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            app = AppTest.from_file(str(Path(__file__).parents[1] / "app.py")).run(timeout=10)

        self.assertEqual([element.label for element in app.sidebar.text_input], [
            "Working Title", "Research Domain and Subject", "Target Audience",
        ])
        self.assertEqual([element.label for element in app.sidebar.text_area], ["Book Purpose and Concept"])
        self.assertEqual(app.sidebar.selectbox[0].label, "Writing Style")
        chapter_count_input = next(
            element
            for collection in (app.sidebar.slider, app.sidebar.number_input)
            for element in collection
            if element.label == "Number of chapters"
        )
        self.assertGreaterEqual(chapter_count_input.value, 1)
        uploaders = app.sidebar.file_uploader
        self.assertEqual([element.label for element in uploaders], [
            "Existing Manuscript (Optional)", "Chapter Master (Optional)",
        ])
        self.assertIn("20 MB", uploaders[0].help)
        self.assertIn("2 MB", uploaders[1].help)
        self.assertTrue(any(element.label == "Create Project Book" for element in app.sidebar.button))
        labels = [
            element.label
            for collection in (app.sidebar.text_input, app.sidebar.text_area, app.sidebar.file_uploader)
            for element in collection
        ]
        self.assertFalse(any("Intent Chapter" in label or "Concept Chapter" in label for label in labels))


if __name__ == "__main__":
    unittest.main()
