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
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

if __package__:
    from .topics import WINDOW_HOURS
else:
    from topics import WINDOW_HOURS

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
    r"public health|vaccin\w*|outbreak|regulat\w*|research|clinical trial\w*|healthcare|"
    r"science|medicine|treatments?|disease|centr. bank|monetary|growth|gdp|earnings|"
    r"software|linux|open.?source|github|cloud|semiconductor\w*|data center\w*|"
    r"release\w*|launched|platform\w*|encryption|developer\w*|benchmark\w*|inference|"
    r"chatbot\w*|generative|foundational|startup\w*|energy|nuclear|spacecraft)\b"
    r"|人工智能|模型|开源|芯片|隐私|安全|经济|通胀|央行|利率|关税|贸易|政策|选举|制裁|停火|疫苗|药物|临床|科研|能源",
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
    for attempt in range(2):
        try:
            with urlopen(req, timeout=9) as result:
                return json.loads(result.read(2_000_000))
        except HTTPError as exc:
            if attempt or exc.code not in {500, 502, 503, 504}:
                raise
        except (URLError, TimeoutError):
            if attempt:
                raise


def stamp(value):
    when = datetime.fromisoformat(value)
    if when.tzinfo is None:
        raise ValueError("A timezone is required")
    return when


def count(value):
    return max(0, value) if type(value) is int else 0


def preview(text):
    # Prefer a short topical sentence; otherwise show a visibly bounded original excerpt.
    limit = min(130, max(45, len(text) // 2))
    sentences = re.split(r"(?<=[.!?])\s+|(?<=[。！？])", text)
    for offset, sentence in enumerate(sentences):
        if 35 <= len(sentence) <= limit and len(sentence.split()) <= 23 and TOPIC.search(sentence):
            return ("…" if offset else "") + sentence + ("…" if offset < len(sentences)-1 else "")
    match = TOPIC.search(text)
    begin = 0
    if match and match.end() > limit * .85:
        begin = max(0, match.start() - limit//3)
        if " " in text[begin:match.start()]:
            begin = text.index(" ", begin)+1
    end = min(begin + limit, len(text))
    snippet = text[begin:end]
    if end < len(text) and " " in snippet and len(snippet.rsplit(" ", 1)[0]) > limit * .8:
        snippet = snippet.rsplit(" ", 1)[0]
    words = snippet.split()
    if len(words) > 23:
        snippet = " ".join(words[:23])
    return ("…" if begin else "") + snippet.strip() + ("…" if begin+len(snippet) < len(text) else "")


def from_bluesky(account):
    did = account["id"]
    if not re.fullmatch(r"did:plc:[a-z2-7]{24}", did):
        raise ValueError("Invalid Bluesky account")
    data = request(BLUESKY, {"actor": did, "limit": 50, "filter": "posts_no_replies"})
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
               count(p.get("likeCount")) + 3 * count(p.get("repostCount")),
               next(iter(record.get("langs") or ()), ""))


def from_mastodon(account):
    host, aid = account["host"], account["id"]
    if host not in MASTODON_HOSTS or not re.fullmatch(r"[0-9]+", aid):
        raise ValueError("Invalid Mastodon account")
    posts = request(f"https://{host}/api/v1/accounts/{aid}/statuses",
                    {"limit": 40, "exclude_reblogs": "true", "exclude_replies": "true"})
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
               count(p.get("favourites_count")) + 3 * count(p.get("reblogs_count")),
               p.get("language") or "")


def collect(accounts, now):
    def fetch(account):
        try:
            loader = {"Bluesky": from_bluesky, "Mastodon": from_mastodon}[account["platform"]]
            result = []
            for when, text, url, score, language in loader(account):
                text = " ".join(LINKS.sub("", text).split())
                if not timedelta() <= now - when <= timedelta(hours=WINDOW_HOURS):
                    continue
                if len(text) < 45 or score < account.get("engagement_min", 12) or not TOPIC.search(text):
                    continue
                detail = {"author": account["name"], "platform": account["platform"],
                          "handle": account["handle"], "published_at": when.isoformat(),
                          "excerpt": preview(text), "url": url,
                          "role": account.get("role", ""), "sector": account.get("sector", "general"),
                          "language": language, "leadership": bool(account.get("leadership"))}
                result.append((score, when, account["name"], detail))
            return result
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            # Don't prevent the main newspaper from publishing if a service is unavailable.
            print(f"Social source {account.get('handle', '?')}: {type(exc).__name__}")
            return None

    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(fetch, accounts))
    good = sum(group is not None for group in results)
    candidates = sorted((item for group in results if group for item in group),
                        key=lambda x: (x[0], x[1]), reverse=True)
    authors = Counter()
    seen = set()
    selected = []
    def pick(entries, maximum, one_per_author=False):
        chosen = 0
        for _, _, author, detail in entries:
            if chosen >= maximum or len(selected) >= LIMIT:
                break
            if authors[author] >= (1 if one_per_author else 2) or detail["url"] in seen:
                continue
            authors[author] += 1
            seen.add(detail["url"])
            selected.append(detail)
            chosen += 1

    # Give substantive technology posts space, without turning the column into another tech feed.
    tech = [candidate for candidate in candidates if candidate[3]["sector"] == "tech"]
    pick((item for item in tech if item[3]["leadership"]), 3, one_per_author=True)
    pick(tech, 5-len(selected), one_per_author=True)
    for sector in ("policy", "economy", "science", "health"):
        pick((candidate for candidate in candidates if candidate[3]["sector"] == sector),
             1, one_per_author=True)
    pick(candidates, LIMIT)

    return {"date": now.astimezone(CHINA).date().isoformat(), "window_hours": WINDOW_HOURS, "status":
            ("unavailable" if not good else "ok" if good == len(accounts) else "partial"),
            "posts": selected}


def save(target, edition):
    if target.exists():
        if edition["status"] == "unavailable":
            return
        try:
            previous = json.loads(target.read_text(encoding="utf-8"))
            translations = {(p.get("url"), p.get("excerpt")): p["excerpt_zh"]
                            for p in previous.get("posts", []) if p.get("excerpt_zh")}
            for post in edition["posts"]:
                key = post.get("url"), post.get("excerpt")
                if key in translations:
                    post["excerpt_zh"] = translations[key]
        except (ValueError, OSError, KeyError, TypeError):
            pass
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
