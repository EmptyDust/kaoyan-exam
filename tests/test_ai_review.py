"""Saved AI reviews stay bound to their session and never rewrite answers."""
import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("review_server", Path(__file__).parents[1] / "server.py")
server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(server)


class AIReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.sessions = patch.object(server, "SESSIONS", self.root)
        self.sessions.start()
        self.sid = "00000000-0000-0000-0000-000000000001"
        self.folder = self.root / self.sid
        self.folder.mkdir()
        self.answers = self.folder / "answers.json"
        self.answers.write_text(json.dumps({"session_id": self.sid, "question_ids": ["q1", "q2"],
                                           "responses": {"q1": {"text": "original answer"}},
                                           "grading": [{"question_id": "q1", "score": 0}]}))
        self.original = self.answers.read_bytes()

    def tearDown(self):
        self.sessions.stop()
        self.temp.cleanup()

    def write_review(self, **fields):
        (self.folder / "grading-review.json").write_text(json.dumps({"session_id": self.sid, **fields}))

    def test_missing_review_does_not_present_automatic_grading_as_ai(self):
        result = server.ai_review(self.sid)
        self.assertEqual(result["questions"], [])
        self.assertIsNone(result["report_url"])
        self.assertEqual(self.answers.read_bytes(), self.original)

    def test_existing_formats_filter_questions_and_preserve_feedback(self):
        for key in ("questions", "question_results", "question_reviews", "entries", "grading", "items"):
            with self.subTest(key=key):
                item = {"question_id": "q2", "score": 3, "max_score": 5, "feedback": "**计算错误**：$1+1=2$"}
                self.write_review(**{key: [item, {"question_id": "another-session-question"}], "review_date": "2026-12-06"})
                result = server.ai_review(self.sid)
                self.assertEqual(result["questions"], [item])
                self.assertEqual(result["reviewed_at"], "2026-12-06")
                self.assertEqual(self.answers.read_bytes(), self.original)

    def test_wrong_session_and_damaged_review_return_recoverable_error(self):
        self.write_review(session_id="another-session", questions=[{"question_id": "q1"}])
        self.assertIn("error", server.ai_review(self.sid))
        (self.folder / "grading-review.json").write_text("incomplete JSON")
        self.assertEqual(server.ai_review(self.sid)["questions"], [])
        self.assertEqual(self.answers.read_bytes(), self.original)

    def test_review_fingerprint_detects_updated_answers(self):
        fingerprint = hashlib.sha256(self.original).hexdigest()
        self.write_review(answers_sha256=fingerprint, questions=[{"question_id": "q1", "feedback": "previous feedback"}])
        self.assertFalse(server.ai_review(self.sid)["stale"])
        self.answers.write_bytes(self.original + b"\n")
        result = server.ai_review(self.sid)
        self.assertTrue(result["stale"])
        self.assertEqual(result["questions"][0]["feedback"], "previous feedback")
        self.write_review(input_manifest={"answers_sha256": fingerprint}, questions=[])
        self.assertTrue(server.ai_review(self.sid)["stale"])

    def test_full_report_link_and_question_corrections_are_scoped(self):
        self.write_review(questions=[], review_corrections=[{"question_id": "q1", "correction": "new reasoning"},
                                                         {"question_id": "other", "correction": "unrelated"}])
        (self.folder / "grading-review.md").write_text("# Saved report")
        result = server.ai_review(self.sid)
        self.assertEqual(result["report_url"], f"/session-files/{self.sid}/grading-review.md")
        self.assertEqual(result["corrections"], [{"question_id": "q1", "correction": "new reasoning"}])

    def test_endpoint_rejects_invalid_session_and_restores_review(self):
        handler = object.__new__(server.Handler)
        handler._send = lambda status, result: (status, result)
        handler.path = "/api/ai-review?session_id=../other"
        self.assertEqual(handler.do_GET()[0], 400)
        self.write_review(questions=[{"question_id": "q1", "feedback": "saved"}])
        handler.path = f"/api/ai-review?session_id={self.sid}"
        status, result = handler.do_GET()
        self.assertEqual(status, 200)
        self.assertEqual(result["questions"][0]["feedback"], "saved")


if __name__ == "__main__":
    unittest.main()
