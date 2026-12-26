# Created by 青云 on 2026/10/20.
"""DramaPulse 数据抓取：国内短剧榜单 / 短剧行业新闻 / AI 对短剧行业的影响 / ReelShort 海外热播。只用标准库。"""
import hashlib, html, json, re, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path

ROOT = Path(__file__).parent
DATA_FILE = ROOT / "data.json"
CST = timezone(timedelta(hours=8))
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/128.0 Safari/537.36")
KEEP_DAYS = 45          # 新闻保留天数（与历史数据合并后裁剪）
MAX_PER_SECTION = 240

# ── 搜索词 ───────────────────────────────────────────────
ZH = dict(hl="zh-CN", gl="CN", ceid="CN:zh-Hans")
EN = dict(hl="en-US", gl="US", ceid="US:en")
QUERIES = [
    # 行业
    ("短剧 when:14d", ZH), ("微短剧 when:14d", ZH), ("短剧 平台 when:14d", ZH),
    ("短剧 出海 when:14d", ZH), ("红果短剧 when:14d", ZH), ("短剧 监管 OR 广电总局 when:30d", ZH),
    ("microdrama OR micro-drama when:14d", EN), ("\"vertical drama\" OR \"short drama\" app when:14d", EN),
    ("ReelShort OR DramaBox when:14d", EN),
    # AI 影响
    ("AI短剧 when:30d", ZH), ("AI漫剧 when:30d", ZH), ("AIGC 短剧 when:30d", ZH),
    ("AI 短剧 演员 OR 编剧 OR 从业者 when:30d", ZH), ("AI 短剧 成本 OR 降本 OR 效率 when:30d", ZH),
    ("AI 短剧 版权 OR 侵权 OR 换脸 when:30d", ZH), ("AI 短剧 冲击 OR 取代 OR 失业 when:30d", ZH),
    ("AI microdrama OR \"AI-generated\" vertical drama when:30d", EN),
    ("generative AI microdrama actors OR jobs OR cost when:30d", EN),
]

# ── 词表 ────────────────────────────────────────────────
DRAMA_KW = ["短剧", "微短剧", "漫剧", "竖屏剧", "小程序剧", "红果", "reelshort", "dramabox", "shortmax",
            "goodshort", "flextv", "microdrama", "micro-drama", "micro drama", "vertical drama",
            "short drama", "short-form drama", "vertical series", "minidrama", "mini-drama"]
AI_KW = ["ai", "aigc", "人工智能", "大模型", "生成式", "数字人", "虚拟人", "sora", "可灵", "即梦", "seedance",
         "veo", "换脸", "deepfake", "generative", "智能体", "agent", "算法生成", "ai生成", "ai-generated"]
IMPACT_KW = ["冲击", "影响", "取代", "替代", "代替", "失业", "饭碗", "岗位", "从业者", "演员", "编剧", "剪辑",
             "降本", "成本", "效率", "提效", "产能", "工业化", "门槛", "版权", "侵权", "授权", "换脸", "肖像",
             "监管", "规范", "整治", "下架", "同质化", "泡沫", "亏损", "赚钱", "盈利", "红利", "机遇", "挑战",
             "风险", "争议", "困境", "隐忧", "焦虑", "变革", "颠覆", "重塑", "洗牌", "变局", "抢人", "转型",
             "出海", "翻译", "配音", "彩票", "真香", "保护", "值得", "灾", "未来",
             "jobs", "job", "replace", "actor", "actors", "writer", "writers", "cost", "cheap", "copyright",
             "impact", "disrupt", "reshap", "transform", "upend", "layoff", "threat", "union", "sag-aftra", "lawsuit", "backlash", "future"]
POS_KW = ["降本", "增效", "提效", "效率", "产能", "机遇", "红利", "赋能", "助力", "突破", "新岗位", "降低门槛",
          "门槛降低", "门槛低", "翻译", "配音", "增长", "繁荣", "新机会", "新业态", "点亮", "多快好省", "真香",
          "爆火", "爆款", "破圈", "蓝海", "普惠", "创新", "释放", "加速", "开辟", "扶持", "有奔头", "拥抱",
          "扩容", "规模化", "盈利", "成本降至", "成本砍", "砍掉", "压到", "降至", "省钱",
          "boost", "opportunity", "cheaper", "growth", "faster", "democratiz", "unlock", "boom"]
