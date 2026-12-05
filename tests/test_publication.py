"""Publication exceptions must not admit personal data or arbitrary binaries."""
import contextlib
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("publish_check", Path(__file__).parents[1] / "tools/check_publish.py")
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


class PublicationTests(unittest.TestCase):
    def check_files(self, files, listed=None):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            subprocess.run(["git", "init", "-q", folder], check=True)
            manifest = {"files": ["publication-manifest.json", *(files if listed is None else listed)]}
            (root / "publication-manifest.json").write_text(json.dumps(manifest))
            for path, data in files.items():
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
            subprocess.run(["git", "add", "--all"], cwd=root, check=True)
            output = io.StringIO()
            with patch.object(checker, "ROOT", root), patch.object(sys, "argv", ["check_publish.py"]), contextlib.redirect_stdout(output):
                result = checker.main()
            return result, output.getvalue()

    def test_listed_past_paper_json_and_figure_are_allowed(self):
        result, _ = self.check_files({
            "bank/math1-past-2025.json": b"[]",
            "public/assets/past-papers/2025/01-1.png": b"\x89PNG\r\n\x1a\nfixture",
        })
        self.assertEqual(result, 0)

    def test_personal_files_and_pdf_remain_blocked_even_if_listed(self):
        for path in ["bank/math1-wrong-past-20261205.json", "sessions/attempt/answers.json",
                     "resources/past-papers/archive/paper.pdf"]:
            with self.subTest(path=path):
                result, output = self.check_files({path: b"%PDF-fixture" if path.endswith(".pdf") else b"[]"})
                self.assertEqual(result, 1)
                self.assertIn("local-only path", output)

    def test_personal_paths_in_public_banks_and_disguised_images_fail(self):
        private_path = "/" + "home/example/private.txt"
        result, output = self.check_files({"bank/math1-past-2025.json": json.dumps([private_path]).encode()})
        self.assertEqual(result, 1)
        self.assertIn("personal filesystem path", output)
        result, output = self.check_files({"public/assets/past-papers/2025/01-1.png": b"%PDF-fixture"})
        self.assertEqual(result, 1)
        self.assertIn("invalid question image", output)

    def test_matching_image_still_requires_explicit_manifest_entry(self):
        result, output = self.check_files({"public/assets/past-papers/2025/01-1.png": b"\x89PNG\r\n\x1a\nfixture"}, listed=[])
        self.assertEqual(result, 1)
        self.assertIn("unreviewed file", output)


if __name__ == "__main__":
    unittest.main()
