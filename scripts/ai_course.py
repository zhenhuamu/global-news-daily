"""Build the self-contained lesson pages for the AI study route."""
from html import escape
import json
from pathlib import Path


def load_lessons():
    base = json.loads(Path(__file__).with_name("ai_lessons.json").read_text(encoding="utf-8"))
    depth = json.loads(Path(__file__).with_name("ai_course_depth.json").read_text(encoding="utf-8"))
    return [dict(lesson, depth=extra) for lesson, extra in zip(base, depth, strict=True)]


def lesson_path(number):
    return f"ai-lesson-{number:02}.html"


def render_questions(questions):
    e = escape
    html = []
    for idx, q in enumerate(questions, 1):
        prompt = f'问题 {idx}：{q["question"]}'
        choices = "".join(f'<label><input type="radio" name="choice-{idx}" value="{i}"><span>{e(label)}</span></label>'
                          for i, label in enumerate(q["choices"]))
        fallback = e(q["choices"][q["answer"]] + "。" + q["feedback"])
        html.append(f'''<div class="ai-quiz-item" data-course-quiz data-answer="{q["answer"]}"
 data-explanation="{e(q["feedback"], quote=True)}" hidden>
<fieldset><legend>{e(prompt)}</legend>{choices}</fieldset>
<button class="cta" type="button" data-check-answer>检查答案</button>
<p class="ai-feedback" role="status" aria-live="polite"></p></div>
<noscript><p>{e(prompt)}</p><details class="study-answer"><summary>查看小测答案</summary><p>{fallback}</p></details></noscript>''')
    return "".join(html)


def render_lab(index, lab):
    e = escape
    options = "".join(f'<option value="{i}">{e(item[0])}</option>' for i, item in enumerate(lab["presets"]))
    # JSON values are data, not executable code; prevent closing the script tag.
    data = json.dumps(lab["presets"], ensure_ascii=False).replace("<", "\\u003c")
    return f'''<section class="ai-course-block ai-lab" id="lab" aria-labelledby="lesson-lab" data-lab="{index}">
<h2 id="lesson-lab">3. 站内实验：{e(lab["title"])}</h2>
<p>{e(lab["instructions"])}</p><p><strong>挑战：</strong>{e(lab["challenge"])}</p>
<div class="ai-lab-controls" hidden>
<label for="ai-lab-preset">试验场景</label><select id="ai-lab-preset">{options}</select>
<label for="ai-lab-input">可编辑的 JSON 输入</label>
<textarea id="ai-lab-input" rows="10" autocomplete="off" spellcheck="false"></textarea>
<div class="ai-lab-buttons"><button type="button" class="cta" data-lab-run>运行实验</button>
<button type="button" class="cta ai-secondary" data-lab-reset>还原样例</button></div>
<pre aria-label="实验输出" aria-live="polite"></pre></div>
<noscript><p>启用 JavaScript 可运行实验；也可以使用下方的独立练习手工推算。</p></noscript>
<script type="application/json">{data}</script></section>'''


PYTHON_MINI = """def make_query(topic, *terms, limit=3):
    return {"topic": topic, "terms": list(terms), "limit": limit}


keywords = ["芯片", "开源"]
options = {"limit": 2}
print(make_query("AI", *keywords, **options))
"""


def python_mini():
    return f'''<aside class="ai-side-note" id="python-star">
<h3>Python 小课：一个星号到底做了什么？</h3>
<p>先看上下文：<code>2 * 3</code> 是数字相乘，<code>[1] * 3</code> 是列表重复。下面的星号在函数定义或调用里，不是乘法。</p>
<p><code>def f(*args)</code> 在定义时收集多余的位置参数；<code>f(*items)</code> 在调用时把序列拆成多个位置参数。<code>f(**options)</code> 则把字典拆成关键字参数。位置参数与关键字参数别给同一形参重复赋值。</p>
<p>孤立的 <code>*</code> 也有用：<code>def search(query, *, top_k=3)</code> 中，<code>top_k</code> 必须写名字；<code>search("芯片", 2)</code> 会报错，<code>search("芯片", top_k=2)</code> 可以。</p>
<pre><code>{escape(PYTHON_MINI)}</code></pre>
<p>先预测输出，再试着解释：若去掉 <code>*keywords</code> 前的星号，<code>terms</code> 里会是什么？如果既显式写 <code>limit=2</code> 又传 <code>**options</code>，为什么报错？</p>
<details class="study-answer"><summary>核对星号练习</summary><p>原结果中的 terms 为 ['芯片', '开源']，limit 为 2。去掉星号，列表就作为一个位置参数传入，terms 变成 [['芯片', '开源']]。重复写 limit 会让同一关键字获得两个值，Python 抛出 TypeError。</p></details>
</aside>'''