NEG_KW = ["冲击", "取代", "替代", "代替", "失业", "饭碗", "侵权", "之争", "争议", "换脸", "泡沫", "亏损",
          "不再赚钱", "同质化", "粗制滥造", "劣质", "低质", "整治", "下架", "风险", "隐忧", "焦虑", "困境",
          "危机", "灾", "抵制", "压价", "裁员", "降薪", "失守", "乱象", "滥用", "保护", "警惕", "割韭菜",
          "烧心", "牛马", "截胡", "难赚钱", "困局", "盗脸", "搬运", "转行", "没戏拍", "跑量", "零收入", "内卷",
          "deepfake", "threat", "replace", "layoff", "lawsuit", "backlash", "slop", "job losses", "strike",
          "concern", "fear", "worry"]

# 行业新闻细分标签
TOPICS = [
    ("policy", ["监管", "广电", "总局", "政策", "规范", "备案", "整治", "下架", "审核", "标准", "regulat"]),
    ("overseas", ["出海", "海外", "reelshort", "dramabox", "shortmax", "goodshort", "tiktok", "美国", "东南亚",
                  "overseas", "global", "us market", "hollywood"]),
    ("data", ["财报", "营收", "收入", "用户", "日活", "月活", "规模", "数据", "报告", "榜", "周报", "播放量",
              "亿元", "revenue", "downloads", "billion", "million", "report"]),
    ("capital", ["融资", "投资", "收购", "上市", "ipo", "股价", "并购", "funding", "raises", "acquir", "valuation"]),
    ("platform", ["红果", "抖音", "快手", "腾讯", "爱奇艺", "优酷", "芒果", "番茄", "字节", "平台", "app"]),
]


def fetch(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "ignore")


def clean(text, n=220):
    text = html.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    text = re.sub(r"\s+", " ", text).strip()
    return text[:n] + ("…" if len(text) > n else "")


def has(text, words):
    t = text.lower()
    hits = []
    for w in words:
        # 英文短词按词边界匹配，避免 "ai" 命中 "said"
        if re.fullmatch(r"[a-z\-]{1,4}", w):
            if re.search(rf"(?<![a-z]){re.escape(w)}(?![a-z])", t):
                hits.append(w)
        elif w in t:
            hits.append(w)
    return hits


# ── Google News RSS ─────────────────────────────────────
def google_news(query, region):
    params = dict(q=query, **region)
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(params)
    root = ET.fromstring(fetch(url))
    items = []
    for it in root.iter("item"):
        title = it.findtext("title") or ""
        src_el = it.find("source")
        source = (src_el.text or "").strip() if src_el is not None else ""
        if source and title.endswith(" - " + source):
            title = title[: -len(source) - 3]
        try:
            ts = parsedate_to_datetime(it.findtext("pubDate")).astimezone(timezone.utc)
        except Exception:
            continue
        items.append({
            "title": html.unescape(title).strip(),
            "url": it.findtext("link") or "",
            "source": source,
            "source_url": src_el.get("url", "") if src_el is not None else "",
            "time": ts.isoformat(),
            "lang": "zh" if region is ZH else "en",
        })
    return items


# 英文 SEO 内容农场标题（剧集测评/剧情/在哪看）
JUNK_RE = re.compile(r"\b(reviews?|plot|cast|recap|ending|explained|full episodes?|watch|free|worth|"
                     r"cost per episode|how much|where to|coins?|season \d|episode \d)\b", re.I)

JUNK_SOURCES_EN = {"白鲸出海"}  # 其英文站是剧集 SEO 页
# 英文条目必须带行业语义，过滤只有剧名的标题
EN_NEWS_KW = ["industry", "market", "app", "apps", "platform", "studio", "studios", "startup", "company",
              "hollywood", "investor", "investors", "revenue", "billion", "million", "users", "downloads",
              "deal", "launch", "launches", "boom", "rise", "growth", "streaming", "streamer", "netflix",
              "tiktok", "youtube", "china", "chinese", "format", "audience", "business", "funding", "raises",
              "acquire", "acquires", "trend", "craze", "genre", "producers", "creators", "series", "bet"]


def classify(item):
    text = item["title"]
    if not has(text, DRAMA_KW):
        return None
    if item.get("lang") == "en" and (item.get("source") in JUNK_SOURCES_EN or JUNK_RE.search(text)
                                     or not has(text, EN_NEWS_KW + AI_KW)):
        return None
    ai_hits = has(text, AI_KW)
    impact_hits = has(text, IMPACT_KW)
    if ai_hits and impact_hits:
        pos, neg = has(text, POS_KW), has(text, NEG_KW)
        item["section"] = "ai"
        item["sentiment"] = "positive" if len(pos) > len(neg) else "negative" if len(neg) > len(pos) else "neutral"
        item["signals"] = sorted(set(pos + neg))[:4]
    else:
        item["section"] = "industry"
        item["topic"] = next((k for k, kws in TOPICS if has(text, kws)), "general")
        item["ai_related"] = bool(ai_hits)
    return item


