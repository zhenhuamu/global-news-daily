"""Collect public, attributed social-post links independently of the news feeds."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

CHINA = ZoneInfo("Asia/Shanghai")
ROOT = Path(__file__).resolve().parents[1]
LIMIT = 10
BLUESKY = "https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed"
MASTODON_HOSTS = {"mastodon.social", "infosec.exchange"}
LINKS = re.compile(r"https?://\S+", re.I)
TOPIC = re.compile(
    r"\b(ai|llm|models?|chips?|open.source|security|privacy|cyber\w*|android|apple|nvidia|"
    r"openai|anthropic|google|microsoft|econom\w*|markets?|invest\w*|inflation|jobs|trade|"
    r"central bank|interest rate|tariffs?|tax|budget|policy|policies|election\w*|"
    r"congress|senate|court|government|sanctions?|summit|ceasefire|ukraine|gaza|europe\w*|"
    r"public health|vaccin\w*|outbreak|regulat\w*|research)\b"
    r"|人工智能|模型|开源|芯片|隐私|安全|经济|通胀|央行|利率|关税|贸易|政策|选举|制裁|停火|疫苗",
    re.I,
)


class PlainText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in ("p", "br", "li"):
            self.parts.append(" ")

    def handle_data(self, data):
        self.parts.append(data)


def request(url, params):
    req = Request(url + "?" + urlencode(params),
                  headers={"User-Agent": "GlobalNewsDaily/1.0", "Accept": "application/json"})
    with urlopen(req, timeout=9) as result:
        return json.loads(result.read(2_000_000))


def stamp(value):
    when = datetime.fromisoformat(value)
    if when.tzinfo is None:
        raise ValueError("A timezone is required")
    return when


def count(value):
    return max(0, value) if type(value) is int else 0


def preview(text):
    # Keep an attributed, visibly truncated excerpt rather than mirroring the post.
    limit = min(90, max(12, len(text) // 2))
    snippet = text[:limit]
    if len(text) > limit:
        if len(snippet.rsplit(" ", 1)[0]) > limit * .8:
            snippet = snippet.rsplit(" ", 1)[0]
        snippet = snippet.rstrip() + "…"
    return snippet


def from_bluesky(account):
    did = account["id"]
    if not re.fullmatch(r"did:plc:[a-z2-7]{24}", did):
        raise ValueError("Invalid Bluesky account")
    data = request(BLUESKY, {"actor": did, "limit": 25, "filter": "posts_no_replies"})
    for entry in data["feed"]:
        p = entry["post"]
        record = p["record"]
        prefix = f"at://{did}/app.bsky.feed.post/"
        uri = p["uri"]
        if entry.get("reason") or record.get("reply") or p["author"]["did"] != did or not uri.startswith(prefix):
            continue
        key = uri[len(prefix):]
        if not re.fullmatch(r"[A-Za-z0-9._~-]{1,96}", key) or key in (".", ".."):
            continue
        # Check both the post's timestamp and the platform's indexed timestamp.
        when = stamp(record["createdAt"])
        indexed = stamp(p["indexedAt"])
        if abs(when - indexed) > timedelta(hours=24):
            continue
        yield (when, record["text"], f"https://bsky.app/profile/{did}/post/{key}",
               count(p.get("likeCount")) + 3 * count(p.get("repostCount")))


def from_mastodon(account):
    host, aid = account["host"], account["id"]
    if host not in MASTODON_HOSTS or not re.fullmatch(r"[0-9]+", aid):
        raise ValueError("Invalid Mastodon account")
    posts = request(f"https://{host}/api/v1/accounts/{aid}/statuses",
                    {"limit": 20, "exclude_reblogs": "true", "exclude_replies": "true"})
    for p in posts:
        if (p.get("visibility") != "public" or p.get("reblog") or p.get("in_reply_to_id")
                or p.get("sensitive") or p.get("spoiler_text") or p["account"]["id"] != aid):
            continue
        url = p.get("url") or ""
        u = urlsplit(url)
        if (u.scheme != "https" or u.netloc != host
                or not re.fullmatch(r"/@[\w.-]+/[0-9]+", u.path) or u.query or u.fragment):
            continue
        parser = PlainText()
        parser.feed(p["content"])
        yield (stamp(p["created_at"]), "".join(parser.parts), url,
               count(p.get("favourites_count")) + 3 * count(p.get("reblogs_count")))


def collect(accounts, now):
    def fetch(account):
        try:
            loader = {"Bluesky": from_bluesky, "Mastodon": from_mastodon}[account["platform"]]
            result = []
            for when, text, url, score in loader(account):
                text = " ".join(LINKS.sub("", text).split())
                if not timedelta() <= now - when <= timedelta(hours=24):
                    continue
                if len(text) < 45 or score < account.get("engagement_min", 12) or not TOPIC.search(text):
                    continue
                detail = {"author": account["name"], "platform": account["platform"],
                          "handle": account["handle"], "published_at": when.isoformat(),
                          "excerpt": preview(text), "url": url}
                result.append((score, when, account["name"], detail))
            return result
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            # Don't prevent the main newspaper from publishing if a service is unavailable.
            print(f"Social source {account.get('handle', '?')}: {type(exc).__name__}")
            return None

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(fetch, accounts))
    good = sum(group is not None for group in results)
    candidates = sorted((item for group in results if group for item in group),
                        key=lambda x: (x[0], x[1]), reverse=True)
    authors = Counter()
    seen = set()
    selected = []
    for _, _, author, detail in candidates:
        if authors[author] >= 2 or detail["url"] in seen:
            continue
        authors[author] += 1
        seen.add(detail["url"])
        selected.append(detail)
        if len(selected) >= LIMIT:
            break

    return {"date": now.astimezone(CHINA).date().isoformat(), "status":
            ("unavailable" if not good else "ok" if good == len(accounts) else "partial"),
            "posts": selected}


def save(target, edition):
    if edition["status"] == "unavailable" and target.exists():
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", dir=target.parent, encoding="utf-8", delete=False) as f:
        json.dump(edition, f, ensure_ascii=False, indent=2)
        f.write("\n")
    Path(f.name).replace(target)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--data-dir", type=Path, default=ROOT/"data"/"social")
    args = cli.parse_args()
    accounts = json.loads(Path(__file__).with_name("social_sources.json").read_text(encoding="utf-8"))
    edition = collect(accounts, datetime.now(CHINA))
    save(args.data_dir/f"{edition['date']}.json", edition)
    print(f"Social {edition['date']}: {len(edition['posts'])} posts ({edition['status']})")
