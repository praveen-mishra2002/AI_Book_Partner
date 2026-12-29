import os
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


class OptionalChapterMasterInputTests(unittest.TestCase):
    def test_app_keeps_regular_chapter_count_without_a_master(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            app = AppTest.from_file(str(Path(__file__).parents[1] / "app.py")).run(timeout=10)

        self.assertTrue(any(
            element.label == "Upload or update chapter master (.docx)"
            for element in app.sidebar.file_uploader
        ))
        slider = next(element for element in app.sidebar.slider if element.label == "Number of chapters")
        self.assertEqual((slider.min, slider.max, slider.value), (1, 50, 32))
        self.assertTrue(any(
            element.label == "Existing manuscript (optional)"
            for element in app.sidebar.file_uploader
        ))


if __name__ == "__main__":
    unittest.main()
