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
            expected_units = {
                (1, "a"): range(0, 11), (1, "b"): range(1, 11),
                (2, "a"): range(0, 12), (2, "b"): range(1, 11),
                (3, "a"): range(0, 11), (3, "b"): range(1, 13),
            }
            self.assertEqual(ids, {(g, t, n) for (g, t), numbers in expected_units.items() for n in numbers})
            self.assertEqual(sum(counts.values()), 275)

    def test_single_entry_and_original_mission_for_each_unit(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "site"
            build(Path(tmp) / "no-data", out)
            hub = (out / "study.html").read_text(encoding="utf-8")
            page = (out / "study-english-sync.html").read_text(encoding="utf-8")
            self.assertEqual(hub.count('href="study-english-sync.html"'), 1)
            self.assertNotIn('href="study-english.html', hub)
            self.assertNotIn('href="study-english.html', page)
            units = json.loads(re.search(r'id="units" type="application/json">(.*?)</script>', page, re.S)[1])
            self.assertEqual(len(units), 66)
            seen = set()
            for u in units:
                mission = u["mission"]
                self.assertEqual(len(mission), 9)
                palette, first, second = mission[8]
                self.assertIn(palette, {"room", "park", "road", "rain", "water", "night"})
                self.assertTrue(first and second and first != second)
                self.assertTrue(all(isinstance(x, str) and x.strip() for x in mission[:8]))
                self.assertEqual(len(set(x.casefold() for x in mission[4:7])), 3)
                self.assertGreaterEqual(len(mission[4].split()), 4)
                self.assertNotIn(mission[0], seen)
                seen.add(mission[0])
            self.assertIn('src="assets/english-adventure.js"', page)
            self.assertTrue((out / "assets/english-adventure.css").is_file())
