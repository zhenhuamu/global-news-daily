from datetime import datetime, timedelta, timezone
from unittest import TestCase
from unittest.mock import patch

from scripts import x_editorial as x

NOW = datetime(2026,12,15,7,30,tzinfo=timezone.utc)
REPORT = "https://electrek.co/2026/12/15/article/"

def url_for(age):
    ms = int((NOW-timedelta(hours=age)).timestamp()*1000)
    key = (ms-1288834974657)<<22
    return f"https://x.com/elonmusk/status/{key}"

def embed(url, author="elonmusk"):
    return {"type":"rich","provider_name":"X","author_url":f"https://x.com/{author}",
            "html":f'<blockquote class="twitter-tweet"><p lang="en">Tesla says the new AI4 hardware will be used in the Robotaxi program.</p><a href="{url}?s=21">Date</a></blockquote>'}

class EditorialXTests(TestCase):
    def test_requires_canonical_person_post_and_verifies_author_and_link(self):
        url=url_for(50)
        self.assertEqual(x.canonical_post(url+"?s=21"),url)
        self.assertIsNone(x.canonical_post(url.replace("x.com","x.com.evil.example")))
        self.assertIsNone(x.canonical_post(url.replace("elonmusk","fakeelon")))
        self.assertIsNone(x.canonical_post(url.replace("/status/","/media/")))
        with patch.object(x,"oembed", return_value=embed(url,"another")):
            self.assertIsNone(x.validate({"url":url,"report":REPORT},NOW))
        with patch.object(x,"oembed", return_value=embed(url_for(20))):
            self.assertIsNone(x.validate({"url":url,"report":REPORT},NOW))
        with patch.object(x,"oembed",return_value=embed(url)) as fetch:
            row=x.validate({"url":url,"report":REPORT,"summary_zh":"马斯克谈 Robotaxi"}, NOW)
            self.assertEqual(row["platform"],"X")
            self.assertEqual(row["excerpt_zh"],"马斯克谈 Robotaxi")
            self.assertIsNone(x.validate({"url":url_for(73),"report":REPORT},NOW))
            self.assertEqual(fetch.call_count,1)

    def test_discovers_links_in_article_and_ignores_outside(self):
        url=url_for(12)
        html=f'<header><a href="{url}">unrelated</a></header><article></article>'
        self.assertEqual(x.links(html,article_only=True),[])
        html=f'<article><blockquote><a href="{url}">source</a></blockquote></article>'
        self.assertEqual(x.links(html,article_only=True),[url])

    def test_render_x_is_attributed_with_chinese_summary_and_respects_limit(self):
        import json
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from scripts.build import build
        with TemporaryDirectory() as tmp:
            root=Path(tmp); data=root/"data"; data.mkdir()
            (data/"social").mkdir(); (data/"x-editorial").mkdir()
            day=NOW.date().isoformat(); file=f"{day}.json"
            (data/file).write_text(json.dumps(dict(date=day,updated_at=NOW.isoformat(),window_hours=72,items=[])))
            item=dict(author="Somebody",platform="Bluesky",handle="other.com",url="https://bsky.app/profile/other.com/post/a",
                      excerpt="Example",published_at=NOW.isoformat())
            (data/"social"/file).write_text(json.dumps(dict(status="ok", window_hours=72,posts=[item]*10)))
            source=dict(item,platform="X",author="马斯克",url=url_for(20),report=REPORT,report_source="Electrek",
                        excerpt_zh="中文摘要测试",editorial_summary=True)
            (data/"x-editorial"/file).write_text(json.dumps(dict(status="ok",window_hours=72,posts=[source])))
            build(data,root/"web")
            html=(root/"web"/"social-focus.html").read_text()
            self.assertIn('中文摘要测试',html)
            self.assertIn('查看Electrek报道',html)
            self.assertIn('target="_blank"',html)
            self.assertEqual(html.count("<article>"),10)
            self.assertNotIn("中文摘要测试",(root/"web"/"index.html").read_text())
