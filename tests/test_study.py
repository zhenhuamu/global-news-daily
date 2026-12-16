from collections import Counter
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from unittest import TestCase

from scripts.build import build


class StudyTests(TestCase):
    def test_subject_hub_and_english_are_independent(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "site"
            build(Path(tmp) / "missing", out)
            hub = (out / "study.html").read_text(encoding="utf-8")
            study = (out / "study-english.html").read_text(encoding="utf-8")
            self.assertNotIn('href="study-english.html"', hub)
            self.assertIn("语文学习、数学学习", hub)
            self.assertNotIn("study-english.html?", hub)
            self.assertNotIn("小兔找球", hub)
            self.assertIn("尚未开放", hub)
            self.assertNotIn('id="course-data"', hub)
            self.assertIn("小兔找球", study)
            self.assertIn('href="study.html" aria-current="page"', study)
            for control in ("grade", "term", "lesson", "progress-bar"):
                self.assertIn(f'id="{control}"', study)
            for step in ("1 看动画", "2 学词句", "3 闯三关"):
                self.assertIn(step, study)
            self.assertIn('src="assets/bunny-classroom.js"', study)
            self.assertTrue((out / "assets/bunny-classroom.js").is_file())
            self.assertNotIn("study-data", study)
            self.assertNotIn("chatgpt.site", study)
            self.assertFalse((out / "assets/study.js").exists())
            news = (out / "index.html").read_text(encoding="utf-8")
            archive = (out / "archive/index.html").read_text(encoding="utf-8")
            self.assertIn('href="study.html"', news)
            self.assertIn('href="../study.html"', archive)
            self.assertNotIn("小兔找球", news)

    def test_all_ten_books_have_full_lesson_content(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "site"
            build(Path(tmp) / "missing", out)
            markup = (out / "study-english.html").read_text(encoding="utf-8")
            records = json.loads(re.search(r'id="course-data">(.*?)</script>', markup, re.S)[1])
            self.assertEqual(len(records), 22)
            self.assertEqual(len({r["id"] for r in records}), len(records))
            counts = Counter((r["grade"], r["term"]) for r in records)
            self.assertEqual(set(counts), {(g, t) for g in range(1, 6) for t in ("a", "b")})
            self.assertTrue(all(n >= 2 for n in counts.values()))
            for r in records:
                with self.subTest(r=r["id"]):
                    self.assertEqual(len(r["scenes"]), 4)
                    self.assertEqual(len(r["words"]), 3)
                    self.assertEqual(len(set(r["challenge"]["choices"])), 3)
                    for scene in r["scenes"]:
                        self.assertTrue(all(scene[key] for key in ("label", "art", "en", "zh")))
