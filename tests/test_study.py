from collections import Counter
from contextlib import redirect_stderr
from io import StringIO
from os import environ
from unittest.mock import patch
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

class TutorEntryTests(TestCase):
    origin = "classroom.unit-test.invalid"

    def test_production_build_has_pinned_login_without_actions_variable(self):
        with TemporaryDirectory() as tmp, patch.dict(environ, {}):
            environ.pop("TUTOR_PUBLIC_URL", None)
            out = Path(tmp) / "site"
            build(Path(tmp) / "missing", out)
            section = (out / "study.html").read_text().split('id="english-entry"', 1)[1].split('</section>', 1)[0]
            self.assertIn('href="https://pip-english-tutor.onrender.com/" target="_blank" rel="noopener noreferrer"', section)

    def test_only_english_hub_changes_when_private_classroom_enabled(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            with patch.dict(environ, {"TUTOR_PUBLIC_URL": ""}):
                build(root / "missing", root / "off")
            url = f"https://{self.origin}/login"
            with patch("scripts.build.APPROVED_TUTOR_HOST", self.origin, create=True), patch.dict(environ, {"TUTOR_PUBLIC_URL": url}):
                build(root / "missing", root / "on")
            off = root / "off"
            on = root / "on"
            self.assertEqual({p.relative_to(off) for p in off.rglob("*")}, {p.relative_to(on) for p in on.rglob("*")})
            for old in off.rglob("*"):
                if old.is_file() and old != off / "study.html":
                    self.assertEqual(old.read_bytes(), (on / old.relative_to(off)).read_bytes(), str(old))
            self.assertNotIn("AI 英语私教", (off / "study.html").read_text())
            hub = (on / "study.html").read_text()
            section = hub.split('id="english-entry"', 1)[1].split('</section>', 1)[0]
            self.assertEqual(hub.count(url), 1)
            self.assertIn(f'href="{url}" target="_blank" rel="noopener noreferrer"', section)
            self.assertIn("AI 英语私教", section)
            self.assertEqual(section.count('href="study-english-sync.html"'), 1)

    def test_only_exact_verified_origin_and_public_paths_are_accepted(self):
        with TemporaryDirectory() as temp, patch("scripts.build.APPROVED_TUTOR_HOST", self.origin, create=True):
            root = Path(temp)
            for url in (f"http://{self.origin}/", f"https://other.{self.origin}/", "https://127.0.0.1:8787/", f"https://{self.origin}/?token=sample", f"https://{self.origin}/#family", f"https://parent@{self.origin}/", f"https://{self.origin}:4444/", f"https://{self.origin}/session/private"):
                with self.subTest(url=url), patch.dict(environ, {"TUTOR_PUBLIC_URL": url}), redirect_stderr(StringIO()) as warning:
                    build(root / "missing", root / "site")
                    self.assertNotIn("AI 英语私教", (root / "site/study.html").read_text())
                    self.assertIn("TUTOR_PUBLIC_URL", warning.getvalue())
                    self.assertNotIn(url, warning.getvalue())