# ── 去重 ────────────────────────────────────────────────
def norm(t):
    return re.sub(r"[\s\W_]+", "", t.lower())


def bigrams(s):
    return {s[i:i + 2] for i in range(len(s) - 1)}


def similar(a, b):
    a, b = bigrams(norm(a)), bigrams(norm(b))
    if not a or not b:
        return False
    return len(a & b) / min(len(a), len(b)) > 0.72


def dedupe(items):
    out = []
    for it in sorted(items, key=lambda x: x["time"], reverse=True):
        dup = next((o for o in out if similar(o["title"], it["title"])), None)
        if dup:
            dup.setdefault("also", [])
            if it["source"] and it["source"] != dup["source"] and it["source"] not in dup["also"]:
                dup["also"].append(it["source"])
            continue
        out.append(it)
    return out


# ── ReelShort 海外热播 ──────────────────────────────────
def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def reelshort(limit=12):
    page = fetch("https://www.reelshort.com/")
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', page, re.S)
    info = json.loads(m.group(1))["props"]["pageProps"]["fallback"]["/api/ms/hall/webInfo"]
    shelves = {s.get("bookshelf_name", ""): s.get("books", []) for s in info["bookShelfList"]}
    out = []
    for shelf in ("TOP", "New Release"):
        for b in shelves.get(shelf, [])[:limit]:
            out.append({
                "title": b["book_title"],
                "cover": b.get("book_pic", ""),
                "synopsis": clean(b.get("special_desc", ""), 200),
                "episodes": b.get("chapter_count"),
                "views": b.get("read_count", 0),
                "likes": b.get("collect_count", 0),
                "tags": [t["tag_name"] for t in b.get("theme_list", [])][:4],
                "url": f"https://www.reelshort.com/episodes/episode-1-{slugify(b['book_title'])}-"
                       f"{b['book_id']}-{b.get('chapter_id', '')}?play_time=1",
                "shelf": "top" if shelf == "TOP" else "new",
            })
    return out


# ── 国内短剧榜单：短剧工程「短剧风向标」（整理自抖音官方短剧日榜），页面服务端渲染的结构化数据 ──
DJ = "https://www.duanjugongcheng.com"
CHART_COVERS = ROOT / "covers" / "c"          # 榜单封面（源图是两个月后过期的签名链接，下载到本地）
COVER_LOG = CHART_COVERS / "_unused.json"       # 没有剧在用的封面：文件名 -> 首次不再被引用的日期
COVER_DAYS = 7                                 # 封面连续多少天没被引用就删除
CHART_DAYS = 30                                # 排名走势保留天数
DETAIL_TOP = 50                                # 热播榜前 50 抓单剧页（历史最高、平均排名、数据解读）


def dj_objects(page):
    """Next.js RSC 分片拼起来，取出所有以 generated_at 开头的数据块。"""
    chunks = re.findall(r'self\.__next_f\.push\(\[1,"(.*?)"\]\)', page, re.S)
    big = "".join(json.loads('"' + c + '"') for c in chunks)
    dec, out = json.JSONDecoder(), []
    for m in re.finditer(r'\{"generated_at"', big):
        try:
            out.append(dec.raw_decode(big[m.start():])[0])
        except ValueError:
            pass
    return out


def dj_cover(url, key):
    """下载封面到 covers/c/<key>.jpg，返回相对路径；已有就不再下。"""
    if not url:
        return ""
    CHART_COVERS.mkdir(parents=True, exist_ok=True)
    f = CHART_COVERS / f"{key}.jpg"
    if not f.exists():
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": DJ + "/"})
            with urllib.request.urlopen(req, timeout=15) as r:
                body = r.read()
            if len(body) < 2000:
                return ""
            f.write_bytes(body)
        except Exception:
            return ""
    return f"covers/c/{key}.jpg"


