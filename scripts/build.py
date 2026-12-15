"""Build static pages from validated daily editions. No front-end API."""
import argparse
from datetime import date, datetime
from html import escape
import json
from pathlib import Path
import shutil
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
CHINA = ZoneInfo("Asia/Shanghai")
if __package__:
    from .topics import CATEGORIES, TOPICS, category_for_display
else:
    from topics import CATEGORIES, TOPICS, category_for_display
WEEKDAYS = "一二三四五六日"


def safe_url(value):
    try:
        u = urlsplit(value)
        return value if u.scheme == "https" and u.hostname and not u.username and not u.password and not any(ord(c) < 33 for c in value) else ""
    except (ValueError, TypeError):
        return ""


def stamp(value, fmt):
    return datetime.fromisoformat(value).astimezone(CHINA).strftime(fmt)


def day_label(value):
    day = date.fromisoformat(value)
    return f"{day.month}月{day.day}日 · 星期{WEEKDAYS[day.weekday()]}"


def head(prefix, dated, updated, archive=False, local_panels=True):
    tags = (("ai-tech", "AI 与科技"), ("world", "国际动态"), ("economy", "全球经济"),
            ("social-focus", "社交平台焦点"))
    base = "" if local_panels else f"{prefix}index.html"
    links = []
    for slug, label in tags:
        current = ' aria-current="location"' if local_panels and slug == "ai-tech" else ""
        links.append(f'<a href="{base}#{slug}"{current}>{label}</a>')
    archive_current = ' aria-current="page"' if archive and not local_panels else ""
    panel_attr = ' data-panel-nav' if local_panels else ""
    return f"""<header class="masthead">
<div class="issue"><strong>{dated}</strong><span>{updated}</span></div>
<a class="brand" href="{prefix}index.html">全球新闻日报 <small>THE GLOBAL BRIEF</small></a>
<div class="tag">公开来源 · 每日更新</div></header>
<nav class="edition-nav" aria-label="新闻栏目"{panel_attr}>{"".join(links)}
<a href="{prefix}archive/index.html"{archive_current}>历史归档</a></nav>"""


