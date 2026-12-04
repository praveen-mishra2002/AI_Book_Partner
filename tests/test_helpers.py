import unittest

from book_agents import safe_slug


class SafeSlugTests(unittest.TestCase):
    def test_converts_title_to_filesystem_friendly_slug(self):
        self.assertEqual(safe_slug("Practical Guide: Agentic AI!"), "practical-guide-agentic-ai")

    def test_uses_fallback_for_blank_title(self):
        self.assertEqual(safe_slug("   "), "new-book")


if __name__ == "__main__":
    unittest.main()
