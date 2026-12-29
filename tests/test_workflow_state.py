import unittest

from workflow_state import (
    approve_chapter,
    has_prepared_chapter,
    qualification_needs_refinement,
    seed_skipped_chapters,
    validate_outline,
)


class WorkflowStateTests(unittest.TestCase):
    def make_state(self):
        return {
            "next_chapter_index": 0,
            "status": "awaiting_author",
            "outline": {"chapters": [{"number": 1}, {"number": 2}]},
            "chapters": [{"number": 1, "status": "awaiting_author"}],
        }

    def test_outline_must_match_requested_chapter_count(self):
        outline = {"chapters": [{"number": 1}, {"number": 2}]}
        self.assertEqual(len(validate_outline(outline, 2)), 2)
        with self.assertRaisesRegex(ValueError, "returned 2 chapters"):
            validate_outline(outline, 3)
        with self.assertRaises(ValueError):
            validate_outline({}, 1)

    def test_research_refinement_is_bounded_and_stops_on_pass(self):
        self.assertTrue(qualification_needs_refinement({"overall_status": "REVISE"}, 0, 1))
        self.assertFalse(qualification_needs_refinement({"overall_status": "REVISE"}, 1, 1))
        self.assertFalse(qualification_needs_refinement({"overall_status": "PASS"}, 0, 1))

    def test_master_start_chapter_skips_prior_chapters_and_advances_from_selection(self):
        outline = {"chapters": [
            {"number": 1, "title": "One"},
            {"number": 2, "title": "Two"},
            {"number": 3, "title": "Three"},
        ]}
        skipped = seed_skipped_chapters(outline, 2)
        self.assertEqual([(chapter["chapter_index"], chapter["status"]) for chapter in skipped], [(0, "skipped")])
        state = {
            "next_chapter_index": 1,
            "status": "awaiting_author",
            "outline": outline,
            "chapters": skipped + [{"chapter_index": 1, "number": 2, "status": "awaiting_author"}],
        }
        self.assertFalse(approve_chapter(state, 1))
        self.assertEqual(state["next_chapter_index"], 2)

    def test_only_current_prepared_chapter_can_be_approved(self):
        state = self.make_state()
        self.assertTrue(has_prepared_chapter(state))
        with self.assertRaisesRegex(ValueError, "Only the current chapter"):
            approve_chapter(state, 1)

    def test_approval_advances_checkpoint_and_finishes_after_final_chapter(self):
        state = self.make_state()
        complete = approve_chapter(state, 0, "2026-12-04T00:00:00+00:00")
        self.assertFalse(complete)
        self.assertEqual(state["chapters"][0]["status"], "approved")
        self.assertEqual(state["next_chapter_index"], 1)
        self.assertEqual(state["status"], "chapter_approved")
        self.assertFalse(has_prepared_chapter(state))

        state["chapters"].append({"number": 2, "status": "awaiting_author"})
        complete = approve_chapter(state, 1, "2026-12-04T00:00:00+00:00")
        self.assertTrue(complete)
        self.assertEqual(state["status"], "completed")
        self.assertEqual(state["finished_at"], "2026-12-04T00:00:00+00:00")


if __name__ == "__main__":
    unittest.main()
