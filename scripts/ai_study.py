"""Static, eight-week AI application roadmap. No account or API is used by the page."""
from html import escape

if __package__:
    from .ai_course import lesson_path, load_lessons
else:
    from ai_course import lesson_path, load_lessons

# Each week states what to learn, what to build, and how to tell it works.
WEEKS = (
    ("认识 AI，学会验证回答",
     "区分机器学习、生成式 AI 和大语言模型；理解模型为何会编造细节。练习写清任务、输入、限制与输出格式。",
     "选三段公开新闻，把它们分别交给模型整理成「事实、出处、待核实」三栏；对比普通提问和带约束的提问。",
     "逐条从原文找证据；未提供的时间、数字或因果关系必须标成「原文未说明」。"),
    ("Python 与数据",
     "练习虚拟环境、列表和字典、读写 JSON、异常处理和基础单元测试。已有开发经验可直接做项目。",
     "用三条示例新闻写一个 Python 脚本，按链接去重，把标题、来源和时间写入 JSON。不会编程就先读教程的流程控制与数据结构。",
     "对重复项、缺字段、空输入各写一个测试。重复运行同一输入得到相同结果。"),
    ("机器学习的基本思路",
     "认识分类、训练集和测试集、过拟合；理解为什么不能只看训练成绩。",
     "用 scikit-learn 把公开示例新闻标题分成「科技 / 非科技」，比较关键词规则与简单文本分类器。",
     "拆分训练集和测试集；报告正确率，记录两条错分样例。测试结果不理想也照实记录。"),
    ("接入大模型与结构化输出",
     "理解 Token、上下文和结构化输出；掌握用量、超时和失败处理。可先用模拟响应，不必付费。",
     "做一个命令行工具：输入公开新闻片段，输出包含「简述、原文摘录、来源、待核实」的 JSON；先跑通本地示例。",
     "测试正常、超时和格式错误三种情况。有 API 时把密钥放在环境变量或服务端，不写入仓库或网页。"),
    ("用资料回答问题：检索增强生成（RAG）",
     "先做关键词检索，再理解向量检索：先找原文，再让模型基于原文回答。",
     "准备 10–20 篇可引用的公开文章或自己写的样本，先搜出最相关的三段，再生成带出处的回答。",
     "准备有答案和无答案的问题各 5 道。检查引用能否支持结论；找不到证据就明确说不知道。"),
    ("把 AI 做进应用",
     "把检索和生成包装为一个接口，处理加载中、空结果、网络失败和重试。不要让模型输出直接执行操作。",
     "做一个极简网页或 SwiftUI 界面：提问、看回答、点开出处。先接本地模拟数据，再接 Python 服务。",
     "断网或接口超时时有清楚提示；来源链接可打开；浏览器或 App 包里不含服务密钥。"),
    ("评测、成本与隐私",
     "固定题集，比较不同提示词或检索方法。把答案正确性、引用正确性、耗时与开销分别记录。",
     "用 20 个固定样例跑两版，包括没答案、来源冲突和包含无关指令的文本；把网页内容当数据，不当指令。",
     "写出一张前后对比表和三类失败案例。如果接了付费 API，记录单次开销并设置用量上限。"),
    ("做一个可演示的 AI 新闻助手",
     "把前几周串起来：读公开新闻、答问题、附出处，证据不够时不猜。",
     "用同一套样例录制一次 2 分钟演示，附简短 README，说明如何运行、使用什么数据和已知限制。",
     "让别人按 README 用模拟数据运行。演示既能答一个有证据的问题，也会拒绝一个没有证据的问题。"),
)

RESOURCES = (
    ("Python 中文教程", "https://docs.python.org/zh-cn/3/tutorial/"),
    ("scikit-learn 入门", "https://scikit-learn.org/stable/getting_started.html"),
    ("OpenAI API 快速入门（选学）", "https://developers.openai.com/api/docs/quickstart"),
)


