"""Verify the published bank works without the ignored local archive."""
import json
import re
import unittest
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]


class BundledBankTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = set(json.loads((ROOT / "publication-manifest.json").read_text())["files"])
        cls.files = sorted(path for path in cls.manifest if re.fullmatch(
            r"bank/(?:408|english1|math1|politics)-past-20\d{2}\.json", path))
        cls.questions = [q for path in cls.files for q in json.loads((ROOT / path).read_text())]

    def test_all_papers_have_unique_questions_and_source_records(self):
        self.assertEqual(len(self.files), 69)
        self.assertEqual(len(self.questions), 2752)
        self.assertEqual(len({q["id"] for q in self.questions}), len(self.questions))
        self.assertEqual(Counter(q["exam"]["subject"] for q in self.questions),
                         {"408": 799, "english1": 884, "math1": 385, "politics": 684})
        for q in self.questions:
            self.assertTrue(q["references"], q["id"])
            self.assertIn("answer", q)
            self.assertIn("rubric", q)

    def test_catalog_covers_bundled_papers_without_personal_entries(self):
        catalog = json.loads((ROOT / "public/assets/metadata/past-paper-catalog.json").read_text())
        papers = {q["exam"]["paper"] for q in self.questions}
        self.assertEqual({entry["paper"] for entry in catalog["papers"]}, papers)
        self.assertEqual(len(catalog["papers"]), 69)
        self.assertIn(catalog["default_paper"], papers)
        self.assertTrue(all("错题" not in entry["paper"] for entry in catalog["papers"]))

    def test_every_figure_is_published_and_has_a_png_signature(self):
        images = set()

        def inspect(value):
            if isinstance(value, list):
                for item in value:
                    inspect(item)
            elif isinstance(value, dict):
                if value.get("type") == "image":
                    src = unquote(urlparse(value["src"]).path)
                    if src.startswith("/local-paper-images/"):
                        relative = src.removeprefix("/local-paper-images/")
                        archive = "politics-2009-2026" if relative.startswith("politics/") else "math-english-2010-2026"
                        path = f"resources/past-papers/{archive}/question-images/{relative}"
                    else:
                        self.assertTrue(src.startswith("/assets/"), src)
                        path = "public" + src
                    self.assertIn(path, self.manifest, path)
                    images.add(path)
                for item in value.values():
                    inspect(item)

        inspect(self.questions)
        self.assertEqual(len(images), 1565)
        self.assertEqual(images, {p for p in self.manifest if p.endswith(".png")})
        for path in images:
            with (ROOT / path).open("rb") as image:
                self.assertEqual(image.read(8), b"\x89PNG\r\n\x1a\n", path)


if __name__ == "__main__":
    unittest.main()
