"""Find significant X posts through selected publishers, then verify with X's official oEmbed."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser
from xml.etree import ElementTree

from .collect import article_url, parse
from .social import CHINA, ROOT, TOPIC, preview, save
from .topics import AI_TECH, WINDOW_HOURS

ACCOUNTS = {
    "elonmusk": ("马斯克", ("musk", "马斯克", "馬斯克")),
    "jensenhuang": ("黄仁勋", ("jensen huang", "黄仁勋", "黃仁勳")),
    "sama": ("Sam Altman", ("sam altman", "奥尔特曼", "奧特曼")),
    "satyanadella": ("Satya Nadella", ("satya nadella", "纳德拉", "納德拉")),
    "sundarpichai": ("Sundar Pichai", ("sundar pichai", "皮查伊", "皮柴")),
}
FEEDS = {
    "https://electrek.co/feed/": "Electrek",
    "https://techcrunch.com/feed/": "TechCrunch",
    "https://technews.tw/feed/": "科技新报",
    "https://www.engadget.com/rss.xml": "Engadget",
}
MEDIA = {urlsplit(url).hostname: name for url,name in FEEDS.items()}
MEDIA["www.teslarati.com"] = "Teslarati"  # Editorial leads only; its feed isn't fetched.
X_HOSTS = {"x.com", "www.x.com", "twitter.com", "www.twitter.com"}
CHECK_HOST = "publish.x.com"
USER_AGENT = "GlobalNewsDaily/1.0"
EPOCH_MS = 1288834974657
LIMIT = 2


def clean_url(value):
    u = urlsplit(value)
    if u.scheme != "https" or not u.hostname or u.netloc.lower()!=u.hostname or re.search(r"[\s\\]",value):
        return None
    return u


def canonical_post(value):
    u=clean_url(value)
    if not u or u.hostname not in X_HOSTS:
        return None
    match=re.fullmatch(r"/([a-z0-9_]{1,15})/status/([0-9]{15,20})/?",u.path,re.I)
    if not match or match[1].lower() not in ACCOUNTS:
        return None
    return f"https://x.com/{match[1].lower()}/status/{match[2]}"


class GuardRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, newurl):
        u=clean_url(newurl)
        if not u or u.hostname!=urlsplit(request.full_url).hostname:
            raise ValueError("Unexpected cross-host redirect")
        return super().redirect_request(request,fp,code,message,headers,newurl)


def get(url, allowed, limit, timeout=7):
    u=clean_url(url)
    if not u or u.hostname not in allowed:
        raise ValueError("Unexpected source URL")
    req=Request(url,headers={"User-Agent":USER_AGENT})
    with build_opener(GuardRedirect()).open(req,timeout=timeout) as result:
        body=result.read(limit+1)
    if len(body)>limit:
        raise ValueError("Source response too large")
    return body


class Links(HTMLParser):
    def __init__(self, article_only=False):
        super().__init__();self.article_only=article_only;self.articles=0;self.urls=[];self.text=[];self.lang="";self.paragraph=False
    def handle_starttag(self, tag, attrs):
        data=dict(attrs)
        if tag=="article":
            self.articles+=1
        elif tag=="p":
            self.paragraph=True
            self.lang=data.get("lang") or self.lang
        elif tag=="a" and (not self.article_only or self.articles):
            url=canonical_post(data.get("href",""))
            if url and url not in self.urls:
                self.urls.append(url)
    def handle_endtag(self, tag):
        if tag=="article" and self.articles: self.articles-=1
        elif tag=="p": self.paragraph=False
    def handle_data(self,data):
        if self.paragraph:self.text.append(data)


def links(html, article_only=False):
    parser=Links(article_only);parser.feed(html)
    return parser.urls


def oembed(url):
    request=f"https://{CHECK_HOST}/oembed?"+urlencode({"url":url,"omit_script":"true","dnt":"true"})
    for attempt in range(2):
        try:
            return json.loads(get(request, {CHECK_HOST}, 180_000, timeout=10))
        except HTTPError as exc:
            if attempt or exc.code < 500:
                raise
        except (URLError, TimeoutError):
            if attempt:
                raise


def post_time(url):
    return datetime.fromtimestamp(((int(url.rsplit("/",1)[1])>>22)+EPOCH_MS)/1000,timezone.utc)


def validate(candidate, now):
    url=canonical_post(candidate["url"])
    report=clean_url(candidate["report"])
    if not url or not report or report.hostname not in MEDIA:
        return None
    when=post_time(url)
    if not timedelta()<=now-when<=timedelta(hours=WINDOW_HOURS):
        return None
    handle=url.split("/")[3]
    payload=oembed(url)
    account=clean_url(payload.get("author_url",""))
    if (payload.get("type")!="rich" or payload.get("provider_name","").lower() not in ("x","twitter")
            or not account or account.hostname not in X_HOSTS
            or account.path.strip("/").lower()!=handle):
        return None
    parser=Links()
    parser.feed(payload["html"])
    if url not in parser.urls:
        return None
    text=" ".join(re.sub(r"https?://\S+","", " ".join(parser.text)).split())
    if len(text)<48 or not (TOPIC.search(text) or re.search(r"robotaxi|cybercab|FSD|AI[45]",text,re.I)):
        return None
    result=dict(platform="X", author=ACCOUNTS[handle][0], handle=handle, url=url,
                published_at=when.isoformat(), excerpt=preview(text), language=parser.lang or "en",
                report=candidate["report"], report_source=MEDIA[report.hostname])
    if candidate.get("summary_zh"):
        result["excerpt_zh"]=candidate["summary_zh"]
        result["editorial_summary"]=True
    return result


def publisher_candidates(feed_url, now):
    name=FEEDS[feed_url]
    host=urlsplit(feed_url).hostname
    raw=get(feed_url, {host}, 700_000)
    config=dict(url=feed_url,name=name,category=AI_TECH)
    recent=parse(raw,config,now)
    inline={}
    for item in ElementTree.fromstring(raw).iter("item"):
        key=article_url(item.findtext("link"),config)
        if key:
            inline[key]=" ".join("".join(field.itertext()) for field in item
                                 if field.tag.rsplit("}",1)[-1] in ("encoded","description"))
    stories=[story for story in recent if any(term in story["title"].lower()
             for _,terms in ACCOUNTS.values() for term in terms)][:5]
    if not stories:
        return []
    robots=RobotFileParser()
    try:
        robots.parse(get(f"https://{host}/robots.txt",{host},80_000).decode().splitlines())
    except (OSError, ValueError):
        robots=None
    leads=[]
    for article in stories:
        report=article["url"]
        found=links(inline.get(report,""))
        if not found and robots and robots.can_fetch(USER_AGENT,report):
            try:
                html=get(report,{host},2_000_000).decode("utf-8","replace")
                found=links(html,article_only=True)
            except (OSError, ValueError):
                pass
        leads.extend(dict(url=url,report=report) for url in found[:3])
    return leads


def run(target, now, seeds):
    def discover(url):
        try:
            return publisher_candidates(url, now)
        except (OSError, ValueError, SyntaxError) as exc:
            print(f"X discovery source {FEEDS[url]}: {type(exc).__name__}")
            return []
    with ThreadPoolExecutor(max_workers=4) as pool:
        discovered=list(pool.map(discover, FEEDS))
    unique={}
    for lead in (*seeds, *(lead for group in discovered for lead in group)):
        url=canonical_post(lead["url"])
        if url and timedelta()<=now-post_time(url)<=timedelta(hours=WINDOW_HOURS):
            unique.setdefault(url,lead)
    previous=json.loads(target.read_text(encoding="utf-8")) if target.is_file() else {}
    prior={p["url"]:p for p in previous.get("posts",[])}
    def verify(lead):
        try:
            return validate(lead, now), False
        except (OSError,ValueError,TypeError,KeyError) as exc:
            print(f"X verification unavailable: {type(exc).__name__}")
            # A transient lookup problem must not erase an already-verified same-day story.
            # Explicit 404/410 remove it; other temporary errors never admit an unverified post.
            code=getattr(exc,"code",None)
            cached=prior.get(lead["url"]) if code not in (404,410) else None
            return cached, code not in (404,410)
    with ThreadPoolExecutor(max_workers=4) as pool:
        checked=list(pool.map(verify,list(unique.values())[:10]))
    posts=sorted((p for p,_ in checked if p),key=lambda p:(p.get("editorial_summary",False), p["published_at"]),reverse=True)[:LIMIT]
    for post in posts:
        cached=prior.get(post["url"],{})
        if "excerpt_zh" not in post and cached.get("excerpt")==post["excerpt"] and cached.get("excerpt_zh"):
            post["excerpt_zh"]=cached["excerpt_zh"]
    save(target, {"date":now.astimezone(CHINA).date().isoformat(),"window_hours":WINDOW_HOURS,
                  "status":"partial" if any(err for _,err in checked) else "ok","posts":posts})
    print(f"X editorial: {len(posts)} verified public posts")


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--data-dir",type=Path,default=ROOT/"data"/"x-editorial")
    args=cli.parse_args()
    now=datetime.now(CHINA)
    seeds=json.loads(Path(__file__).with_name("x_editorial_leads.json").read_text(encoding="utf-8"))
    run(args.data_dir/f"{now.date().isoformat()}.json",now,seeds)
