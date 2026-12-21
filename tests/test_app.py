import os
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


class ChapterCountSliderTests(unittest.TestCase):
    def test_chapter_count_slider_allows_up_to_50(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            app = AppTest.from_file(str(Path(__file__).parents[1] / "app.py")).run(timeout=10)

        slider = next(element for element in app.sidebar.slider if element.label == "Number of chapters")
        self.assertEqual(slider.min, 1)
        self.assertEqual(slider.max, 50)
        self.assertEqual(slider.value, 32)


if __name__ == "__main__":
    unittest.main()