def clean_covers(days=COVER_DAYS):
    """删掉连续 days 天没被 data.json / picks.json 引用的榜单封面。
    按引用记录日期，不看文件修改时间：Actions 每次检出都会把修改时间刷新成当天。返回 (删除张数, 字节数)。"""
    text = "".join(f.read_text("utf-8") for f in (DATA_FILE, ROOT / "picks.json") if f.exists())
    used = set(re.findall(r"covers/c/([^\"/\\]+\.jpg)", text))
    if not used:                                   # 一张都没引用，多半是数据异常，不清理
        return 0, 0
    try:
        log = json.loads(COVER_LOG.read_text("utf-8"))
    except (OSError, ValueError):
        log = {}
    today = datetime.now(CST).date()
    cut, left, n, size = (today - timedelta(days=days)).isoformat(), {}, 0, 0
    for f in sorted(CHART_COVERS.glob("*.jpg")):
        if f.name in used:                         # 重新上榜的会从记录里去掉，下次重新计时
            continue
        since = log.get(f.name, today.isoformat())
        if since <= cut:
            n, size = n + 1, size + f.stat().st_size
            f.unlink()
        else:
            left[f.name] = since
    CHART_COVERS.mkdir(parents=True, exist_ok=True)
    COVER_LOG.write_text(json.dumps(left, indent=0) + "\n", "utf-8")
    return n, size


def dj_item(x):
    key = x.get("book_id") or hashlib.md5((x.get("slug") or x.get("drama_name", "")).encode()).hexdigest()[:16]
    tags = x.get("display_tags") or [s for s in (x.get("tags") or "").split(",") if s]
    return {"name": x.get("drama_name", ""), "slug": x.get("slug", ""), "id": str(key),
            "form": x.get("genre_type_label") or x.get("genre") or "", "subject": x.get("subject") or "", "tags": tags[:6],
            "online": x.get("online_date") or "", "cover": dj_cover(x.get("cover_url"), key)}


def dj_detail(slug):
    """单剧页：历史最高、平均排名、首登日、数据解读。"""
    t = fetch(f"{DJ}/cn/bangdan/ju/{slug}", timeout=20)
    txt = re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S)
    lines = [l.strip() for l in html.unescape(re.sub(r"<[^>]+>", "\n", txt)).split("\n") if l.strip()]
    out = {}
    for i, l in enumerate(lines[:-1]):
        if l == "数据解读" and "analysis" not in out:
            out["analysis"] = lines[i + 1][:600]
        elif l == "平均排名" and "avg" not in out:
            out["avg"] = lines[i + 1]
    first = re.search(r"首登日 (\d{4})年(\d+)月(\d+)日", " ".join(lines))
    if first:
        out["first"] = f"{first.group(1)}-{int(first.group(2)):02d}-{int(first.group(3)):02d}"
    return out


def douyin_charts(old):
    objs = dj_objects(fetch(f"{DJ}/cn/fengxiangbiao", timeout=30))
    board = next(o for o in objs if o.get("rankings") and o.get("board_label"))
    cross = next((o for o in objs if o.get("cross")), {})
    reserve = next((o for o in objs if "total_reserve" in o), {})
    date = board.get("date") or datetime.now(CST).date().isoformat()

    hot = []
    for x in board["rankings"]:
        it = dj_item(x)
        it.update({"rank": x.get("rank"), "heat": x.get("total_views"), "change": x.get("rank_change"),
                   "new": bool(x.get("is_new_in_week")),             # change_type 是抖音原字段（3 = 持平），新上榜看这个 "days": x.get("days_on_list"),
                   "top10": x.get("streak_top10"), "best": x.get("best_rank_window"), "trend": x.get("chart_type") or "",
                   "growth": x.get("growth")})
        hot.append(it)
    if len(hot) < 50:
        raise ValueError(f"热播榜只解析到 {len(hot)} 部")
    # 口碑宝藏：好评分高、热度还没起来
    praise = []
    for x in (cross.get("cross") or {}).get("praise_no_heat") or []:
        it = dj_item(x)
        it.update({"rank": x.get("rank"), "score": x.get("metric_value")})
        praise.append(it)
    # 预约榜：还没上线的新剧，按预约人数
    upcoming = []
    for i, x in enumerate(sorted(reserve.get("top") or [], key=lambda x: -(x.get("subscribe_count") or 0))):
        it = dj_item(x)                                   # 原站 rank 含已上线的剧，这里按预约人数重新编号
        it.update({"rank": i + 1, "reserve": x.get("subscribe_count"), "awaiting": bool(x.get("is_awaiting"))})
        upcoming.append(it)

    prev = old.get("douyin") or {}
    cache = dict(prev.get("detail") or {})            # 单剧页一天只抓一次
    for it in hot[:DETAIL_TOP]:
        c = cache.get(it["slug"])
        if it["slug"] and (not c or c.get("_d") != date):
            try:
                cache[it["slug"]] = {**dj_detail(it["slug"]), "_d": date}
                time.sleep(0.4)
            except Exception as e:
                print("  dj detail fail", it["name"], e)
    live = {it["slug"] for it in hot + praise + upcoming}
    cache = {k: v for k, v in cache.items() if k in live}

    hist = dict(prev.get("history") or {})            # 排名走势：slug -> {日期: 名次}
    for it in hot:
        hist.setdefault(it["slug"], {})[date] = it["rank"]
    cut = (datetime.fromisoformat(date) - timedelta(days=CHART_DAYS)).date().isoformat()
    hist = {k: {d: r for d, r in v.items() if d >= cut} for k, v in hist.items()}
    hist = {k: v for k, v in hist.items() if v}

    ins = board.get("insights") or {}
    return {"date": date, "hot": hot, "praise": praise, "upcoming": upcoming, "detail": cache, "history": hist,
            "stats": {"new": ins.get("new_dramas_count"), "median": ins.get("weekly_views_median"), "median_change": ins.get("median_change"),
                      "top_form": ins.get("top_genre"), "top_form_share": ins.get("top_genre_share"),
                      "hot_pair": (ins.get("hottest_pair") or {}).get("label"), "reserve_total": reserve.get("total_reserve"),
                      "forms": [{"form": g.get("genre"), "count": g.get("count")} for g in board.get("genre_distribution") or []],
                      "pairs": [{"label": p.get("label") or "+".join(p.get("tags") or []), "count": p.get("count")}
                                for p in ((board.get("cooccurrence") or {}).get("pairs") or [])[:10]]}}


