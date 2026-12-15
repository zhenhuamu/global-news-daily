"""Collect publisher headlines; raw feed excerpts never enter the public edition."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import NamedTemporaryFile
import time
import unicodedata
from urllib.error import URLError
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
CST = timezone(timedelta(hours=8))
CATEGORIES = ("国际动态", "全球经济", "气候与科技")
MAX_BYTES = 3 * 1024 * 1024
SCIENCE = re.compile("气候|氣候|气温|氣溫|降雨|暴雨|洪水|干旱|乾旱|台风|颱風|太阳能|污染|海洋|科技|芯片|晶片|深度伪造|人工智能|人工智慧|碳排|太空|卫星|衛星|量子|\\bAI\\b", re.I)
ECONOMY = re.compile("经济|經濟|关税|關稅|贸易|貿易|出口|进口|進口|油价|油價|通胀|通脹|利率|央行|金融|汇率|匯率|债务|債務|供应链|供應鏈")


def fetch(url):
    """Each configured feed gets two bounded attempts; no publisher scripts run."""
    if urlsplit(url).scheme != "https":
        raise ValueError("feed must use HTTPS")
    request = Request(url, headers={"User-Agent": "GlobalBrief/1.0 (RSS reader)"})
    for attempt in range(2):
        try:
            with urlopen(request, timeout=15) as response:
                if urlsplit(response.geturl()).scheme != "https":
                    raise ValueError("feed redirected away from HTTPS")
                raw = response.read(MAX_BYTES + 1)
                if len(raw) > MAX_BYTES:
                    raise ValueError("feed too large")
                return raw
        except (OSError, URLError):
            if attempt:
                raise
            time.sleep(1)


class PlainText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.chunks = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript"):
            self.hidden += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript") and self.hidden:
            self.hidden -= 1

    def handle_data(self, text):
        if not self.hidden:
            self.chunks.append(text)


def plain(text, limit):
    parser = PlainText()
    parser.feed(text[:12000])
    parser.close()
    return " ".join(" ".join(parser.chunks).split())[:limit]


def timestamp(value):
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        stamp = parsedate_to_datetime(value)
    if stamp.tzinfo is None:
        raise ValueError("missing time zone")
    return stamp.astimezone(CST).replace(microsecond=0)


def article_url(raw, feed):
    if not raw or len(raw) > 2048 or re.search(r"[\s\\]", raw):
        return ""
    url = urlsplit(raw)
    hosts = feed.get("article_hosts", [urlsplit(feed["url"]).hostname])
    if (url.scheme != "https" or not url.hostname or url.username is not None
            or url.port not in (None, 443)
            or not any(url.hostname == h or url.hostname.endswith("." + h) for h in hosts)):
        return ""
    query = [(k, v) for k, v in parse_qsl(url.query, keep_blank_values=True)
             if not k.lower().startswith(("utm_", "at_")) and k.lower() not in ("fbclid", "gclid")]
    return urlunsplit(("https", url.hostname, url.path, urlencode(query), ""))


def parse(raw, feed, now, descriptions=None):
    if b"<!doctype" in raw.lower() or b"<!entity" in raw.lower() or b"\x00" in raw:
        raise ValueError("unsafe XML")
    root = ET.fromstring(raw)
    result = []
    for node in root.iter():
        if node.tag.rsplit("}", 1)[-1] not in ("item", "entry"):
            continue
        fields = {}
        for part in node:
            name = part.tag.rsplit("}", 1)[-1]
            if name == "link" and part.get("rel", "alternate") != "alternate":
                continue
            fields.setdefault(name, (part.get("href") or "".join(part.itertext())).strip())
        if feed.get("allowed_sections") and fields.get("category") not in feed["allowed_sections"]:
            continue
        try:
            published = timestamp(next((fields[k] for k in ("pubDate", "published", "date", "updated")
                                        if fields.get(k)), ""))
            if not now - timedelta(days=1) < published <= now:
                continue
            url = article_url(fields.get("guid"), feed) if feed.get("prefer_guid") else ""
            url = url or article_url(fields.get("link"), feed)
            title = plain(fields.get("title", ""), 200)
            if not url or not title:
                continue
            category = feed["category"]
            if feed.get("classify"):
                if SCIENCE.search(title):
                    category = CATEGORIES[2]
                elif ECONOMY.search(title):
                    category = CATEGORIES[1]
            if descriptions is not None:
                descriptions[url] = plain(fields.get("description") or fields.get("summary", ""), 280)
            result.append(dict(title=title, summary="", source=feed["name"], url=url,
                               published_at=published.isoformat(), category=category))
        except (TypeError, ValueError, OverflowError, IndexError):
            continue
    return result


def simplify(rows):
    """Optional ICU transliteration. Never replace an unavailable conversion with invented text."""
    exe = shutil.which("uconv")
    if not exe:
        print("ICU unavailable; keeping original headlines.", file=sys.stderr)
        return
    text = "\n".join(row["title"] for row in rows)
    try:
        output = subprocess.run([exe, "-x", "Traditional-Simplified"], input=text,
                                text=True, capture_output=True, check=True, timeout=10)
        converted = output.stdout.splitlines()
        if len(converted) == len(rows) and all(converted):
            for row, title in zip(rows, converted):
                row["title"] = title
    except (OSError, subprocess.SubprocessError):
        print("ICU failed; keeping original headlines.", file=sys.stderr)


def select(rows):
    """Deduplicate by canonical URL or normalised title; favour variety within each section."""
    seen_titles, seen_urls, unique = set(), set(), []
    for row in sorted(rows, key=lambda r: r["published_at"], reverse=True):
        title = re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", row["title"]).casefold())
        if not title or title in seen_titles or row["url"] in seen_urls:
            continue
        seen_titles.add(title)
        seen_urls.add(row["url"])
        unique.append(row)
    selected = []
    for category in CATEGORIES:
        pool = [row for row in unique if row["category"] == category]
        count = Counter()
        for _ in range(min(4, len(pool))):
            row = min(pool, key=lambda item: count[item["source"]])
            count[row["source"]] += 1
            selected.append(row)
            pool.remove(row)
    return sorted(selected, key=lambda r: r["published_at"], reverse=True)


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8") as f:
        tmp = Path(f.name)
        try:
            json.dump(value, f, ensure_ascii=False, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def run(feeds, directory, now, context=None):
    directory = Path(directory)
    now = now.astimezone(CST).replace(microsecond=0)
    if context is not None and Path(context).resolve().is_relative_to(directory.resolve()):
        raise ValueError("private context must live outside data directory")
    if len({f["url"] for f in feeds}) != len(feeds) or any(f["category"] not in CATEGORIES for f in feeds):
        raise ValueError("invalid or duplicate feed configuration")

    def read(feed):
        descriptions = {}
        rows = parse(fetch(feed["url"]), feed, now, descriptions)
        return rows, descriptions

    rows, descriptions, success = [], {}, 0
    with ThreadPoolExecutor(max_workers=6) as executor:
        jobs = [(feed, executor.submit(read, feed)) for feed in feeds]
        for feed, future in jobs:
            try:
                records, excerpts = future.result()
            except (OSError, ValueError, ET.ParseError, URLError, LookupError) as exc:
                print(f'WARNING {feed["name"]}: {type(exc).__name__}', file=sys.stderr)
                continue
            if records:
                rows.extend(records)
                descriptions.update(excerpts)
                success += 1
            else:
                print(f'WARNING {feed["name"]}: no usable recent items', file=sys.stderr)
    simplify(rows)
    items = select(rows)
    if success < 2 or len(items) < 2:
        raise RuntimeError("Insufficient fresh feeds/items. Keeping the previous edition.")
    day = now.date().isoformat()
    output = directory / f"{day}.json"
    if context is not None:
        save(Path(context), {item["url"]: descriptions[item["url"]] for item in items})
    save(output, dict(date=day, updated_at=now.isoformat(), items=items))
    print(f"{day}: {len(items)} items; {success}/{len(feeds)} feeds with recent news")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data")
    parser.add_argument("--context", type=Path, help="Private, ephemeral RSS excerpts outside data/")
    args = parser.parse_args()
    feeds = json.loads((ROOT / "feeds.json").read_text(encoding="utf-8"))
    run(feeds, args.data_dir, datetime.now(CST), args.context)


if __name__ == "__main__":
    main()
