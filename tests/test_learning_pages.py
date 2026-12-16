from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.build import build


class Document(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.nav, self.weeks = [], []
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, pairs):
        attrs = dict(pairs)
        if tag == "a" and attrs.get("href", "").split("/")[-1] in ("study.html", "ai-study.html"):
            self.nav.append((attrs["href"], attrs.get("aria-current")))
        if tag == "details" and "data-week" in attrs:
            self.weeks.append(attrs["data-week"])


class LearningPagesTests(unittest.TestCase):
    def test_learning_pages_are_independent_and_linked(self):
        with TemporaryDirectory() as directory:
            out = Path(directory) / "site"
            build(Path(directory) / "no-data", out)
            ai = out / "ai-study.html"
            baby = out / "study.html"
            self.assertTrue(ai.is_file(), "The AI learning plan needs its own page")
            self.assertEqual(Document(ai).weeks, [str(i) for i in range(1, 9)])
            self.assertIn(("ai-study.html", "page"), Document(ai).nav)
            self.assertIn(("study.html", "page"), Document(baby).nav)
            self.assertIn(("ai-study.html", None), Document(out / "index.html").nav)
            self.assertIn(("../ai-study.html", None), Document(out / "archive/index.html").nav)
            text = baby.read_text(encoding="utf-8")
            self.assertNotIn("小兔找球", text)
            self.assertNotIn('href="study-english.html"', text)
            self.assertIn('aria-label="课堂步骤"', (out / "study-english.html").read_text(encoding="utf-8"))
            self.assertNotIn("小兔找球", ai.read_text(encoding="utf-8"))
            self.assertNotIn('data-week="1"', (out / "index.html").read_text(encoding="utf-8"))
