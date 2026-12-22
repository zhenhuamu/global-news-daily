"""Build static pages from validated daily editions. No front-end API."""
import argparse
from datetime import date, datetime
from html import escape
import json
import os
import sys
from pathlib import Path
import shutil
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
CHINA = ZoneInfo("Asia/Shanghai")
if __package__:
    from .ai_course import lesson_path, load_lessons, render_lesson
    from .ai_study import render as render_ai_study
    from .topics import AI_TECH, CATEGORIES, TOPICS, WINDOW_HOURS, category_for_display
else:
    from ai_course import lesson_path, load_lessons, render_lesson
    from ai_study import render as render_ai_study
    from topics import AI_TECH, CATEGORIES, TOPICS, WINDOW_HOURS, category_for_display
WEEKDAYS = "一二三四五六日"
DEFAULT_DESK = "ai-tech"
SOCIAL_DESK = "social-focus"
DESKS = ((DEFAULT_DESK, AI_TECH), *((slug, name) for slug, name in TOPICS if slug != DEFAULT_DESK),
         (SOCIAL_DESK, "社交平台焦点"))


# Pin the independent public login origin; no repository variable is required.
# This value is public; never put a family code, a secret, or a private device name here.
APPROVED_TUTOR_HOST = "pip-english-tutor.onrender.com"


def tutor_entry():
    origin = "https://" + APPROVED_TUTOR_HOST
    url = os.environ.get("TUTOR_PUBLIC_URL", origin + "/" if APPROVED_TUTOR_HOST else "")
    if not url:
        return ""
    if not APPROVED_TUTOR_HOST or url not in (origin, origin + "/", origin + "/login"):
        # Report the setting name, not its value. Keep the news publishing if misconfigured.
        print("Ignoring invalid TUTOR_PUBLIC_URL; classroom entry omitted.", file=sys.stderr)
        return ""
    return (
        f'<p><a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">'
        'AI 英语私教（家庭专用）</a><br>在独立课堂登录，和老师练习听说。</p>'
    )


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


def page_for(slug, day=None):
    if day:
        return f"{day}.html" if slug == DEFAULT_DESK else f"{day}-{slug}.html"
    return "index.html" if slug == DEFAULT_DESK else f"{slug}.html"


def edition_hours(issue):
    # Existing archives were collected with a 24-hour window.
    hours = issue.get("window_hours", 24) if issue else WINDOW_HOURS
    return hours if hours in (24, WINDOW_HOURS) else WINDOW_HOURS


def head(prefix, dated, updated, active, day=None, archive_index=False):
    links = []
    for slug, label in DESKS:
        current = ' aria-current="page"' if active == slug else ""
        href = prefix + page_for(slug) if archive_index else page_for(slug, day)
        links.append(f'<a href="{href}"{current} data-desk="{slug}">{label}</a>')
    study_current = ' aria-current="page"' if active == "study" else ""
    ai_study_current = ' aria-current="page"' if active == "ai-study" else ""
    archive_current = ' aria-current="page"' if archive_index else ""
    archive_href = "index.html" if day or archive_index else "archive/index.html"
    return f"""<header class="masthead">
<div class="issue"><strong>{dated}</strong><span>{updated}</span></div>
<a class="brand" href="{prefix}index.html">全球新闻日报 <small>THE GLOBAL BRIEF</small></a>
<div class="tag">公开来源 · 每日更新</div></header>
<nav class="edition-nav" aria-label="主导航">{"".join(links)}
<a href="{archive_href}"{archive_current}>历史归档</a><a href="{prefix}study.html"{study_current}>宝贝学习计划</a>
<a href="{prefix}ai-study.html"{ai_study_current}>AI 学习计划</a></nav>"""