# ── 红果短剧官网（hongguoduanju.com）官方榜单：读页面内嵌的 _ROUTER_DATA（不依赖样式类名），robots.txt 允许 /rank、/detail ──
HG = "https://hongguoduanju.com"
HG_BOARDS = [  # (key, URL 路径, 页数, 名称)，每页 20 部
    ("all", "hot-drama", 5, "热播榜"), ("real", "hot-real-drama", 5, "真人剧热播榜"),
    ("ai", "hot-ai-drama", 5, "AI剧热播榜"), ("comic", "hot-comic-drama", 5, "漫剧热播榜"),
    ("new", "new-drama", 3, "新剧榜"), ("search", "hot-search-drama", 3, "热搜榜"),
    ("reserve", "subscribe-drama", 5, "预约榜"), ("prestige", "prestige-drama", 3, "高分榜"),
]
HG_FORMS = ("漫剧", "AI剧", "真人剧")
HG_FORM_OF = {"real": "真人剧", "ai": "AI剧", "comic": "漫剧"}      # 分类榜页面里不再标类型，按榜名补上
HG_EXTRA = 40                                  # 抖音榜里不在红果榜的剧，补抓红果详情页（评分、简介）的上限
# 每个榜哪些字段必须大面积有值（字段 -> 最低占比），低于就判为官网改版 / 数据异常，不写入
HG_NEED = {"all": {"heat": .9, "score": .5, "form": .9, "tags": .8}, "real": {"heat": .9, "tags": .8}, "ai": {"heat": .9, "tags": .8},
           "comic": {"heat": .9, "tags": .8}, "new": {"heat": .9, "form": .9}, "search": {"search": .9, "form": .9},
           "reserve": {"reserve": .9, "form": .9}, "prestige": {"score": .9, "form": .9}}


def hg_num(s):
    """「43.1万」→ 431000；「7318万热度」→ 73180000。"""
    m = re.search(r"([\d.]+)\s*(万|亿)?", s or "")
    if not m:
        return None
    return round(float(m.group(1)) * {"万": 1e4, "亿": 1e8}.get(m.group(2), 1))


def hg_page(url, key):
    """取页面内嵌数据里带 key 的那一块；超时 / 503 / 数据缺失时重试两次。返回 (数据块, 页面源码)。"""
    for i in range(3):
        try:
            t = fetch(HG + url, timeout=25)
            m = re.search(r"_ROUTER_DATA\s*=\s*(?=\{)", t)
            if not m:
                raise ValueError("页面里没有 _ROUTER_DATA")
            loader = json.JSONDecoder().raw_decode(t[m.end():])[0].get("loaderData") or {}
            for v in loader.values():
                if isinstance(v, dict):
                    c = v.get("content") if isinstance(v.get("content"), dict) else v
                    if key in c:
                        return c, t
            raise ValueError(f"_ROUTER_DATA 里没有 {key}")
        except Exception:
            if i == 2:
                raise
            time.sleep(3 * (i + 1))


