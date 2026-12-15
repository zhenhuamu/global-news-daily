import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.build import build


class CourseDepthTests(unittest.TestCase):
    def test_lessons_include_a_lab_three_quizzes_and_annotated_sources(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / "site"
            build(root / "empty", out)
            for i in range(1, 9):
                page = out / f"ai-lesson-{i:02}.html"
                with self.subTest(lesson=i):
                    body = page.read_text(encoding="utf-8")
                    self.assertIn("开放资料与取舍", body)
                    self.assertIn("验收清单", body)
                    self.assertIn("data-lab", body)
                    self.assertEqual(body.count("data-course-quiz"), 3)
                    self.assertIn("assets/ai-lab.js", body)
            self.assertNotIn("data-lab", (out / "study.html").read_text(encoding="utf-8"))
            self.assertNotIn("data-lab", (out / "index.html").read_text(encoding="utf-8"))