def shell(title, body, prefix=""):
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}｜全球新闻日报</title>
<meta name="description" content="每日全球新闻简报，覆盖过去 24 小时，附报道原文。">
<link rel="stylesheet" href="{prefix}assets/style.css">
<script defer src="{prefix}assets/panels.js"></script></head>
<body><a class="skip" href="#main">跳到正文</a><div class="wrap">{body}
<footer><strong>全球新闻日报</strong><span>新闻更新计划：每日 07:30 北京时间 · 原文以来源页面为准</span></footer>
</div></body></html>"""


def articles(items):
    output = []
    for slug, cat in TOPICS:
        cards = []
        for item in items:
            if category_for_display(item) != cat:
                continue
            url = safe_url(item.get("url", ""))
            if not url:
                continue
            title = escape(item["title"])
            title_attr = escape(item["title"], quote=True)
            source = escape(item["source"])
            pub = stamp(item["published_at"], "%m-%d %H:%M")
            summary = item.get("summary")
            snippet = f"<p>{escape(summary)}</p>" if summary else ""
            translated = item.get("title_zh")
            translation = f'<p class="translation" lang="zh-CN">{escape(translated)}</p>' if translated else ""
            summary_zh = item.get("summary_zh")
            summary_translation = f'<p class="translation" lang="zh-CN">{escape(summary_zh)}</p>' if summary_zh else ""
            a = escape(url, quote=True)
            cards.append(f'<article><h3><a href="{a}" rel="noopener noreferrer">{title}</a></h3>{translation}{snippet}{summary_translation}<div class="meta">{source} · {pub}</div><a class="origin" href="{a}" target="_blank" rel="noopener noreferrer" aria-label="阅读原文：{title_attr}">阅读原文 ↗</a></article>')
        content = ('<div class="story-grid">'+"".join(cards)+'</div>') if cards else '<p class="muted">本期暂无该主题条目。</p>'
        default = ' data-default-section' if slug == 'ai-tech' else ''
        output.append(f'<section class="edition-panel desk" id="{slug}"{default} aria-labelledby="{slug}-title"><h2 id="{slug}-title">{cat}</h2>{content}</section>')
    return "".join(output)


def social_focus(data_dir, edition):
    item_file = data_dir/"social"/f"{edition['date']}.json" if edition else None
    try:
        digest = json.loads(item_file.read_text(encoding="utf-8")) if item_file else {}
    except (OSError, ValueError):
        digest = {}
    posts = []
    for post in digest.get("posts", []):
        url = safe_url(post.get("url", ""))
        if not url:
            continue
        author = escape(post["author"])
        platform = escape(post["platform"])
        handle = escape(post["handle"])
        excerpt = escape(post["excerpt"])
        published = stamp(post["published_at"], "%m-%d %H:%M")
        role = post.get("role")
        attribution = f"{escape(role)} · " if role else ""
        language = post.get("language")
        lang = ' lang="en"' if language == "en" else ""
        translated = post.get("excerpt_zh")
        translation = (
            f'<p class="translation" lang="zh-CN"><span>中文翻译</span> {escape(translated)}</p>'
            if translated else
            '<p class="muted">暂未生成中文翻译。</p>' if language == "en" else ""
        )
        posts.append(f'<article><h3>{author}</h3><p class="meta">{attribution}{platform} · @{handle} · {published}（北京时间）</p>'
                     f'<p class="social-excerpt"><span>原帖节选</span> <bdi{lang}>{excerpt}</bdi></p>{translation}'
                     f'<a class="origin" href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer" '
                     f'aria-label="查看 {author} 的原帖（新标签页）">查看原帖 ↗</a></article>')
    notices = {
        None: "这一期尚无社交平台记录。",
        "ok": "过去 24 小时暂无符合筛选条件的公开发言。",
        "partial": "部分来源暂不可用，本期仅展示已获取的原帖。",
        "unavailable": "本期暂未取得社交平台数据。",
    }
    status = digest.get("status")
    note = f'<p class="muted">{notices.get(status, notices[None])}</p>' if not posts or status == "partial" else ""
    cards = f'<div class="social-grid">{"".join(posts)}</div>' if posts else ""
    return ('<section class="edition-panel social" id="social-focus" aria-labelledby="social-title">'
            '<div class="kicker">SOCIAL WATCH · 24H</div><h2 id="social-title">社交平台焦点</h2>'
            '<p class="muted">从 Bluesky 和 Mastodon 的关注名单筛选公开发言。优先关注科技高管与 AI 研究者，也覆盖国际政策、财经、科研和公共卫生。'
            '提供中文机器翻译；发言内容以原帖为准，不代表本站已核实。</p>'
            f'{note}{cards}</section>')


def edition_panels(data_dir, edition):
    items = edition["items"] if edition else []
    return ('<div class="edition-panels" id="brief" data-default-panel="ai-tech">'
            + articles(items) + social_focus(data_dir, edition) + '</div>')


def write(path, html):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")


def build(data_dir, out_dir):
    editions = [
        json.loads(p.read_text(encoding="utf-8"))
        for p in data_dir.glob("????-??-??.json")
    ]
    for issue in editions:
        if date.fromisoformat(issue["date"]).isoformat() != issue["date"]:
            raise ValueError("Invalid edition date")
    editions.sort(key=lambda issue: issue["date"], reverse=True)
    shutil.copytree(ROOT/"web", out_dir/"assets", dirs_exist_ok=True)
    latest = editions[0] if editions else None
    dated = day_label(latest["date"]) if latest else "每日全球新闻"
    updated = "最后更新 "+stamp(latest["updated_at"], "%H:%M")+" 北京时间" if latest else "尚未发布首期"
    intro = '<main id="main"><div class="edition-intro"><h1>今日简报</h1>'
    edition_note = f'<p class="edition">简报期次 · <time datetime="{latest["date"]}">{latest["date"]}</time></p>' if latest else '<p>尚未发布首期</p>'
    write(out_dir/"index.html", shell("今日要闻", head("", dated, updated)+intro+edition_note+"</div>"+edition_panels(data_dir, latest)+"</main>"))
    for issue in editions:
        d=issue["date"]
        u="发布时间 "+stamp(issue["updated_at"], "%H:%M")+" 北京时间"
        body=(head("../",day_label(d),u,True)+f'<main id="main" class="archive"><div class="edition-intro"><h1>{d} 简报</h1>'
              f'<p><a href="index.html">← 返回历史归档</a></p></div>{edition_panels(data_dir, issue)}</main>')
        write(out_dir/"archive"/f"{d}.html",shell(d+" 简报",body,"../"))
    def visible_count(issue):
        return sum(category_for_display(item) in CATEGORIES and bool(safe_url(item.get("url", "")))
                   for item in issue["items"])

    listing = "".join(f'<li><a href="{issue["date"]}.html"><time datetime="{issue["date"]}">{issue["date"]}</time><strong>{day_label(issue["date"])}</strong><span>{visible_count(issue)} 条报道 →</span></a></li>' for issue in editions)
    body=head("../",dated,updated,True,local_panels=False)+f'<main id="main" class="archive"><div class="kicker">PAST EDITIONS</div><h1>历史归档</h1><p>按日期查看往期全球新闻简报。</p><ul class="editions">{listing or "<li>尚无往期简报。</li>"}</ul></main>'
    write(out_dir/"archive"/"index.html",shell("历史归档",body,"../"))
    write(out_dir/".nojekyll","")


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--data-dir",type=Path,default=ROOT/"data")
    p.add_argument("--out",type=Path,default=ROOT/"dist")
    args=p.parse_args()
    build(args.data_dir,args.out)
