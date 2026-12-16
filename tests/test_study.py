from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from scripts.build import build


class StudyTests(TestCase):
    def test_english_classroom_replaces_old_bank_at_same_route(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "site"
            build(Path(tmp) / "missing", out)
            study = (out / "study.html").read_text(encoding="utf-8")
            self.assertIn("小兔找球", study)
            self.assertIn("上海小学二年级", study)
            self.assertIn('href="study.html" aria-current="page"', study)
            self.assertIn('href="index.html"', study)
            self.assertIn("1 看动画", study)
            self.assertIn("2 学词句", study)
            self.assertIn("3 闯三关", study)
            self.assertNotIn("study-data", study)
            self.assertNotIn("chatgpt.site", study)
            self.assertFalse((out / "assets/study.js").exists())
            news = (out / "index.html").read_text(encoding="utf-8")
            archive = (out / "archive/index.html").read_text(encoding="utf-8")
            self.assertIn('href="study.html"', news)
            self.assertIn('href="../study.html"', archive)
            self.assertNotIn("小兔找球", news)
