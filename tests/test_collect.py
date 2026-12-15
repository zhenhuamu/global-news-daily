"""Offline contract tests for the collector. All HTTP access is replaced by fixtures."""
import json
from datetime import datetime, timedelta
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from scripts import collect

NOW = datetime.fromisoformat("2026-12-15T07:30:00+08:00")
FEEDS = [
    dict(name="甲", url="https://a.example/rss", category="国际动态"),
    dict(name="乙", url="https://b.example/rss", category="全球经济"),
]


def feed(title="海运航线恢复", url="https://a.example/1", stamp="Mon, 14 Dec 2026 20:45:00 GMT"):
    return f"""<rss><channel><item><title>{title}</title>
        <link>{url}</link><pubDate>{stamp}</pubDate>
        <description><![CDATA[<p>不可照搬的新闻全文</p>]]></description>
        </item></channel></rss>""".encode()


ATOM = """<feed xmlns="http://www.w3.org/2005/Atom">
  <entry><title>进出口报告发布</title>
   <link rel="self" href="https://b.example/entry.atom"/><link href="https://b.example/2"/>
   <published>2026-12-14T23:30:00Z</published></entry>
</feed>""".encode()


class CollectTests(unittest.TestCase):
    def test_rss_and_atom_time_and_rights(self):
        records = collect.parse(feed(), FEEDS[0], NOW)
        self.assertEqual(records[0]["published_at"], "2026-12-15T04:45:00+08:00")
        self.assertEqual(records[0]["summary"], "")
        second = collect.parse(ATOM, FEEDS[1], NOW)
        self.assertEqual(second[0]["url"], "https://b.example/2")
        self.assertEqual(second[0]["category"], "全球经济")

    def test_rolling_window_accepts_older_than_a_day_and_stops_after_72_hours(self):
        for age, expected in [(25, 1), (72, 1), (73, 0)]:
            with self.subTest(age=age):
                raw = feed(stamp=(NOW-timedelta(hours=age)).isoformat())
                self.assertEqual(len(collect.parse(raw, FEEDS[0], NOW)), expected)

    def test_bad_or_untrusted_records(self):
        for stamp in ("2026-12-12T07:29:59+08:00", "2026-12-15T07:30:01+08:00", "not a date", ""):
            self.assertEqual(collect.parse(feed(stamp=stamp), FEEDS[0], NOW), [])
        for url in ("javascript:alert(1)", "https://evil.example/1", "https://a.example@evil.example/1"):
            self.assertEqual(collect.parse(feed(url=url), FEEDS[0], NOW), [])
        with self.assertRaises(ValueError):
            collect.parse(b'<!DOCTYPE rss><rss/>', FEEDS[0], NOW)

    def test_success_partial_and_failure_preserve_history(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            older = root / 'data' / "2026-12-14.json"
            older.parent.mkdir()
            older.write_bytes(b"archived")
            def read(url):
                if url == FEEDS[0]["url"]:
                    return feed()
                if url == FEEDS[1]["url"]:
                    return ATOM
                raise TimeoutError("offline")

            bad = dict(name="丙", url="https://c.example/rss", category="AI 与科技")
            with patch.object(collect, "fetch", side_effect=read):
                context = root / "private" / "context.json"
                output = collect.run(FEEDS + [bad], root / "data", NOW, context)
                self.assertEqual(json.loads(context.read_text())["https://a.example/1"], "不可照搬的新闻全文")
                self.assertNotIn("不可照搬", output.read_text())
                self.assertEqual(output.name, "2026-12-15.json")
                saved = output.read_bytes()
                current = json.loads(saved)
                self.assertEqual(len(current["items"]), 2)
                self.assertEqual(current["updated_at"], NOW.isoformat())
                self.assertEqual(current["window_hours"], 72)
                self.assertEqual(current["items"][0]["source"], "乙")
                with self.assertRaises(RuntimeError):
                    collect.run([FEEDS[0], bad], root / 'data', NOW)
                self.assertEqual(output.read_bytes(), saved)
                self.assertEqual(older.read_bytes(), b"archived")

    def test_editorial_categories_are_excluded_if_configured(self):
        config = dict(FEEDS[0], allowed_sections=["国际", "法国", "经贸"])
        for section in ["专栏", "要闻分析", "评论"]:
            xml = feed().replace(b"<item>", f"<item><category>{section}</category>".encode())
            self.assertEqual(collect.parse(xml, config, NOW), [])
        xml = feed().replace(b"<item>", "<item><category>法国</category>".encode())
        self.assertEqual(len(collect.parse(xml, config, NOW)), 1)

    def test_duplicate_and_tracking_parameters(self):
        a = collect.parse(feed(url="https://a.example/1?utm_source=daily"), FEEDS[0], NOW)[0]
        self.assertEqual(a["url"], "https://a.example/1")
        b = dict(a, title="海运航线恢复！", url="https://b.example/2", source="乙")
        c = dict(a, title="另一条标题")
        self.assertEqual(collect.select([a, b, c]), [a])


if __name__ == "__main__":
    unittest.main()
