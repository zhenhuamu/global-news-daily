from collections import Counter
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import urlparse

from scripts.build import build


class EnglishSyncTests(unittest.TestCase):
    def test_sync_lanes_match_and_books_are_separated(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "site"
            build(Path(tmp) / "no-data", out)
            page = (out / "study-english-sync.html").read_text(encoding="utf-8")
            data = json.loads(re.search(r'id="units" type="application/json">(.*?)</script>', page, re.S)[1])
            self.assertIn('href="study-english-sync.html"', (out / "study.html").read_text())
            self.assertIn('href="study-english-sync.html"', (out / "study-english.html").read_text())
            self.assertTrue((out / "assets/english-sync.js").is_file())
            ids = set()
            counts = Counter()
            for u in data:
                with self.subTest(grade=u["grade"], term=u["term"], unit=u["unit"]):
                    self.assertIn(u["grade"], [1, 2, 3])
                    self.assertIn(u["term"], ["a", "b"])
                    key = (u["grade"], u["term"], u["unit"])
                    self.assertNotIn(key, ids)
                    ids.add(key)
                    self.assertEqual(urlparse(u["source"]).scheme, "https")
                    self.assertTrue(u["points"])
                    counts[(u["grade"], u["term"])] += len(u["points"])
                    for p in u["points"]:
                        for key in ("page", "label", "art", "task"):
                            self.assertTrue(p[key].strip())
                        for lane in ("school", "extra"):
                            self.assertEqual(len(p[lane]), 4)
                            self.assertTrue(all(isinstance(x, str) and x.strip() for x in p[lane]))
                            self.assertEqual(len(set(p[lane][1:])), 3)
                        self.assertNotEqual(p["school"][0], p["extra"][0])
            for n in range(1, 11):
                self.assertIn((2, "a", n), ids)
            self.assertEqual(counts[(2, "a")], 44)