def hg_score(s):
    v = float((re.search(r"[\d.]+", str(s or "")) or ["0"])[0])
    return v or None


def hg_item(x, key):
    raw = [str(t).strip() for t in x.get("tags") or [] if str(t).strip()]
    form = next((t for t in raw if t in HG_FORMS), HG_FORM_OF.get(key, ""))
    rest = [t for t in raw if t not in HG_FORMS]          # 形如 ["玄幻", "陈极 · 林琅天"]：题材在前，角色 / 演员在后
    cast = rest.pop() if len(rest) > 1 or (rest and " · " in rest[0]) else ""
    st = x.get("statusTags") or []
    it = {"id": str(x["id"]), "name": x.get("title") or "", "form": form, "tags": rest, "cast": cast,
          "heat": hg_num(x.get("heatText")), "score": hg_score(x.get("scoreText")), "scorers": hg_num(x.get("scoreCountText")),
          "fav": hg_num(x.get("favoriteText")), "like": hg_num(x.get("likeText")), "share": hg_num(x.get("shareText")),
          "episodes": x.get("episodeCount") or None, "new": "新剧" in st, "boom": "爆剧" in st,
          "desc": (x.get("description") or "").strip()[:500]}
    if key == "search":
        it["search"] = hg_num(x.get("primaryMetricText"))
    if key == "reserve":
        it.update({"reserve": hg_num(x.get("subscribeText")), "expect": hg_num(x.get("primaryMetricText")),
                   "online": x.get("expectedPublishText") or ""})
    return it


def hg_board(key, path, pages):
    """抓一个榜：返回 [(条目, 封面地址)…] 和页面标注的更新日。字段大面积缺失时抛错。"""
    rows, updated, seen = [], "", set()
    for page in range(1, pages + 1):
        c, t = hg_page(f"/rank/{path}" + (f"?page={page}" if page > 1 else ""), "rankList")
        upd = re.search(r"(\d+月\d+日)已更新", t)
        updated = updated or (upd.group(1) if upd else "")
        for x in c["rankList"] or []:
            if str(x.get("id")) not in seen and x.get("title"):
                seen.add(str(x["id"]))
                rows.append((hg_item(x, key), x.get("cover") or ""))
        time.sleep(0.5)
    if len(rows) < pages * 20 * 0.6:
        raise ValueError(f"只解析到 {len(rows)} 部")
    for f, least in HG_NEED[key].items():
        got = sum(1 for it, _ in rows if it.get(f)) / len(rows)
        if got < least:
            raise ValueError(f"字段 {f} 只有 {got:.0%} 有值")
    return rows, updated


def hg_detail(sid):
    """红果详情页：给抖音榜里不在红果榜的剧补评分、点赞、收藏、标签、简介。"""
    c, _ = hg_page(f"/detail?series_id={sid}", "seriesDetail")
    d, s = c["seriesDetail"] or {}, c.get("seriesSocialInfo") or {}
    if not d.get("series_name"):
        raise ValueError("详情页没有剧名")
    return {"name": d["series_name"], "heat": hg_num(str((s.get("hot_score_data") or {}).get("score") or "")),
            "score": hg_score(s.get("rating")), "scorers": hg_num(str(s.get("rating_count") or "")),
            "like": hg_num(str(s.get("series_like_count") or "")), "fav": hg_num(str(s.get("series_favorite_count") or "")),
            "tags": [str(t) for t in d.get("tags") or []][:6], "desc": (d.get("series_intro") or "").strip()[:500]}


