"""Original daily practice for Shanghai primary school, grade 2, semester 1."""
from datetime import date, datetime
from html import escape
import json
from pathlib import Path
from zoneinfo import ZoneInfo

START = date(2026, 12, 15)
BANK_SIZE = 42
SHANGHAI = ZoneInfo("Asia/Shanghai")
SOURCE = "https://edu.sh.gov.cn/xxgk2_zdgz_jcjy_04/20260810/339e915d906842caaf98736d562df96a.html"
WEEKDAYS = "一二三四五六日"


def maths(index):
    week, day = divmod(index, 7)
    if day == 0:
        rows = 4 + week % 3
        each = 6 + week // 3
        extra = 3 + week
        return ("表内乘法＋加法",
                f"手工教室摆了 {rows} 排椅子，每排 {each} 把。老师又搬来 {extra} 把。一共有多少把椅子？",
                f"{rows * each + extra} 把。",
                f"先用乘法算原有的椅子：{each}×{rows}＝{rows * each}（把）。再加搬来的 {extra} 把。")
    if day == 1:
        start, added, lent = 37+2*week, 26+week, 18+week
        return ("100 以内加减法",
                f"班级图书角原有 {start} 本书，今天又放进 {added} 本，借出去 {lent} 本。现在图书角有多少本？",
                f"{start+added-lent} 本。",
                f"先算放进书后有多少本：{start}＋{added}＝{start+added}。借出去要减，再减 {lent}。")
    if day == 2:
        total, used, given = 80+3*week, 29+week, 16+week
        return ("100 以内连减",
                f"有 {total} 张彩纸。做贺卡用掉 {used} 张，又送给隔壁班 {given} 张。还剩多少张？",
                f"{total-used-given} 张。",
                f"两次都减少。第一次后有 {total}－{used}＝{total-used} 张，再减去 {given} 张。")
    if day == 3:
        paid, pen, notebook = 50, 8+week, 14+week
        return ("购物找零",
                f"买一支 {pen} 元的笔和一本 {notebook} 元的本子，付给收银员 {paid} 元。应找回多少元？",
                f"{paid-pen-notebook} 元。",
                f"先算共花 {pen}＋{notebook}＝{pen+notebook} 元，再用付的钱减花的钱。")
    if day == 4:
        zone = ["书架", "小冠军展示台", "饮水处", "窗边", "游戏区", "画墙"][week]
        left, right = [("字卡","画本"),("黄旗","红旗"),("纸杯","水瓶"),
                       ("绿植","风铃"),("木马","滑梯"),("蓝画框","白画框")][week]
        return ("空间位置",
                f"面对{zone}，{left}在球的左边，{right}在球的右边。从右往左，三个物品怎么排？",
                f"{right}、球、{left}。",
                "先按题意确定球在中间，再记住题目要从右往左读，不是从左往右。")
    if day == 5:
        a, b, c = 11+week, 9+2*week, 7+week
        return ("分类整理与比较",
                f"班级投票：选画画的有 {a} 人，选跳绳的有 {b} 人，选唱歌的有 {c} 人。每人只投一票。选画画和唱歌的一共有多少人？他们比选跳绳的多多少人？",
                f"一共 {a+c} 人，比选跳绳的多 {a+c-b} 人。",
                f"要把两类先合起来：{a}＋{c}＝{a+c}。比较两个数量时，用较大的数减较小的数。")
    step = 3+week
    first = 7+week
    return ("找规律",
            f"小新在数卡上写了 {first}、{first+step}、{first+2*step}、{first+3*step}。如果每次都增加相同的数，接下来两个数是什么？",
            f"{first+4*step}、{first+5*step}。",
            f"相邻两个数相差 {step}。先给最后一个数加 {step}，再给得到的数加 {step}。")


def library():
    bank = json.loads(Path(__file__).with_name("study_bank.json").read_text(encoding="utf-8"))
    if any(len(bank[k]) != BANK_SIZE for k in ("cn","en")):
        raise ValueError("Study bank length mismatch")
    return [tuple({"subject": subject, "topic": topic, "question": question, "answer": answer,
                   "explanation": explanation} for subject,(topic,question,answer,explanation) in (
                       ("语文",bank["cn"][i]),("数学",maths(i)),("英语",bank["en"][i])))
            for i in range(BANK_SIZE)]


def plan(day):
    return library()[(day-START).days % BANK_SIZE]


def render(day=None):
    day = day or datetime.now(SHANGHAI).date()
    bank = library()
    cards=[]
    for card in bank[(day-START).days % BANK_SIZE]:
        subject, topic, question, answer, explanation = (
            escape(card[k]) for k in ("subject","topic","question","answer","explanation")
        )
        cards.append(f'''<article class="study-card">
<h2>{subject}</h2><p class="study-topic" data-topic>{topic}</p>
<p class="study-question" data-question>{question}</p>
<details class="study-answer"><summary>查看{subject}答案和思路</summary>
<p class="study-example" data-answer>{answer}</p><p data-explanation>{explanation}</p>
</details></article>''')
    payload=json.dumps({"start":START.isoformat(),"sets":bank},ensure_ascii=False).replace("<","\\u003c")
    display = f"{day.month}月{day.day}日 · 星期{WEEKDAYS[day.weekday()]}"
    return f'''<main id="main" class="study">
<div class="study-heading">
<p class="kicker">上海小学二年级 · 每日三题</p>
<h1>宝贝学习计划</h1>
<p class="study-subtitle">上学期 · 基础题加一点思考 · 语文、数学、英语各一道</p>
<p class="study-date"><time id="study-date" datetime="{day}">{display}</time> <span>北京时间</span></p>
<p>先做题，再看答案。建议用 10–15 分钟；遇到开放题，可以用自己的话回答。</p>
</div>
<div class="study-grid">{"".join(cards)}</div>
<p class="muted study-note">题目为原创练习。42 组轮换复习，按北京时间每天换题；不收集作答或个人信息。
<a href="{SOURCE}" target="_blank" rel="noopener noreferrer">上海市教委教材目录 ↗</a></p>
<script id="study-data" type="application/json">{payload}</script>
<script defer src="assets/study.js"></script>
</main>'''