def shell(title, body, prefix="", hours=WINDOW_HOURS, description=None):
    description = description or f"每日全球新闻简报，覆盖过去 {hours} 小时，附报道原文。"
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}｜全球新闻日报</title>
<meta name="description" content="{escape(description, quote=True)}">
<link rel="stylesheet" href="{prefix}assets/style.css">
<script defer src="{prefix}assets/legacy-links.js"></script></head>
<body><a class="skip" href="#main">跳到正文</a><div class="wrap">{body}
<footer><strong>全球新闻日报</strong><span>新闻更新计划：北京时间每日 07:30、19:00 · 原文以来源页面为准</span></footer>
</div></body></html>"""


def articles(items, slug):
    cat = dict(TOPICS)[slug]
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
    return f'<section class="edition-panel desk" id="{slug}" aria-labelledby="{slug}-title"><h2 id="{slug}-title">{cat}</h2>{content}</section>'


def social_focus(data_dir, edition):
    def snapshot(folder):
        path = data_dir/folder/f"{edition['date']}.json" if edition else None
        try:
            return json.loads(path.read_text(encoding="utf-8")) if path else {}
        except (OSError, ValueError):
            return {}

    digest = snapshot("social")
    xdata = snapshot("x-editorial")
    xposts = [post for post in xdata.get("posts", []) if post.get("excerpt_zh")][:2]
    posts = []
    for post in xposts + digest.get("posts", [])[:10-len(xposts)]:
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
        is_x = post["platform"] == "X"
        translation_label = ("中文摘要" if post.get("editorial_summary") else "中文节译") if is_x else "中文翻译"
        translation = (
            f'<p class="translation" lang="zh-CN"><span>{translation_label}</span> {escape(translated)}</p>'
            if translated else
            '<p class="muted">暂未生成中文翻译。</p>' if language == "en" else ""
        )
        report = safe_url(post.get("report","")) if is_x else ""
        support = (f' · <a class="origin" href="{escape(report,quote=True)}" target="_blank" rel="noopener noreferrer">'
                   f'查看{escape(post.get("report_source","来源"))}报道 ↗</a>') if report else ""
        snippet = f'<p class="social-excerpt"><span>原帖节选</span> <bdi{lang}>{excerpt}</bdi></p>'
        posts.append(f'<article><h3>{author}</h3><p class="meta">{attribution}{platform} · @{handle} · {published}（北京时间）</p>'
                     f'{snippet}{translation}'
                     f'<a class="origin" href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer" '
                     f'aria-label="查看 {author} 的原帖（新标签页）">查看原帖 ↗</a>{support}</article>')
    hours = edition_hours(digest or edition)
    notices = {
        None: "这一期尚无社交平台记录。",
        "ok": f"过去 {hours} 小时暂无符合筛选条件的公开发言。",
        "partial": "部分来源暂不可用，本期仅展示已获取的原帖。",
        "unavailable": "本期暂未取得社交平台数据。",
    }
    status = digest.get("status")
    note = f'<p class="muted">{notices.get(status, notices[None])}</p>' if not posts or status == "partial" else ""
    cards = f'<div class="social-grid">{"".join(posts)}</div>' if posts else ""
    html = ('<section class="edition-panel social" id="social-focus" aria-labelledby="social-title">'
            '<h2 id="social-title">社交平台焦点</h2>'
            '<p class="muted">从 Bluesky 和 Mastodon 的关注名单筛选公开发言。X 精选通过媒体报道发现线索，核对原帖后收录，不是账号时间线。优先关注科技高管与 AI 研究者，也覆盖国际政策、财经、科研和公共卫生。'
            '提供中文摘要或机器节译；核对的是发言出处，不代表本站已证实其内容。</p>'
            f'{note}{cards}</section>')
    return html, hours


def edition_page(data_dir, issue, slug, label, archived=False):
    day = issue["date"] if issue else None
    prefix = "../" if archived else ""
    dated = day_label(day) if day else "每日全球新闻"
    update_label = "发布时间 " if archived else "最后更新 "
    updated = update_label + stamp(issue["updated_at"], "%H:%M")+" 北京时间" if issue else "尚未发布首期"
    if slug == SOCIAL_DESK:
        content, hours = social_focus(data_dir, issue)
    else:
        content = articles(issue["items"] if issue else [], slug)
        hours = edition_hours(issue)
    heading = f"{day} 简报" if archived else "今日简报"
    back = '<a href="index.html">返回历史归档</a>' if archived else ""
    edition = f'<time datetime="{day}">{day}</time> · ' if day and not archived else ""
    html = (head(prefix, dated, updated, slug, day if archived else None)
            + f'<main id="main" class="edition-page"><div class="edition-intro"><h1>{heading}</h1>'
            + f'<p class="edition">{edition}收录最近 {hours} 小时{(" · "+back) if back else ""}</p></div>'
            + content + '</main>')
    return shell(f"{heading} · {label}", html, prefix, hours)


def write(path, html):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")


def build(data_dir, out_dir):
    tutor_link = tutor_entry()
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
    for slug, label in DESKS:
        write(out_dir/page_for(slug), edition_page(data_dir, latest, slug, label))
        for issue in editions:
            write(out_dir/"archive"/page_for(slug, issue["date"]),
                  edition_page(data_dir, issue, slug, label, archived=True))

    def visible_count(issue):
        return sum(category_for_display(item) in CATEGORIES and bool(safe_url(item.get("url", "")))
                   for item in issue["items"])

    listing = "".join(f'<li><a href="{issue["date"]}.html"><time datetime="{issue["date"]}">{issue["date"]}</time><strong>{day_label(issue["date"])}</strong><span>{visible_count(issue)} 条报道 →</span></a></li>' for issue in editions)
    body=head("../",dated,updated,None,archive_index=True)+f'<main id="main" class="archive"><div class="kicker">PAST EDITIONS</div><h1>历史归档</h1><p>按日期查看往期全球新闻简报。</p><ul class="editions">{listing or "<li>尚无往期简报。</li>"}</ul></main>'
    write(out_dir/"archive"/"index.html",shell("历史归档",body,"../"))
    hub = head("", "上海小学五四学制", "原创互动课程", "study") + f"""<main id="main" class="study-page">