def hg_highlights(hg):
    """今日看点：全部由官方榜单数字生成，不写任何榜单里没有的内容。"""
    items, boards, used, out = hg["items"], hg["boards"], set(), []
    pos = {k: {sid: i + 1 for i, sid in enumerate(v)} for k, v in boards.items()}
    wan = lambda n: f"{n / 1e8:.1f}亿" if n >= 1e8 else f"{n / 1e4:.1f}".rstrip("0").rstrip(".") + "万" if n >= 1e4 else str(n)
    hot = lambda sid: f"热播榜第 {pos['all'][sid]} 名" if sid in pos.get("all", {}) else ""

    def add(kind, label, sids, why, n=3):
        for sid in sids:
            if n and sid not in used and sid in items:
                used.add(sid)
                out.append({"id": sid, "kind": kind, "label": label, "why": "，".join(x for x in why(sid) if x)})
                n -= 1

    base = {sid: i + 1 for i, sid in enumerate((hg.get("base") or {}).get("all") or [])}
    rise = {sid: base[sid] - r for sid, r in pos.get("all", {}).items() if sid in base and base[sid] - r >= 3}
    add("new", "新剧热度高", boards.get("new", []), lambda s: [f"新剧榜第 {pos['new'][s]} 名", f"{wan(items[s]['heat'] or 0)}热度", hot(s)])
    add("search", "热搜靠前", boards.get("search", []), lambda s: [f"热搜榜第 {pos['search'][s]} 名", f"{wan(items[s].get('search') or 0)}热搜", hot(s)])
    add("rise", "上升最快", sorted(rise, key=lambda s: -rise[s]), lambda s: [f"热播榜从第 {base[s]} 名升到第 {pos['all'][s]} 名"])
    good = [s for s in boards.get("all", []) if (items[s].get("score") or 0) >= 9 and (items[s].get("scorers") or 0) >= 1000]
    add("score", "热播里评分高", sorted(good, key=lambda s: (-items[s]["score"], pos["all"][s])),
        lambda s: [f"评分 {items[s]['score']}", f"{wan(items[s]['scorers'])}人评分", hot(s)])

    top = [items[s] for s in boards["all"][:10]]
    n = {f: sum(1 for x in top if x["form"] == f) for f in HG_FORMS}
    summary = "热播榜前十：" + "、".join(f"{f} {c} 部" for f, c in n.items() if c)
    fresh = sum(1 for x in top if x["new"])
    summary += f"；其中 {fresh} 部是新剧。" if fresh else "。"
    return {"summary": summary, "items": out}


def hongguo(old, douyin):
    """返回 (数据, 失败的榜 {名称: 原因})。热播总榜失败直接抛错；其它榜失败时只沿用那个榜的旧数据。"""
    prev = old.get("hongguo") or {}
    items, boards, updated, covers, failed = {}, {}, "", {}, {}
    for key, path, pages, name in HG_BOARDS:
        try:
            rows, upd = hg_board(key, path, pages)
        except Exception as e:
            if key == "all":
                raise ValueError(f"{name}：{e}")
            failed[name] = str(e)[:120]
            continue
        if key == "all":
            updated = upd
        boards[key] = [it["id"] for it, _ in rows]
        for i, (it, cover) in enumerate(rows):
            cur = items.setdefault(it["id"], it)
            for k, v in it.items():                      # 同一部剧在多个榜：补上缺的字段（热搜值、预约数…）
                if not cur.get(k) and v:
                    cur[k] = v
            cur.setdefault("ranks", {})[key] = i + 1
            covers.setdefault(it["id"], (cover, key))
    for key, _, _, name in HG_BOARDS:                    # 失败的榜沿用旧数据
        if key not in boards and (prev.get("boards") or {}).get(key):
            boards[key] = [s for s in prev["boards"][key] if s in items or s in (prev.get("items") or {})]
            for i, sid in enumerate(boards[key]):
                items.setdefault(sid, dict(prev["items"][sid]) if sid in prev.get("items", {}) else items.get(sid))
                items[sid].setdefault("ranks", {})[key] = i + 1
    for sid, (url, key) in covers.items():               # 热播榜封面存本地；其它榜直接用官网图片地址（每次运行都会刷新），避免仓库膨胀
        local = f"covers/c/{sid}.jpg"
        hot = key in ("all", "real", "ai", "comic")
        items[sid]["cover"] = (dj_cover(url, sid) if hot else local if (ROOT / local).exists() else "") or url

    # 抖音榜（短剧工程）里的剧号就是红果剧集 id：不在红果榜的，补抓红果详情页（缓存 7 天）
    cache = {k: v for k, v in (prev.get("extra") or {}).items() if v.get("name")}
    today = datetime.now(CST).date().isoformat()
    stale = (datetime.now(CST).date() - timedelta(days=7)).isoformat()
    want = [x["id"] for x in (douyin.get("hot") or [])[:60] + (douyin.get("praise") or []) if x.get("id", "").isdigit() and x["id"] not in items]
    for sid in want[:HG_EXTRA]:
        if sid not in cache or cache[sid].get("_d", "") < stale:
            try:
                cache[sid] = {**hg_detail(sid), "_d": today}
                time.sleep(0.4)
            except Exception as e:
                print("  hg detail fail", sid, e)
    cache = {k: v for k, v in cache.items() if k in want}
    hist = dict(prev.get("history") or {})               # 红果热播榜名次走势：id -> {日期: 名次}
    for i, sid in enumerate(boards["all"]):
        hist.setdefault(sid, {})[today] = i + 1
    cut = (datetime.now(CST).date() - timedelta(days=CHART_DAYS)).isoformat()
    hist = {k: {d: r for d, r in v.items() if d >= cut} for k, v in hist.items()}
    # 名次升降的对比基准：榜单内容变了，上一份就成为基准；没变则沿用原基准（一天跑几次也不会被冲掉）
    pb, base = prev.get("boards") or {}, dict(prev.get("base") or {})
    for key, ids in boards.items():
        if pb.get(key) and pb[key] != ids:
            base[key] = pb[key]
    hg = {"updated": updated, "date": today, "fetched_at": datetime.now(CST).isoformat(timespec="seconds"), "boards": boards, "base": base,
          "items": items, "extra": cache, "history": {k: v for k, v in hist.items() if v}}
    hg["highlights"] = hg_highlights(hg)
    return hg, failed