def render_lesson(lesson, index, total):
    e = escape
    depth = lesson["depth"]
    intro = "".join(f"<h3>{e(heading)}</h3><p>{e(body)}</p>"
                    for heading, body in lesson["concepts"] + depth["sections"])
    todo = "".join(f"<li>{e(line)}</li>" for line in depth["stages"])
    checks = "".join(f"<li>{e(line)}</li>" for line in depth["check"])
    refs = "".join(f'<li><a href="{e(url, quote=True)}" target="_blank" rel="noopener noreferrer">'
                   f'{e(name)} ↗</a><p>{e(note)}</p></li>' for name, url, note in depth["refs"])
    quizzes = render_questions([lesson, *depth["more"]])
    lab = render_lab(index, depth["lab"])
    sample = f'<pre><code>{e(lesson["sample"])}</code></pre>' if index == 2 else f'<pre>{e(lesson["sample"])}</pre>'
    extra = python_mini() if index == 2 else ""
    prev = f'<a href="{lesson_path(index-1)}">← 上一课</a>' if index > 1 else ""
    next_link = (f'<a class="cta" href="{lesson_path(index+1)}">下一课 →</a>' if index < total
                 else '<a class="cta" href="ai-study.html">回课程总览</a>')
    return f'''<main id="main" class="study ai-plan ai-lesson" data-lesson="{index:02}">
<header class="study-heading">
<a href="ai-study.html">← AI 学习计划</a>
<p class="kicker">第 {index:02} / {total:02} 课 · 约 {depth["time"]} 分钟</p>
<h1>{e(lesson["title"])}</h1><p class="study-subtitle">本课目标：{e(lesson["goal"])}</p>
<ol class="ai-session">{todo}</ol>
<p class="ai-steps"><a href="#read">1. 读讲解</a><a href="#example">2. 看示例</a><a href="#lab">3. 运行实验</a><a href="#practice">4. 独立练习</a><a href="#quiz">5. 做小测</a></p>
</header>
<section class="ai-course-block" id="read" aria-labelledby="lesson-read">
<h2 id="lesson-read">1. 概念讲解</h2>{intro}</section>
<section class="ai-course-block" id="example" aria-labelledby="lesson-example">
<h2 id="lesson-example">2. 跟着做一遍</h2>
{sample}<p>{e(lesson["walkthrough"])}</p>{extra}</section>
{lab}
<section class="ai-course-block" id="practice" aria-labelledby="lesson-practice">
<h2 id="lesson-practice">4. 独立练习</h2>
<p>{e(lesson["exercise"])}</p>
<label class="ai-draft-label" for="lesson-draft">在这里写草稿 <span class="muted">（可选；不上传，也不保存）</span></label>
<textarea id="lesson-draft" rows="4" autocomplete="off" placeholder="先用自己的话写，再对照下面的参考做法。"></textarea>
<details class="study-answer"><summary>查看参考做法</summary><p>{e(lesson["solution"])}</p></details>
<h3>验收清单</h3><ul>{checks}</ul></section>
<section class="ai-course-block" id="quiz" aria-labelledby="lesson-quiz">
<h2 id="lesson-quiz">5. 课后小测</h2><p class="muted">三道题分别检查。检查后会显示解析；做完再对照上面的验收清单。</p>
{quizzes}</section>
<section class="ai-course-block" aria-labelledby="course-sources">
<h2 id="course-sources">开放资料与取舍</h2><p>以下是对应参考，站内学习不需要跳转。课文、实验数据和练习为本站原创，不转载教程正文。</p>
<ul class="ai-source-notes">{refs}</ul></section>
<footer class="ai-course-actions">
<div><button class="cta" type="button" data-mark-complete hidden>标记本课完成</button>
<p class="muted ai-completion" role="status"></p></div>
<div class="ai-course-nav">{prev}{next_link}</div></footer>
<script defer src="assets/ai-course.js"></script>
<script defer src="assets/ai-lab.js"></script>
</main>'''
