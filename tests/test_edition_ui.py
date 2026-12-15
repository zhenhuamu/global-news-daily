from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from scripts.build import build


class EditionUITests(unittest.TestCase):
    def test_every_document_contains_only_its_own_section_including_archives(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = root/"data"
            data.mkdir()
            date = "2026-12-15"
            stamp = date+"T11:59:00+08:00"
            stories = [dict(category=category, title=title, url="https://example.com/"+slug,
                            source="示例", published_at=stamp)
                       for slug, category, title in (
                           ("ai-tech","AI 与科技","科技独立内容"),
                           ("world","国际动态","国际独立内容"),
                           ("economy","全球经济","财经独立内容"))]
            (data/f"{date}.json").write_text(json.dumps(dict(date=date, updated_at=stamp, window_hours=72, items=stories)))
            (data/"social").mkdir()
            (data/"social"/f"{date}.json").write_text(json.dumps(dict(date=date, status="ok", window_hours=72, posts=[
                dict(author="社交独立内容", platform="Bluesky", handle="example.com", published_at=stamp,
                     excerpt="Example excerpt", url="https://bsky.app/profile/example.com/post/example")
            ])))
            dist = root/"site"
            build(data, dist)
            pages = {"index.html":"科技独立内容", "world.html":"国际独立内容", "economy.html":"财经独立内容",
                     "social-focus.html":"社交独立内容"}
            for prefix in (None, date):
                for file, title in pages.items():
                    if not prefix:
                        page = dist/file
                    else:
                        suffix = "" if file=="index.html" else "-"+file.removesuffix(".html")
                        page = dist/"archive"/f"{date}{suffix}.html"
                    with self.subTest(page=page.name):
                        text = page.read_text()
                        self.assertIn(title,text)
                        self.assertIn("72 小时",text)
                        for other in set(pages.values())-{title}:
                            self.assertNotIn(other,text)
            home = (dist/"index.html").read_text()
            self.assertIn('href="index.html" aria-current="page"', home)
            self.assertIn('href="social-focus.html"', home)
            archive_social = (dist/"archive"/f"{date}-social-focus.html").read_text()
            self.assertIn(f'href="{date}-world.html"', archive_social)
