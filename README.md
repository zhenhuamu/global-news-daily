# 全球新闻日报 · The Global Brief

一个不用服务器和数据库的静态新闻站：今日要闻、按日归档、最后一次成功更新时间、每条报道的来源和原文。只收最近 72 小时的全球新闻，分国际动态、全球经济、AI 与科技三栏，每栏最多 10 条，不包含 A 股选股。

## 发布到自己的 GitHub

1. 在自己的账号下创建一个新的公开仓库，例如 `global-news-daily`。用本目录作为仓库根目录，确保隐藏的 `.github/workflows/publish.yml` 也被提交；不要提交本地密钥。
2. 仓库 **Settings → Pages → Build and deployment → Source** 选 **GitHub Actions**。
3. 打开 **Actions → Update and publish the daily brief → Run workflow**，选默认分支。首次工作流成功后，在 **Settings → Pages** 查看网址。仓库自带的工作流计划在北京时间每天 07:30 和 19:00 启动；GitHub 排队可能延迟。
4. 如果仓库规则不允许 GitHub Actions 向默认分支写入，归档提交会失败。建议使用专门的新仓库，而非更改已有项目的保护规则。

不创建占位新闻。至少有两个新闻源提供可用的近期条目，且采集、构建成功后，才保存新期次并部署。失败时保留上一版；同日在同一日期文件中更新。旧期次保存在 `data/`，不是存在浏览器缓存里。公开仓库长期（60 天）无活动可能使 GitHub 暂停定时工作流，可在 Actions 手动启用。

## 默认免费模式与可选摘要

- 不配置密钥也能自动收集、去重、分类和发布来源标题、时间及原文链接；不复制媒体正文和图片。简繁处理有赖运行环境提供 ICU 的 `uconv`。
- 如想开启逐条的简体中文短摘要，在 **Settings → Secrets and variables → Actions** 新建 **Secret** `OPENAI_API_KEY`，并在 **Variables** 新建 `OPENAI_MODEL`，填可用且支持 Structured Outputs 的模型 ID。此功能可另行产生 API 费用，和 ChatGPT 套餐分开。密钥请只在 GitHub 设置填写，不发到聊天。未配置或摘要请求失败时，照常显示标题和原文链接。采集到的导语仅在 GitHub runner 临时保存，不进入仓库或站点；AI 摘要应对照原文。
- `feeds.json` 可独立增删来源。转载条款与来源内容可能变化；站点应优先链接回原文，不转发未经授权的正文。

## 本地运行

```bash
python3 -m unittest discover -s tests -v
python3 scripts/collect.py --data-dir data
python3 scripts/build.py
python3 -m http.server 8000 --directory dist
```

访问 http://localhost:8000 。脚本使用 Python 3.12 标准库。

官方文档：[GitHub Pages 自定义工作流](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages) · [GitHub Actions 定时触发](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)。

### 社交平台焦点

每日简报另外采集 Bluesky 公共 AppView 与 Mastodon 公开账号的原帖。
`scripts/social_sources.json` 是维护名单，使用平台稳定账号 ID 固定身份。只筛选过去 72 小时的公开原创发言，
排除回复和转发，按话题与点赞/转发筛选，每名作者最多 2 条，每日最多 10 条，不足不凑数。
网站展示原语言的短节选、作者、发布时间和原帖链接，不把发言当成已核实的新闻。
数据存于 `data/social/`，随当日简报归档，不计入原有三栏新闻数量；来源故障不阻断新闻发布。
X 精选无需账号、付费 API 或密钥，不扫描时间线。

首页及历史期次默认进入「AI 与科技」。每个栏目生成独立页面，只包含该栏的内容；顶部链接切换页面，同一期归档中的切换不会回到首页。
旧的 # 栏目链接会自动转到对应页面。新闻仍按原规则每栏最多 10 条。72 小时以每次采集时间为准；历史期次保留当时的采集窗口。

