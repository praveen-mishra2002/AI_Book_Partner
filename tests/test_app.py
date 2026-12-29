import os
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


class ChapterMasterInputTests(unittest.TestCase):
    def test_app_offers_persistent_chapter_master_upload(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            app = AppTest.from_file(str(Path(__file__).parents[1] / "app.py")).run(timeout=10)

        self.assertTrue(any(
            element.label == "Upload or update chapter master (.docx)"
            for element in app.sidebar.file_uploader
        ))
        self.assertTrue(any(
            element.label == "Existing manuscript (optional)"
            for element in app.sidebar.file_uploader
        ))
        self.assertTrue(any(
            element.label == "First chapter for AI work"
            for element in app.sidebar.selectbox
        ))


if __name__ == "__main__":
    unittest.main()
