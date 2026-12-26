# 🎬 DramaPulse · 短剧速递

> 红果官方榜单（热播 / 新剧 / 热搜 / 预约 / 高分，可按漫剧、AI剧、真人剧筛选，带评分、简介、可直接去红果看）+ 按榜单数字对比挑选的「今日看点」（黑马 / 口碑 / 热搜反超热播 / 最受期待）+ 抖音短剧日榜 TOP100 + 短剧行业新闻 + AI 对短剧行业的影响（正面 / 负面都收）

**🌐 在线访问：[https://climb0516.github.io/short-drama/](https://climb0516.github.io/short-drama/)**

---

## 截图

**热门推荐**（旧版截图）：红果官方榜单、今日看点、抖音榜分析，下方是自动同步的 ReelShort 海外 TOP 和新上线

![热门推荐](screenshot-picks.jpg)

**AI 影响**：只收讨论 AI 如何改变短剧行业的报道，每条标注正面 / 负面 / 中性，顶部是近 7 天的舆论温度

![AI 影响](screenshot-ai.jpg)

---

## 三个栏目

| 栏目 | 内容 | 更新方式 |
|------|------|------|
| 热门推荐 | **红果官方榜单**：热播（全部 / 漫剧 / AI剧 / 真人剧各 100 部）、新剧、热搜、预约、高分，带热度、评分、收藏、题材、简介、名次升降，详情底部「▶ 在红果看」直达官网播放页。**今日看点**：对比各榜数字挑出黑马、口碑、热搜反超热播、最受期待，每类最多两部。**抖音榜**：首页留一个入口，二级页看分类与题材热度、排名飙升、今日新上榜、TOP100。**海外**：ReelShort TOP / 新上线 | 全部由爬虫自动更新，不需要人工整理 |
| 行业新闻 | 政策监管、平台、出海、数据报告、资本，中英文媒体，同一事件多家报道会合并 | 爬虫自动，每 3 小时 |
| AI 影响 | AI 给行业带来的正面影响（降本提效、产能、出海翻译、新机会）和负面影响（岗位冲击、换脸侵权、同质化、亏损泡沫），附舆论温度条 | 爬虫自动，每 3 小时 |

### 「AI 影响」怎么筛、怎么判正负

1. 标题必须提到短剧（短剧 / 微短剧 / 漫剧 / microdrama / ReelShort…）
2. 同时命中 **AI 类词**（AI、AIGC、大模型、换脸、Sora、可灵…）和 **影响类词**（冲击、取代、成本、版权、演员、编剧、泡沫、机遇…）才归入本栏；只提到 AI、没谈影响的新闻（比如某部 AI 剧上线）归入「行业新闻」，并打上 AI 标记
3. 用正面词表、负面词表统计命中数，哪边多就判哪边，持平则标中性。词表在 `scraper.py` 的 `POS_KW` / `NEG_KW`

关键词判断难免有误判，尤其是「能否取代…？」这种疑问句标题。误判多了可以改用 Claude API 分类。

---

## 技术架构

```
GitHub Actions（每 3 小时第 17 分 / 手动 dispatch / 修改 scraper.py 或 workflow 后 push）
  ↓ python scraper.py（只用标准库）
  ↓ 线程池并发（8 线程）：Google News RSS 18 条中英文查询 + ReelShort 首页
  ↓ 串行：短剧工程「短剧风向标」抖音榜（热播 TOP100 / 预约 / 口碑，前 50 部抓单剧页）
  ↓ 串行：红果短剧官网 /rank 八个榜（共 34 页，每页 20 部）→ 字段检查 → 抖音榜里不在红果榜的剧补抓红果详情页
  ↓ 新闻：classify() 分栏 + 正负面判断 → 与历史合并（保留 45 天）→ URL 去重 → dedupe() 标题相似合并
  ↓ 封面下载到 covers/c/ → 写入 data.json → commit data.json + covers/c
       ↓
GitHub Pages（index.html 读取同目录 data.json，每 10 分钟重读）
  ↓ 三个页签：热门推荐 / 行业新闻 / AI 影响
  ↓ kit 详情抽屉（#/item/hg|dj|reel|news/…）+ 列表页（#/list/hg、hot、upcoming、praise、industry、ai）
```

---

## 数据来源

| 来源 | 方式 | 每次条数 | 备注 |
|------|------|---------|------|
| 红果短剧官网 榜单 | 读榜单页内嵌的 `_ROUTER_DATA`（`content.rankList`）：`hongguoduanju.com/rank/<榜>?page=N`，robots.txt 允许 /rank、/detail | 热播四榜各 100 部、预约 100 部，新剧 / 热搜 / 高分各 60 部 | 热播 `hot-drama` / 真人 `hot-real-drama` / AI `hot-ai-drama` / 漫剧 `hot-comic-drama` / 新剧 `new-drama` / 热搜 `hot-search-drama` / 预约 `subscribe-drama` / 高分 `prestige-drama`（官网叫臻果榜） |
| 红果详情页 | 同样读 `_ROUTER_DATA`：`/detail?series_id=<id>` | 最多 40 部（`HG_EXTRA = 40`） | 只补抓抖音榜（热播前 60 + 口碑榜）里不在红果榜的剧；缓存 7 天 |
| 短剧工程「短剧风向标」 | 网页解析：`duanjugongcheng.com/cn/fengxiangbiao`（Next.js RSC 分片里的结构化数据） | 热播榜 TOP100、口碑宝藏约 20、预约榜约 30（实测） | 整理自抖音官方短剧日榜；体裁、题材、标签、热播指数、排名升降、在榜天数、题材分布 |
| 短剧工程单剧页 | 网页解析：`/cn/bangdan/ju/<slug>` | 热播榜前 50 部（`DETAIL_TOP = 50`） | 平均排名、首登日、数据解读；同一天只抓一次 |
| Google News | RSS 搜索：`news.google.com/rss/search` | 18 条查询，每条最多约 100 条（RSS 返回上限，实测 100） | 中文 `hl=zh-CN` / 英文 `hl=en-US`；行业 9 条 + AI 影响 9 条，带 `when:14d` / `when:30d` 时间窗 |
| ReelShort | 网页解析：首页 `__NEXT_DATA__` | TOP 和 New Release 两个书架各最多 12 部（实测共 20） | 海外热播，封面、集数、播放、点赞、标签 |

**增删来源 / 搜索词**：
- 新闻搜索词：`scraper.py` 的 `QUERIES` 列表，每项 `(查询串, ZH 或 EN)`，查询串可带 Google 的 `when:Nd`、`OR`
- 红果榜单：`HG_BOARDS`（`(key, URL 路径, 页数, 名称)`），字段最低占比 `HG_NEED`，补抓上限 `HG_EXTRA`
- 抖音榜：`douyin_charts()`，单剧页数量 `DETAIL_TOP`，走势 / 封面保留天数 `CHART_DAYS`
- ReelShort：`reelshort(limit=12)`
- 新增一类来源：写抓取函数，在 `main()` 里调用并往 `status` 追加一条 `{name, ok, count}`

---

## 数据处理规则

**新闻分栏 `classify(item)`**（只看标题，`has()` 对 ≤4 个字母的英文短词按词边界匹配，避免 "ai" 命中 "said"）：

1. 标题必须命中 `DRAMA_KW`（短剧、微短剧、漫剧、竖屏剧、红果、ReelShort、DramaBox、microdrama、vertical drama…），否则丢弃
2. 英文条目额外过滤：来源在 `JUNK_SOURCES_EN`（白鲸出海英文站）、标题命中 `JUNK_RE`（review / plot / cast / recap / ending explained / where to watch / episode N…，SEO 内容农场）、或没有任何 `EN_NEWS_KW`（industry、market、app、revenue、billion、funding…）+ `AI_KW` 的，丢弃
3. 同时命中 `AI_KW`（ai、aigc、大模型、数字人、sora、可灵、即梦、换脸、deepfake…）和 `IMPACT_KW`（冲击、取代、失业、编剧、降本、版权、泡沫、机遇、出海、翻译…）→ 归 `ai` 栏
   - 正负面：分别数 `POS_KW`（降本、提效、产能、机遇、红利、爆款、蓝海…）和 `NEG_KW`（冲击、取代、失业、侵权、泡沫、亏损、同质化、裁员、slop…）的命中数，多的一边胜，持平为 `neutral`；命中词前 4 个存进 `signals`
4. 否则归 `industry` 栏，按 `TOPICS` 顺序打话题：`policy`（监管、广电、备案、整治）→ `overseas`（出海、ReelShort、TikTok、美国）→ `data`（财报、营收、日活、报告、播放量）→ `capital`（融资、收购、IPO）→ `platform`（红果、抖音、快手、爱奇艺）→ 兜底 `general`；只提 AI 没谈影响的标 `ai_related: true`

**合并与去重**（`main()`）：
- 本次抓取 + 上一份 `data.json` 的 `industry` / `ai` 合并，丢掉早于 `KEEP_DAYS = 45` 天的
- 历史条目也用最新词表重新 `classify()`（词表改了会重新分栏）
- 按 URL 去重 → `dedupe()`：标题去标点后取字符二元组，`similar()` 重合度 `交集 / 较小集合 > 0.72` 视为同一事件，保留最新一条，其它来源记进 `also`（前端显示「另有 N 家报道」）
- 每栏最多 `MAX_PER_SECTION = 240` 条

**抖音榜**（`douyin_charts()`）：
- `dj_objects()` 把 `self.__next_f.push` 分片拼起来，取所有以 `{"generated_at"` 开头的 JSON 块；热播榜解析不足 50 部抛错（沿用旧数据）
- 预约榜按 `subscribe_count` 重新排序编号；口碑宝藏取 `praise_no_heat`（好评高、热度未起）
- 排名走势 `history`：`slug → {日期: 名次}`，只保留近 `CHART_DAYS = 30` 天
- 单剧页缓存 `detail` 按 `_d` 日期一天只抓一次，只保留仍在榜上的

**红果榜**（`hongguo()`）：
- `hg_num()` 把「43.1万」「7318万热度」换成整数；同一剧在多个榜的名次合并到 `ranks`
- 不按样式类名解析：官网类名会变（2026-11-11 起评分和题材丢失、2026-12-25 起整榜解析为 0，都是这个原因）
- 每页失败重试 2 次；条数不足六成，或 `HG_NEED` 里的字段（热度、评分、类型、题材、预约数…）大面积为空，判为失败。热播总榜失败时整份红果数据沿用旧的，其它榜失败时只沿用那个榜
- `base`：上一份内容不同的榜单，用来算名次升降；榜单没变时不更新，一天跑几次也不会被冲掉
- 今日看点由前端 `pickHighlights()` 从各榜现算（要避开首页已展示的剧，所以不放在爬虫里），每类最多 2 部、同系列只选一部：
  - 黑马：热播榜比上一期（`base`）升 5 名以上，或上一期不在榜、这期直接进前 30
  - 口碑：热播榜里评分 ≥ 9 且高于评分中位数，评分人数 ≥ 1 万
  - 热搜反超热播：热搜前 20，且比热播名次高 20 名以上
  - 最受期待：预约榜预约人数最多，且至少是中位数的 2 倍
- 名次走势同样只留 30 天
- 抖音榜的剧号就是红果剧集 id，所以能把两边数据按 id 合并（前端详情里同时显示红果数据和抖音日榜数据）

**封面**：红果新剧 / 热搜 / 预约 / 高分榜里没有本地封面的剧，直接用官网图片地址，不下载。其余由 `dj_cover()` 处理：源图是约两个月后过期的签名链接，下载到 `covers/c/<id>.jpg`（带 Referer，小于 2000 字节视为失败）；每次抓取后由 `clean_covers()` 对照 `data.json` / `picks.json` 的实际引用，把没有剧在用的封面和首次不被引用的日期记到 `covers/c/_unused.json`，连续 7 天没被引用才删除，重新上榜则重新计时（不看文件修改时间，因为 Actions 每次检出都会刷新它）

**容错**：任一来源失败时沿用上一份 `data.json` 对应字段，`status` 里标 `ok: false, stale: true`；红果榜失败或超过 24 小时没更新时，页面顶部的数据日期会变色提醒，workflow 在提交数据之后报红

---

## 数据结构

不用数据库，全部存成仓库里的 JSON 文件。

**data.json** 顶层：

```
{
  "updated_at": "2026-10-22T14:10:00+08:00",   北京时间，每次运行都变
  "industry":   [新闻, …],                      最多 240 条
  "ai":         [新闻, …],                      最多 240 条
  "douyin":     { date, hot, praise, upcoming, detail, history, stats },
  "hongguo":    { updated, date, fetched_at, boards, base, items, extra, history },
  "overseas":   [ReelShort 条目, …],
  "status":     [{ "name": "短剧 when:14d", "ok": true, "count": 100 }, …]
}
```

单条新闻：

```
{
  "title": "…", "url": "Google News 跳转链接", "source": "新浪网", "source_url": "https://…",
  "time": "2026-10-22T08:26:00+00:00", "lang": "zh | en",
  "section": "industry | ai",
  "topic": "policy | overseas | data | capital | platform | general",   industry 栏
  "ai_related": false,                                                   industry 栏
  "sentiment": "positive | negative | neutral",                         ai 栏
  "signals": ["爆款"],                                                   ai 栏
  "also": ["搜狐", "21财经"]                                             同一事件的其它来源
}
```

抖音榜单条（`douyin.hot[]`；`praise[]` 多 `score`，`upcoming[]` 多 `reserve` / `awaiting`）：

```
{
  "name": "剧名", "slug": "…", "id": "红果剧集 id 或 md5 前 16 位",
  "form": "AI短剧 | 漫剧 | 真人剧", "subject": "古风权谋", "tags": ["朝堂", "神医"],
  "online": "2026-10-19", "cover": "covers/c/<id>.jpg",
  "rank": 1, "heat": 7318, "change": 0, "new": false, "top10": 2, "best": 1, "trend": "爆发型", "growth": -0.09
}
```

- `douyin.detail`：`slug → { analysis, avg, first, _d }`；`douyin.history`：`slug → { 日期: 名次 }`
- `douyin.stats`：`new` / `median` / `median_change` / `top_form` / `top_form_share` / `hot_pair` / `reserve_total` / `forms[]` / `pairs[]`

红果榜（`hongguo`）：

```
{
  "updated": "10月22日",                          红果页面上的「X月X日已更新」
  "date": "2026-10-22",
  "fetched_at": "2026-12-25T20:20:37+08:00",      最近一次抓取成功的时间
  "boards": { "all", "real", "ai", "comic", "new", "search", "reserve", "prestige": [id…] },
  "base": { "all": [id…], … },                    上一份榜单，算名次升降用
  "items": { "<id>": { id, name, form, tags, cast, heat, score, scorers, fav, like, share, episodes, new, boom, desc,
                       search（热搜值）, reserve（预约人数）, expect（期待值）, online（预计上线）, ranks: { all: 1, comic: 1 }, cover } },
  "extra": { "<id>": { name, heat, score, like, fav, tags, desc, _d } },    补抓的红果详情
  "history": { "<id>": { "2026-10-22": 1 } }
}
```

ReelShort（`overseas[]`）：`title / cover / synopsis / episodes / views / likes / tags / url / shelf(top|new)`

**picks.json**（旧的每周编辑推荐，2026-12-25 起页面不再读取，文件保留）：

```
{
  "updated_at": "2026-10-20", "period": "2026 年 10 月第 3 周", "summary": "本周风向",
  "items": [{ "title", "kind": "ai | live", "form", "platform", "cover", "genre": [], "heat",
              "rank_note", "synopsis", "why_hot", "sources": [{ "name", "url" }] }],
  "notes": "数据口径说明"
}
```

**历史 / 快照**：新闻靠每次与上一份 `data.json` 合并累积（45 天）；榜单名次走势存在 `douyin.history` / `hongguo.history`（30 天）；git 历史里每次提交就是一份完整快照。

---

## 前端

**kit 详情抽屉 / 列表页**：点任意条目，电脑上从右侧滑出详情抽屉，手机上从底部升起；地址同步成 `#/item/<类型>/<id>`，列表页是 `#/list/<key>`。地址可以直接分享，打开分享链接会直接弹出详情；条目已下榜 / 过期时弹出「这条内容已不在当前数据里」的提示。

列表页是新开的一层：从右侧滑入盖在首页上，返回时滑走；首页一直在底下不动，滚动位置不变。在列表里点开的详情盖在这一层之上；直接打开列表链接时不播进场动画；安卓手机可从左边缘右滑返回（iOS 用系统自带手势）。

| 类型 | 地址 | 内容 |
|------|------|------|
| 红果榜剧 | `#/item/hg/<红果剧集 id>` | 红果数据（各榜名次、热度、评分、收藏、点赞）、简介、抖音日榜数据、红果名次走势、同类在榜 |
| 抖音榜剧 | `#/item/dj/<slug>` | 今日排名、较昨日、在榜天数、连续前十、平均排名、首次上榜、排名走势、数据解读、同题材在榜；剧号是红果 id 时合并红果数据 |
| ReelShort | `#/item/reel/<book_id>` | 集数、播放、点赞、英文简介、同榜热播 |
| 新闻 | `#/item/news/<url 哈希>` | 话题 / 情绪、信号词、同时报道的媒体、同话题或同情绪的其它报道 |

| 列表 key | 地址参数 |
|----------|----------|
| `hg` 红果官方榜单 | `b`：hot / new / search / reserve / prestige；`f`：comic / ai / real；`tag`：题材；`sort`：rank / heat / score / move / search / reserve / online / fav / like（按榜显示可用项） |
| `douyin` 抖音短剧日榜分析 | — （分类与题材、热门组合、飙升、新上榜；首页入口和「完整榜单」页签都到这里） |
| `reel` 海外 ReelShort | — （TOP + 新上线） |
| `hot` 抖音短剧热播榜 | `form`：AI短剧 / 漫剧 / 真人剧；`subject`：题材；`tag`：标签；`new=1`：今日新上榜；`sort`：rank / rise / days / heat |
| `upcoming` 预约榜 | — |
| `praise` 口碑宝藏 | — |
| `industry` 行业新闻 | `topic`：policy / overseas / data / capital / platform / general；`sort`：new / hot |
| `ai` AI 影响 | `senti`：positive / negative / neutral；`sort`：new / hot |

**本项目特有**：
- 三个页签（热门推荐 / 行业新闻 / AI 影响），页签、主题存 `localStorage`（前缀 `dp:`）
- 热门推荐页顺序：数据日期 → 榜首大卡 → 红果五个榜切换 + 类型筛选（榜首之外的前十名：五部带封面、五部一行文字）→ 今日看点 → 抖音日榜入口 → 海外 TOP 5；侧栏是预约榜里的「即将上线」
- 首页去重：`homePlan()` 按上面的顺序分配，前面出现过的剧后面不再放，切换榜单后重新计算
- 「▶ 在红果看」直达 `hongguoduanju.com/player/<id>`
- 排名走势小图 `rankSpark()`
- AI 影响页顶部近 7 天舆论温度条
- `⌘K` 搜索，每 10 分钟自动重读 `data.json`（`cache: 'no-cache'`）

---

## 本地运行

```
python3 scraper.py                     # 抓取一次，更新 data.json 和 covers/c/
python3 -m http.server 8799            # 浏览器打开 http://localhost:8799
```

- 依赖：只用 Python 标准库（workflow 用 Python 3.12），无需 `pip install`
- 环境变量：无
- 直接双击 `index.html`（file://）读不到 JSON，必须通过 HTTP 服务打开

---

## 自动更新机制

| 触发方式 | 时机 |
|---------|------|
| GitHub Actions 定时任务 | `cron: '17 */3 * * *'` = UTC 每 3 小时第 17 分 = **北京时间 02:17 / 05:17 / 08:17 / 11:17 / 14:17 / 17:17 / 20:17 / 23:17**（高峰期可能延迟） |
| 修改爬虫后 push | push 到 main 且改动了 `scraper.py` 或 `.github/workflows/scrape.yml` 时，约 1-2 分钟后触发 |
| GitHub Actions 手动 dispatch | 按需触发（Actions → Drama News Scraper → Run workflow） |
| 页面自动刷新 | 已打开的页面每 10 分钟重读 `data.json` |

- **心跳**：没有单独的 `last_*.txt`；`data.json` 的 `updated_at` 每次运行都变，所以每次都会产生 `data: update drama news …` 提交，仓库保持活跃
- **60 天停用**：仓库 60 天没有提交时 GitHub 会自动停用定时任务（需在 Actions 页面重新启用）；正常每 3 小时一次提交不会触发停用，但一旦被停用就不再有新提交，需要手动启用
- 提交前 `git pull --rebase`，避免和手动 push 冲突；`concurrency: scrape` 不取消正在运行的任务

---

## 文件

| 文件 | 说明 |
|------|------|
| `index.html` | 单页前端（含内联 kit 组件），深色 / 浅色主题，手机适配，⌘K 搜索 |
| `scraper.py` | 红果榜 + 抖音榜 + 新闻 + ReelShort 抓取、分类、去重 |
| `covers/c/` | 红果 / 抖音榜单封面（爬虫维护，连续 7 天没被引用自动删除，记录在 `_unused.json`） |
| `covers/*.jpg` | 旧编辑推荐的封面（页面不再使用，保留） |
| `data.json` | 爬虫输出（自动提交） |
| `picks.json` | 旧编辑推荐（页面不再读取，保留） |
| `.github/workflows/scrape.yml` | 定时任务 |
