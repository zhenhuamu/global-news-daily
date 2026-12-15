"""Build the self-contained lesson pages for the AI study route."""
from html import escape
import json
from pathlib import Path


def load_lessons():
    return json.loads(Path(__file__).with_name("ai_lessons.json").read_text(encoding="utf-8"))


def lesson_path(number):
    return f"ai-lesson-{number:02}.html"


def render_lesson(lesson, index, total):
    e = escape
    intro = "".join(f"<h3>{e(heading)}</h3><p>{e(body)}</p>" for heading, body in lesson["concepts"])
    choices = "".join(f'<label><input type="radio" name="choice" value="{i}"><span>{e(label)}</span></label>'
                      for i, label in enumerate(lesson["choices"]))
    answer = lesson["answer"]
    fallback = e(lesson["choices"][answer] + "。" + lesson["feedback"])
    sample = f'<pre><code>{e(lesson["sample"])}</code></pre>' if index == 2 else f'<pre>{e(lesson["sample"])}</pre>'
    prev = f'<a href="{lesson_path(index-1)}">← 上一课</a>' if index > 1 else ""
    next_link = (f'<a class="cta" href="{lesson_path(index+1)}">下一课 →</a>' if index < total
                 else '<a class="cta" href="ai-study.html">回课程总览</a>')
    return f'''<main id="main" class="study ai-plan ai-lesson" data-lesson="{index:02}">
<header class="study-heading">
<a href="ai-study.html">← AI 学习计划</a>
<p class="kicker">第 {index:02} / {total:02} 课 · 约 {e(lesson["duration"])}</p>
<h1>{e(lesson["title"])}</h1><p class="study-subtitle">本课目标：{e(lesson["goal"])}</p>
<p class="ai-steps"><a href="#read">1. 读讲解</a><a href="#example">2. 看示例</a><a href="#practice">3. 自己做</a><a href="#quiz">4. 做小测</a></p>
</header>
<section class="ai-course-block" id="read" aria-labelledby="lesson-read">
<h2 id="lesson-read">1. 概念讲解</h2>{intro}</section>
<section class="ai-course-block" id="example" aria-labelledby="lesson-example">
<h2 id="lesson-example">2. 跟着做一遍</h2>
{sample}<p>{e(lesson["walkthrough"])}</p></section>
<section class="ai-course-block" id="practice" aria-labelledby="lesson-practice">
<h2 id="lesson-practice">3. 独立练习</h2>
<p>{e(lesson["exercise"])}</p>
<label class="ai-draft-label" for="lesson-draft">在这里写草稿 <span class="muted">（可选；不上传，也不保存）</span></label>
<textarea id="lesson-draft" rows="4" autocomplete="off" placeholder="先用自己的话写，再对照下面的参考做法。"></textarea>
<details class="study-answer"><summary>查看参考做法</summary><p>{e(lesson["solution"])}</p></details></section>
<section class="ai-course-block" id="quiz" aria-labelledby="lesson-quiz">
<h2 id="lesson-quiz">4. 课后小测</h2>
<div data-course-quiz data-answer="{answer}" data-explanation="{e(lesson["feedback"], quote=True)}" hidden>
<fieldset><legend>{e(lesson["question"])}</legend>{choices}</fieldset>
<button class="cta" type="button" data-check-answer>检查答案</button><p class="ai-feedback" role="status" aria-live="polite"></p></div>
<noscript><p>{e(lesson["question"])}</p>
<details class="study-answer"><summary>查看小测答案</summary><p>{fallback}</p></details></noscript></section>
<footer class="ai-course-actions">
<div><button class="cta" type="button" data-mark-complete hidden>标记本课完成</button>
<p class="muted ai-completion" role="status"></p></div>
<div class="ai-course-nav">{prev}{next_link}</div></footer>
<script defer src="assets/ai-course.js"></script>
</main>'''
