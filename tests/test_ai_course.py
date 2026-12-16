from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.build import build


class CourseTests(unittest.TestCase):
    def test_every_lesson_has_an_in_site_read_practice_and_check_flow(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            out = root / "site"
            build(root / "empty", out)
            landing = (out / "ai-study.html").read_text()
            for i in range(1, 9):
                href = f"ai-lesson-{i:02}.html"
                with self.subTest(lesson=href):
                    self.assertIn(f'href="{href}"', landing)
                    lesson = (out / href).read_text()
                    self.assertIn(f'data-lesson="{i:02}"', lesson)
                    self.assertIn("查看参考做法", lesson)
                    self.assertIn('data-course-quiz', lesson)
                    self.assertIn('data-mark-complete', lesson)
                    self.assertIn("assets/ai-course.js", lesson)
                    self.assertIn('href="ai-study.html" aria-current="page"', lesson)
            self.assertNotIn('data-course-quiz', (out / "study.html").read_text())
            self.assertNotIn("data-course-quiz", (out / "index.html").read_text())
