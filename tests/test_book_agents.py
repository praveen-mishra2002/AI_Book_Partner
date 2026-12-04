import os
import unittest
from unittest.mock import patch

import book_agents


class BookAgentTests(unittest.TestCase):
    def setUp(self):
        self.previous_client = book_agents.client
        book_agents.client = None

    def tearDown(self):
        book_agents.client = self.previous_client

    def test_client_reports_missing_api_key_without_failing_module_import(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": ""}):
            with self.assertRaisesRegex(RuntimeError, "OPENAI_API_KEY is not configured"):
                book_agents._get_client()

    def test_client_is_created_lazily_from_environment(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch("book_agents.OpenAI") as openai_factory:
                client = book_agents._get_client()
        openai_factory.assert_called_once_with(api_key="test-key")
        self.assertIs(client, openai_factory.return_value)

    def test_qualifier_uses_web_search_and_returns_report(self):
        expected = {"overall_status": "PASS", "source_assessments": []}
        with patch("book_agents.ask_json_agent", return_value=expected) as ask_json:
            result = book_agents.qualify_research("brief", {"number": 1}, "research notes")

        self.assertEqual(result, expected)
        self.assertTrue(ask_json.call_args.kwargs["web_search"])
        self.assertIn("cross-check source identity", ask_json.call_args.args[1])


if __name__ == "__main__":
    unittest.main()