def render():
    lessons = load_lessons()
    cards = []
    for i, (title, learn, project, check) in enumerate(WEEKS, 1):
        opened = " open" if i == 1 else ""
        cards.append(f'''<details class="study-card ai-week" data-week="{i}"{opened}>
<summary><span>第 {i} 周</span><strong>{escape(title)}</strong></summary>
<dl><dt>学什么</dt><dd>{escape(learn)}</dd>
<dt>动手做</dt><dd>{escape(project)}</dd>
<dt>如何验收</dt><dd>{escape(check)}</dd></dl>
<p class="ai-enter-row"><a href="{lesson_path(i)}">进入第 {i} 课 ↗</a><span class="muted"> · 约 {lessons[i-1]["depth"]["time"]} 分钟</span><span class="muted" data-course-status="{i:02}"></span></p></details>''')
    links = "".join(f'<li><a href="{escape(url, quote=True)}" target="_blank" rel="noopener noreferrer">'
                    f'{escape(label)} ↗</a></li>' for label, url in RESOURCES)
    return f'''<main id="main" class="study ai-plan">
<header class="study-heading">
<p class="kicker">AI 应用工程师入门 · 8 周路线</p>
<h1>AI 学习计划</h1>
<p class="study-subtitle">8 节站内实作，从提出可验证的问题、处理 Python 数据，到检索、评测和新闻助手原型。零 AI 基础可学；站内实验不用注册或购买 API。</p>
<p><a class="cta" href="ai-lesson-01.html" data-course-resume>开始第 1 课</a></p>
<p class="muted" aria-live="polite" data-course-progress></p>
<p><strong>怎么学：</strong>每课约 45–65 分钟，可以分两次学。先跟读例子，再修改实验输入、完成独立练习和三道小测。每周最后按验收清单复盘，不只看是否读完。</p>
</header>
<section class="study-card ai-start" aria-labelledby="ai-start-title">
<h2 id="ai-start-title">第一周怎么开始</h2>
<ol class="ai-first-week">
<li><strong>第 1 天 · 25 分钟：</strong>读<a href="ai-lesson-01.html#read">第 1 课讲解</a>；用公告写出「事实、出处、未知」各一项。</li>
<li><strong>第 2 天 · 25 分钟：</strong>预习<a href="ai-lesson-02.html#example">Python 列表、字典与去重</a>。先手算输出，再在实验里验证。</li>
<li><strong>第 3 天 · 25 分钟：</strong>学<a href="ai-lesson-02.html#python-star">Python 的 *、** 和关键字专用参数</a>，推演两个调用结果。已有经验可用这天加做边界样例。</li>
<li><strong>第 4 天 · 30 分钟：</strong>做<a href="ai-lesson-01.html#lab">引用查证实验</a>；依次对比真引文、结论超出原文和错误出处。</li>
<li><strong>第 5 天 · 20 分钟：</strong>交一份三行摘要：两条有据事实、一条未知。完成<a href="ai-lesson-01.html#quiz">第 1 课小测</a>，用一句话总结最容易误判的地方。</li>
</ol>
<details class="study-answer"><summary>加练：对比两种提示词</summary>
<ol><li>选一段 100–200 字的公开新闻，先问模型「请总结这段新闻」，保留答案。</li>
<li>用同一段文字重试：「只根据这段原文，列出最多三条事实。每条附对应原文短句。没有写的日期、数字和原因，标注『原文未说明』。」</li>
<li>逐条对照原文，圈出没有证据的说法。两次各错了几条？把差异写成一句笔记。</li></ol>
<p class="muted">这项是选做，可用已有聊天工具。站内正课不需要跳转。练习只用公开或自编资料。</p></details>
</section>
<section aria-labelledby="ai-weeks-title"><h2 id="ai-weeks-title">课程目录与每周加练</h2>
<div class="ai-weeks">{"".join(cards)}</div></section>
<section class="ai-resources" aria-labelledby="ai-resources-title">
<h2 id="ai-resources-title">通用参考资料（选读）</h2><ul>{links}</ul>
<p class="muted">站内练习包含全部材料，用公开或自编样例，不调用模型 API。实作任务若自行接入付费 API，先核对计费。</p></section>
<script defer src="assets/ai-course.js"></script>
</main>'''