def main():
    old = {}
    if DATA_FILE.exists():
        try:
            old = json.loads(DATA_FILE.read_text("utf-8"))
        except Exception:
            old = {}

    status = []
    raw = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        futures = [(q, ex.submit(google_news, q, r)) for q, r in QUERIES]
        rs_future = ex.submit(reelshort)
        for q, f in futures:
            try:
                got = f.result()
                raw.extend(got)
                status.append({"name": q, "ok": True, "count": len(got)})
            except Exception as e:
                status.append({"name": q, "ok": False, "error": str(e)[:120]})
        try:
            overseas = rs_future.result()
            status.append({"name": "ReelShort", "ok": True, "count": len(overseas)})
        except Exception as e:
            overseas = old.get("overseas", [])
            status.append({"name": "ReelShort", "ok": False, "error": str(e)[:120], "stale": True})

    # 国内短剧榜单（单剧页要逐个请求，放在线程池外面串行抓）
    try:
        douyin = douyin_charts(old)
        status.append({"name": "短剧工程 抖音短剧榜", "ok": True, "count": len(douyin["hot"])})
    except Exception as e:
        douyin = old.get("douyin") or {}
        status.append({"name": "短剧工程 抖音短剧榜", "ok": False, "error": str(e)[:120], "stale": True})
    try:
        hg, hg_failed = hongguo(old, douyin)
        status.append({"name": "红果短剧官网 热播榜", "ok": True, "count": len(hg["items"])})
        status += [{"name": f"红果短剧官网 {k}", "ok": False, "error": v, "stale": True} for k, v in hg_failed.items()]
    except Exception as e:
        hg = old.get("hongguo") or {}
        status.append({"name": "红果短剧官网 热播榜", "ok": False, "error": str(e)[:120], "stale": True})

    # 与历史合并，避免新闻随搜索窗口滑动而消失
    history = old.get("industry", []) + old.get("ai", [])
    cutoff = datetime.now(timezone.utc) - timedelta(days=KEEP_DAYS)
    merged = [it for it in (classify(x) for x in raw) if it] + history
    merged = [it for it in merged if datetime.fromisoformat(it["time"]) >= cutoff]
    # 同一条新闻以本次分类结果为准（词表可能更新），按 URL 去重
    seen, uniq = set(), []
    for it in merged:
        it = classify({k: v for k, v in it.items() if k not in ("section", "sentiment", "signals", "topic", "ai_related", "also")})
        if it and it["url"] not in seen:
            seen.add(it["url"])
            uniq.append(it)
    items = dedupe(uniq)

    data = {
        "updated_at": datetime.now(CST).isoformat(timespec="seconds"),
        "industry": [i for i in items if i["section"] == "industry"][:MAX_PER_SECTION],
        "ai": [i for i in items if i["section"] == "ai"][:MAX_PER_SECTION],
        "douyin": douyin,
        "hongguo": hg,
        "overseas": overseas,
        "status": status,
    }
    DATA_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf-8")
    n, size = clean_covers()
    print(f"covers removed={n} ({size / 1e6:.1f}MB)")
    s = {k: len(data[k]) for k in ("industry", "ai", "overseas")}
    senti = {k: sum(1 for i in data["ai"] if i["sentiment"] == k) for k in ("positive", "negative", "neutral")}
    print(f"done {s} sentiment={senti} failed={[x['name'] for x in status if not x['ok']]}")


if __name__ == "__main__":
    main()
