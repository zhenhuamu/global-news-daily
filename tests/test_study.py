from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from scripts.build import build
from scripts.study import BANK_SIZE, START, plan, render

class StudyTests(TestCase):
    def test_daily_plan_is_three_distinct_subjects_and_next_day_changes(self):
        first = plan(START)
        next_day = plan(START+timedelta(days=1))
        self.assertEqual([card["subject"] for card in first],["语文","数学","英语"])
        for before, after in zip(first,next_day):
            self.assertNotEqual(before["question"],after["question"])
            self.assertTrue(before["answer"] and before["explanation"])
        self.assertGreaterEqual(BANK_SIZE,42)
        for index, card in enumerate(first):
            self.assertEqual(len({plan(START+timedelta(days=n))[index]["question"] for n in range(BANK_SIZE)}),BANK_SIZE)

    def test_page_is_isolated_with_answers_closed_and_archive_link(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp)/"site"
            build(Path(tmp)/"missing",out)
            study = (out/"study.html").read_text()
            self.assertIn("上海小学二年级",study)
            self.assertEqual(study.count('<details class="study-answer">'),3)
            self.assertNotIn('<details class="study-answer" open',study)
            self.assertIn('assets/study.js',study)
            self.assertIn('href="study.html"',(out/"index.html").read_text())
            self.assertIn('href="../study.html"',(out/"archive"/"index.html").read_text())
            self.assertNotIn('class="study-card"',(out/"index.html").read_text())

    def test_explicit_date_can_be_rendered(self):
        markup=render(date(2026,12,17))
        self.assertIn('datetime="2026-12-17"',markup)
        self.assertIn('先做题，再看答案',markup)