<div class="kicker">小学互动课堂</div><h1>宝贝学习计划</h1>
<p>按学科选课。英语学习已开放，语文和数学留待后续扩展。</p>
<section class="study-card" aria-labelledby="english-entry"><h2 id="english-entry">英语学习</h2>
<p>一至三年级 · 可切换上下册。课内按教材逐点练，课外每个单元都有原创动画闯关。</p>
<p><a href="study-english-sync.html">教材逐点学（一至三年级）</a></p>{tutor_link}</section>
<section class="study-card" aria-label="后续学科"><h2>语文学习、数学学习</h2><p>尚未开放。</p></section>
</main>"""
    write(out_dir / "study.html", shell("宝贝学习计划", hub, description="小学分学科的互动学习入口。"))
    # The English classroom keeps its own layout and shares the newspaper's navigation.
    classroom = (ROOT / "scripts" / "bunny_classroom.html").read_text(encoding="utf-8")
    classroom_nav = head("", "上海小学五四学制", "互动英语动画", "study")
    lesson_data = (ROOT / "scripts" / "bunny_lessons.json").read_text(encoding="utf-8")
    # A JSON script element must not contain a literal opening angle bracket.
    lesson_data = lesson_data.replace("<", r"\u003c")
    classroom = classroom.replace("<!-- GLOBAL_NAV -->", classroom_nav, 1)
    write(out_dir / "study-english.html", classroom.replace("<!-- LESSON_DATA -->", lesson_data, 1))
    sync_units = []
    for book in sorted((ROOT / "scripts" / "english_sync").glob("*.json")):
        sync_units.extend(json.loads(book.read_text(encoding="utf-8")))
    # Match missions to the exact year/term/unit without altering the source textbook entries.
    missions = json.loads((ROOT / "scripts" / "english_adventures.json").read_text(encoding="utf-8"))
    keys = {f'{u["grade"]}{u["term"]}:{u["unit"]}' for u in sync_units}
    if keys != missions.keys():
        raise ValueError(f"English mission keys differ: {sorted(keys ^ missions.keys())}")
    for u in sync_units:
        u["mission"] = missions[f'{u["grade"]}{u["term"]}:{u["unit"]}']
    sync_template = (ROOT / "scripts" / "english_sync.html").read_text(encoding="utf-8")
    sync_data = json.dumps(sync_units, ensure_ascii=False).replace("<", chr(92) + "u003c")
    write(out_dir / "study-english-sync.html", sync_template.replace("<!-- COURSE_UNITS -->", sync_data, 1))
    ai_learning = head("", "从零开始", "8 周实战路线", "ai-study") + render_ai_study()
    write(out_dir/"ai-study.html", shell("AI 学习计划", ai_learning,
          description="从零开始学 AI 的八周实战路线：从提示词和 Python 到检索、评测与 AI 新闻助手。"))
    lessons = load_lessons()
    for index, lesson in enumerate(lessons, 1):
        course_head = head("", "AI 学习计划", f"第 {index} / {len(lessons)} 课", "ai-study")
        lesson_body = render_lesson(lesson, index, len(lessons))
        write(out_dir/lesson_path(index), shell(lesson["title"], course_head + lesson_body,
              description=lesson["goal"]))
    write(out_dir/".nojekyll","")


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--data-dir",type=Path,default=ROOT/"data")
    p.add_argument("--out",type=Path,default=ROOT/"dist")
    args=p.parse_args()
    build(args.data_dir,args.out)