社交栏目优先给经核对的科技高管和 AI 研究者留出位置，同时覆盖国际政策、经济、科研、公共卫生。
只有主题和交流量达到门槛的公开原帖才会入选，单作者最多两条。身份和职务随关注名单维护；
没有可确认的公开账号不会用镜像或同名账号代替。X 只收可核实的原帖，不用同名账号或镜像填补。

英文新闻标题、可用摘要及社交原帖节选后附中文机器翻译，保留原文和出处。
GitHub Actions 使用锁定版本和校验值的 Argos 英中模型离线翻译，无需付费 API，也不会把预览文本发送给额外的翻译服务。
翻译失败时保留原文，不阻断日更。

### X 原帖精选

每次更新从 Electrek、TechCrunch、科技新报和 Engadget 的公开 RSS 发现相关报道；
报道正文仅在发布方 robots.txt 允许时读取。亦可在 `scripts/x_editorial_leads.json` 添加
已核对的媒体线索和中文摘要。只处理关注名单的公开帖子，使用 X 官方 oEmbed 核对作者和原帖链接，
并按原帖发布时间过滤最近 72 小时。社交栏总上限仍为 10 条，其中 X 最多 2 条。
自动条目附中文节译和报道链接；没有符合条件的 X 帖子时不凑数。

### 宝贝学习计划（上海小学二年级）

`study.html` 是分科入口；`study-english.html` 是独立的上海五四制英语互动课堂，覆盖一至五年级、各可切换上下学期。上学期按新教材主题选编，下学期为主题拓展，不是整册同步教材。23 节原创课程含四幕动画、听读和三关练习，保留《小兔找球》。
每次进入默认从二年级上学期第一课开始，只在当前浏览器保留完成标记，不上传答案、不用麦克风。朗读由浏览器提供，另有文字备选。页面、课库与交互位于 `scripts/bunny_classroom.html`、`scripts/bunny_lessons.json` 与 `web/bunny-classroom.js`。语文和数学目前只预留学科位置。 一至四年级上学期已核对的 11 节含课本短句与印刷页码，五年级上学期两节当前收录的是已核对的栏目标题，未找到同版正文的课程标为原创拓展。自然拼读区参考 Oxford Phonics World 2 的短元音主题，配有独立的原创例词和听辨题。

教材逐点同步版在 `study-english-sync.html`，范围为一至三年级、按 2026 秋季／春季教材拆分册别。共用渲染器和稳定的年级、册次、单元、学习点编号，让每个学习点拥有相同的两套听读、反馈和实际任务；仅在本机记录完成标记。每册在 `scripts/english_sync/` 下独立存放，缺失版本不能用别册替换。课本短引、栏目依据与原创拓展要区分，未核印刷页码只用已核实的单元或栏目定位。

#### 可选：家庭 AI 英语私教入口

英语卡片链接到独立课堂的 HTTPS 根地址。课堂自行验证家庭身份；日报不收集家庭码、教材或录音。允许的精确主机名在 `scripts/build.py` 的 `APPROVED_TUTOR_HOST`，无需设置 GitHub 变量。将常量留空即可停用。若在本地显式提供 `TUTOR_PUBLIC_URL`，只接受这个主机的根地址或 `/login`；空值或无效值只隐藏入口，不影响其他栏目。

### AI 学习计划

`ai-study.html` 是独立的八周 AI 学习入口；八节课分别生成 `ai-lesson-01.html` 至 `ai-lesson-08.html`，每课提供分段讲解、原始示例、可编辑的站内实验、三个小测、验收清单及逐课参考资料。不需要 API、注册或安装；只有完成标记保存在当前浏览器，草稿不会保存或上传。路线与课文在 `scripts/ai_study.py`、`scripts/ai_lessons.json` 与 `scripts/ai_course_depth.json`。浏览器实验只执行 `web/ai-lab.js` 中的固定规则，不执行用户代码、不访问输入的 URL，也不依赖新闻。
