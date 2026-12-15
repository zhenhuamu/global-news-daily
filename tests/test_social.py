import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts.build import build
from scripts import social

NOW = datetime(2026, 12, 15, 3, 20, tzinfo=timezone.utc)
DID = "did:plc:abcdefghijklmnopqrstuvwx"


def post(n, age=1, likes=100, reply=False, actor=DID, text="Central bank announced a new policy on digital payments <test>."):
    return {"post": {"uri": f"at://{actor}/app.bsky.feed.post/key{n}",
                     "author": {"did": actor}, "likeCount": likes, "repostCount": 4,
                     "indexedAt": (NOW - timedelta(hours=age)).isoformat(),
                     "record": {"text": text, "createdAt": (NOW - timedelta(hours=age)).isoformat(),
                                **({"reply": {"root": {}}} if reply else {})}}}


class SocialTests(unittest.TestCase):
    def test_original_fresh_important_posts_only_and_at_most_two_per_author(self):
        account = {"platform": "Bluesky", "id": DID, "name": "Example Expert", "handle": "example.com"}
        with patch.object(social, "request", return_value={"feed": [
            post(1, likes=120), post(2, likes=110), post(3), post(4, age=73),
            post(5, reply=True), post(6, actor="did:plc:another"),
            post(7, likes=5000, text="Happy birthday to my cat!"),
            {**post(8), "reason": {"$type": "app.bsky.feed.defs#reasonRepost"}},
        ]}):
            result = social.collect([account], NOW)
        self.assertEqual(result["status"], "ok")
        self.assertEqual([p["url"] for p in result["posts"]],
                         [f"https://bsky.app/profile/{DID}/post/key{i}" for i in (1, 2)])

    def test_rolling_window_keeps_post_from_three_days_ago(self):
        account = {"platform":"Bluesky", "id":DID, "name":"Expert", "handle":"example.com"}
        with patch.object(social, "request", return_value={"feed":[post(1, age=72), post(2, age=73)]}):
            result=social.collect([account], NOW)
        self.assertEqual(result["window_hours"],72)
        self.assertEqual([p["url"] for p in result["posts"]],[f"https://bsky.app/profile/{DID}/post/key1"])

    def test_tech_leaders_get_space_without_dropping_other_sectors(self):
        people = [("Executive", "tech", True, 50), ("Reporter", "tech", False, 500),
                  ("Economist", "economy", False, 1000), ("Scientist", "science", False, 800)]
        ids = {person[0]: f"did:plc:{str(chr(97+i))*24}" for i,person in enumerate(people)}
        accounts = [dict(platform="Bluesky", id=ids[name], name=name, handle=name,
                         sector=sector, leadership=leader) for name,sector,leader,_ in people]
        scores = {ids[name]:score for name,_,_,score in people}
        with patch.object(social, "request", side_effect=lambda _, params: {"feed":[
            post(1, actor=params["actor"], likes=scores[params["actor"]])
        ]}):
            results = social.collect(accounts, NOW)["posts"]
        self.assertEqual([p["author"] for p in results], ["Executive", "Reporter", "Economist", "Scientist"])

    def test_mastodon_rejects_nonpublic_and_impersonating_statuses(self):
        account = {"platform":"Mastodon", "name":"Expert", "handle":"expert@mastodon.social",
                   "host":"mastodon.social", "id":"123"}
        item = {"account":{"id":"123"}, "visibility":"public",
                "created_at":(NOW-timedelta(hours=1)).isoformat(),
                "url":"https://mastodon.social/@expert/101",
                "content":"<p>Security researchers found a serious vulnerability in a public system.</p>",
                "favourites_count":40}
        with patch.object(social, "request", return_value=[
            {**item, "visibility":"unlisted", "url":"https://mastodon.social/@expert/102"},
            {**item, "account":{"id":"456"}, "url":"https://mastodon.social/@copy/101"},
            {**item, "url":"https://unverified.example/@expert/101"},
            {**item, "spoiler_text":"Sensitive", "url":"https://mastodon.social/@expert/103"},
            item,
        ]):
            result = social.collect([account], NOW)
        self.assertEqual([p["url"] for p in result["posts"]], [item["url"]])
        self.assertNotIn("<p>", result["posts"][0]["excerpt"])

    def test_failed_refresh_keeps_same_day_snapshot_and_no_fake_posts(self):
        with TemporaryDirectory() as tmp:
            target = Path(tmp)/"2026-12-15.json"
            target.write_text('{"date":"2026-12-15","status":"ok","posts":[]}')
            with patch.object(social, "request", side_effect=TimeoutError):
                result = social.collect([{"platform":"Bluesky", "id":DID}], NOW)
            self.assertEqual(result["status"], "unavailable")
            social.save(target, result)
            self.assertEqual(json.loads(target.read_text())["status"], "ok")

    def test_live_home_and_dated_archive_expose_attributed_post_not_as_news(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = root/"data"; data.mkdir()
            day = "2026-12-15"
            (data/f"{day}.json").write_text(json.dumps(dict(date=day, updated_at=NOW.isoformat(), items=[])))
            (data/"social").mkdir()
            url = f"https://bsky.app/profile/{DID}/post/key1"
            (data/"social"/f"{day}.json").write_text(json.dumps({"date":day, "status":"ok", "posts":[
                dict(author="Example Expert", platform="Bluesky", handle="example.com",
                     published_at=NOW.isoformat(), excerpt="Policy <test>", excerpt_zh="政策 <译文>",
                     language="en", role="某公司 CEO", sector="tech", url=url)
            ]}))
            build(data, root/"site")
            for page in (root/"site"/"social-focus.html", root/"site"/"archive"/f"{day}-social-focus.html"):
                html=page.read_text()
                self.assertIn('id="social-focus"',html)
                self.assertIn('Example Expert',html)
                self.assertIn('Policy &lt;test&gt;',html)
                self.assertIn('政策 &lt;译文&gt;',html)
                self.assertIn('某公司 CEO',html)
                self.assertLess(html.index('Policy &lt;test&gt;'),html.index('政策 &lt;译文&gt;'))
                self.assertIn(f'href="{url}" target="_blank"',html)
            self.assertIn('0 条报道',(root/"site"/"archive"/"index.html").read_text())
