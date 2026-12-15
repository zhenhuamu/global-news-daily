import unittest
from scripts.build import articles
from scripts.collect import select
from scripts.topics import CATEGORIES, CLIMATE

class DeskLimitTests(unittest.TestCase):
    def test_ten_per_active_desk_never_climate(self):
        candidates=[dict(category=desk,title=f"{desk} {i}",url=f"https://example.com/{j}/{i}",source="来源",published_at=f"2026-12-15T08:{i:02}:00+08:00") for j,desk in enumerate(("国际动态","全球经济","AI 与科技",CLIMATE)) for i in range(15)]
        selection=select(candidates)
        self.assertEqual(CATEGORIES,("国际动态","全球经济","AI 与科技"))
        self.assertEqual(len(selection),30)
        self.assertEqual([sum(x["category"]==c for x in selection) for c in CATEGORIES],[10,10,10])
        for slug in ("world", "economy", "ai-tech"):
            self.assertNotIn(CLIMATE, articles(candidates, slug))
