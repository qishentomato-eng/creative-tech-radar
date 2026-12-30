"""Hotspot metric definitions - the single source of truth for data-driven screening.

No hand-picked meme lists and no editorial labels decide what a "hotspot" is:
a video is admitted only when its captured data proves it (AI evidence + fresh
upload + measured burst), then ranked by `hot_index`. `METRIC_DEFS` is rendered
verbatim on the page so every threshold is auditable.
"""

from __future__ import annotations

import math
import re
from collections import defaultdict

from . import config

# --- Public thresholds (also rendered on the page) ---
BREAKOUT = {
    "window_days": config.BREAKOUT_WINDOW_DAYS,
    "min_views": config.BREAKOUT_MIN_VIEWS,
    "min_followers": 100,
    "min_ratio": config.BREAKOUT_MIN_RATIO,
}
# Hotspot admission (video only, every gate is data-checkable):
#   1) AI evidence in title/summary/channel  2) upload time known & <= 14 days
#   3) views >= 5,000                        4) burst: fast OR breakout OR surge
HOT_WINDOW_DAYS = config.BREAKOUT_WINDOW_DAYS
HOT_MIN_VIEWS = 5_000
HOT_MIN_VELOCITY = 300.0       # plays per hour
HOT_MIN_RATIO = 5.0            # views / followers
HOT_MIN_GROWTH = 0.05          # >=5% added since previous issue
HOT_MIN_DELTA = 5_000          # or >=5,000 plays added since previous issue
SIGNAL_MIN_VIEWS = HOT_MIN_VIEWS
FAST_VELOCITY = 1_000
SURGE_GROWTH = 0.05
SURGE_DELTA = 50_000
MIN_ENGAGEMENT_PCT = 35.0      # related (non-video) signals: within-source percentile floor
MAX_PER_SOURCE = 24            # ranked videos per source cap
RELATED_PER_SOURCE = 4         # related non-video items kept per source

PLATFORM_MAP = {
    "youtube": "YouTube", "yt_hot": "YouTube", "bili_popular": "B站",
    "hackernews": "Hacker News", "github": "GitHub", "bluesky": "Bluesky",
    "mastodon": "Mastodon", "producthunt": "Product Hunt",
    "huggingface": "Hugging Face", "x_mention": "X",
    "instagram_mention": "Instagram", "tiktok_mention": "TikTok",
    "facebook_mention": "Facebook",
}
KIND_MAP = {
    "youtube": "视频", "yt_hot": "视频", "bili_popular": "视频",
    "github": "开源项目", "hackernews": "讨论", "huggingface": "模型",
    "bluesky": "社媒帖", "mastodon": "社媒帖", "producthunt": "产品",
    "x_mention": "转引", "instagram_mention": "转引",
    "tiktok_mention": "转引", "facebook_mention": "转引",
}
VIDEO_SOURCES = {"youtube", "yt_hot", "bili_popular"}

# Data-availability matrix: what each platform can actually supply without keys.
# This is part of the metric definitions - no platform gets invented view counts.
DATA_AVAILABILITY = [
    {"platform": "YouTube", "access": "官方 RSS + 搜索页",
     "metrics": "播放 / 订阅 / 倍数 / 发布时长 / 跨期增量", "video": "可播放", "screen": "入热点榜，完整指标筛选"},
    {"platform": "B站", "access": "热门榜 + 粉丝接口",
     "metrics": "播放 / 粉丝 / 倍数 / 发布时长 / 跨期增量", "video": "可播放", "screen": "入热点榜，完整指标筛选"},
    {"platform": "TikTok", "access": "公开报道转引（无免密钥视频流）",
     "metrics": "发布时间 / 报道排名分（无原平台播放数）", "video": "转引，不可播放", "screen": "不入榜，仅列关联信号"},
    {"platform": "Instagram", "access": "公开报道转引（无免密钥视频流）",
     "metrics": "发布时间 / 报道排名分（无原平台播放数）", "video": "转引，不可播放", "screen": "不入榜，仅列关联信号"},
    {"platform": "Facebook", "access": "公开报道转引（无免密钥视频流）",
     "metrics": "发布时间 / 报道排名分（无原平台播放数）", "video": "转引，不可播放", "screen": "不入榜，仅列关联信号"},
    {"platform": "X", "access": "公开报道转引（无免密钥视频流）",
     "metrics": "发布时间 / 报道排名分（无原平台播放数）", "video": "转引，不可播放", "screen": "不入榜，仅列关联信号"},
]

# AI evidence: word-boundary English tokens so "said"/"wait" never count as AI.
AI_RE = re.compile(
    r"(?<![a-z0-9])("
    r"ai|a\.i\.|aigc|sora|veo\d?|kling|runway|luma|pika|higgsfield|midjourney|"
    r"hailuo|seedance|comfyui|diffusion|krea|gen-?3|wan\s?2\.?\d?"
    r")(?![a-z0-9])"
    r"|可灵|即梦|海螺|生成式|人工智能|大模型|ai动画|ai二创|ai短片|ai视频|ai恶搞|ai翻拍",
    re.I,
)


def has_ai_evidence(text: str) -> bool:
    return bool(AI_RE.search(text or ""))


# --- Metric dictionary: name / formula / data source / role in screening ---
METRIC_DEFS = [
    {"key": "platform", "name": "来源平台", "formula": "抓取来源归一化（YouTube / B站入榜；其余平台仅作关联信号）",
     "src": "全部采集器", "use": "全平台搜集，热点榜只收可播放视频"},
    {"key": "ai_evidence", "name": "AI 证据", "formula": "标题 / 摘要 / 频道名命中 AI 生成词（英文按词边界匹配，避免 said、wait 误判）",
     "src": "与分类共用词表，独立正则复核", "use": "硬门槛：没有 AI 证据的泛热门视频不入榜"},
    {"key": "age", "name": "发布时长", "formula": "抓取时间 − 发布时间（小时）",
     "src": "相对时间文本 / 发布时间字段", "use": "硬门槛：必须可核验且 ≤ 14 天；无发布时间不入榜"},
    {"key": "views", "name": "播放数", "formula": "抓取时公开播放数（快照值）",
     "src": "YouTube 搜索页 / B 站热门榜", "use": "硬门槛 ≥ 5,000；同时是体量分与破圈分分母"},
    {"key": "followers", "name": "订阅 / 粉丝", "formula": "抓取时频道订阅数（缓存）",
     "src": "YouTube 频道页 / B 站关系接口", "use": "判断低粉，破圈判定分母"},
    {"key": "ratio", "name": "破圈倍数", "formula": "播放数 ÷ 订阅数",
     "src": "由上面两项计算", "use": "≥ 5 倍满足爆发的四项之一；也是指数 25 分项"},
    {"key": "velocity", "name": "每小时增速", "formula": "播放数 ÷ max(发布时长, 1)",
     "src": "由播放与时长计算", "use": "≥ 300 播放/h 满足爆发的四项之一；指数权重最高 30"},
    {"key": "delta_views", "name": "跨期增量", "formula": "本期播放 − 上期同 URL 播放",
     "src": "相邻两期（每日）快照", "use": "真实的「监测」量；≥ 5,000 满足爆发条件"},
    {"key": "growth", "name": "跨期增长率", "formula": "跨期增量 ÷ 上期播放",
     "src": "相邻两期（每日）快照", "use": "≥ 5% 满足爆发条件；指数 10 分项"},
    {"key": "appearances", "name": "在榜期数", "formula": "近 14 期每日快照中出现次数",
     "src": "历史快照按 URL 去重", "use": "区分一次性爆款与持续热点；指数 10 分项"},
    {"key": "hot_index", "name": "热点指数", "formula": "25·体量(log播放) + 30·增速 + 25·倍数 + 10·增长 + 10·持续（各分项归一化）",
     "src": "由以上指标计算", "use": "唯一排序依据，S/A/B 按指数分位划分"},
]

HOT_INDEX_WEIGHTS = {"volume": 25.0, "velocity": 30.0, "ratio": 25.0,
                     "growth": 10.0, "persistence": 10.0}
VOLUME_CAP = 2_000_000.0
RATIO_CAP = 50.0
VELOCITY_CAP = 5_000.0
GROWTH_CAP = 0.10
APPEARANCE_CAP = 6.0

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "you", "your", "are", "was",
    "have", "has", "how", "what", "why", "when", "who", "not", "but", "all", "out",
    "new", "video", "videos", "ai", "part", "full", "episode", "official", "short",
    "film", "trailer", "clip", "edit", "compilation", "reaction", "make", "made",
    "get", "got", "into", "its", "it's", "they", "them", "then", "than", "just",
    "一个", "这个", "那个", "什么", "怎么", "为什么", "可以", "自己", "我们", "你们",
    "全集", "完整", "视频", "动画", "合集", "原创", "系列", "第一", "第二", "最新",
}


def _clip(v: float, cap: float) -> float:
    return max(0.0, min(1.0, v / cap)) if cap else 0.0


def compute(views: int, followers: int, ratio: float, age_hours: float | None,
            delta_views: int = 0, growth: float = 0.0, appearances: int = 1) -> dict:
    """Compute all derived metrics from captured fields; deterministic and transparent."""
    volume_term = _clip(math.log10(max(0, views) + 1), math.log10(VOLUME_CAP))
    ratio_term = _clip(math.log10(max(0.0, ratio) + 1), math.log10(RATIO_CAP))
    velocity = views / max(1.0, age_hours) if age_hours else 0.0
    velocity_term = _clip(velocity, VELOCITY_CAP)
    growth_term = _clip(max(0.0, growth), GROWTH_CAP)
    persistence_term = _clip(appearances, APPEARANCE_CAP)
    index = (
        HOT_INDEX_WEIGHTS["volume"] * volume_term
        + HOT_INDEX_WEIGHTS["velocity"] * velocity_term
        + HOT_INDEX_WEIGHTS["ratio"] * ratio_term
        + HOT_INDEX_WEIGHTS["growth"] * growth_term
        + HOT_INDEX_WEIGHTS["persistence"] * persistence_term
    )
    return {
        "velocity": round(velocity, 1),
        "delta_views": int(delta_views),
        "growth": round(growth, 4),
        "appearances": int(appearances),
        "hot_index": round(index, 1),
        "terms": {
            "volume": round(HOT_INDEX_WEIGHTS["volume"] * volume_term, 1),
            "velocity": round(HOT_INDEX_WEIGHTS["velocity"] * velocity_term, 1),
            "ratio": round(HOT_INDEX_WEIGHTS["ratio"] * ratio_term, 1),
            "growth": round(HOT_INDEX_WEIGHTS["growth"] * growth_term, 1),
            "persistence": round(HOT_INDEX_WEIGHTS["persistence"] * persistence_term, 1),
        },
    }


def platform_of(it: dict) -> str:
    return PLATFORM_MAP.get(it.get("source", ""), it.get("source_label") or it.get("source", ""))


def kind_of(it: dict) -> str:
    return KIND_MAP.get(it.get("source", ""), "条目")


def is_ai_related(it: dict) -> bool:
    text = " ".join([it.get("title", ""), it.get("summary", ""),
                     it.get("channel", ""), it.get("author", "")])
    return has_ai_evidence(text)


def engagement_of(it: dict) -> tuple[int, str]:
    """Raw engagement + what kind of number it is, per source. Never invented."""
    m = it.get("metrics") or {}
    s = it.get("source", "")
    if s in ("yt_hot", "bili_popular", "youtube"):
        return int(m.get("views", 0) or 0), "播放"
    if s == "github":
        return int(m.get("stars", 0) or 0), "★"
    if s == "hackernews":
        return int(m.get("score", 0) or 0) + int(m.get("comments", 0) or 0), "积分+评论"
    if s == "huggingface":
        return int(m.get("downloads", 0) or 0) or int(m.get("likes", 0) or 0), "下载/赞"
    if s in ("bluesky", "mastodon"):
        return int(m.get("likes", 0) or 0) + int(m.get("reposts", 0) or 0), "赞+转发"
    if s == "producthunt":
        rank = int(m.get("rank", 0) or 0)
        return max(0, 100 - rank * 5), "排名分"
    if s.endswith("_mention"):
        rank = int(m.get("rank", 0) or 0)
        return max(0, 100 - rank * 5), "报道排名分"
    return 0, "—"


def _within_source_percentiles(pool: list[dict]) -> None:
    by: dict[str, list[dict]] = defaultdict(list)
    for x in pool:
        by[x["source"]].append(x)
    for group in by.values():
        ordered = sorted(group, key=lambda x: x["engagement"])
        n = len(ordered)
        for i, x in enumerate(ordered):
            x["engagement_pct"] = round(100.0 * (i + 1) / max(1, n), 1)


def is_breakout(s: dict) -> bool:
    return (
        s["ratio"] >= BREAKOUT["min_ratio"]
        and s["views"] >= BREAKOUT["min_views"]
        and s["followers"] >= BREAKOUT["min_followers"]
        and s["age_hours"] is not None
        and s["age_hours"] <= BREAKOUT["window_days"] * 24
    )


def is_surge(s: dict) -> bool:
    return s["growth"] >= SURGE_GROWTH or s["delta_views"] >= SURGE_DELTA


def is_fast(s: dict) -> bool:
    return s["velocity"] >= FAST_VELOCITY


def fmt_num(n: int | float | None) -> str:
    n = int(n or 0)
    if n >= 100_000_000:
        return f"{n / 100_000_000:.2f}亿"
    if n >= 10_000:
        return f"{n / 10_000:.1f}万"
    return f"{n:,}"


def fmt_age(hours: float | None) -> str:
    if hours is None:
        return "时间未标注"
    if hours < 1:
        return f"{max(1, int(hours * 60))} 分钟前"
    if hours < 24:
        return f"{int(hours)} 小时前"
    days = hours / 24
    return f"{int(days)} 天前" if days < 30 else f"{int(days / 30)} 个月前"


def grade_by_percentile(signals: list[dict]) -> None:
    """S / A / B purely by hot_index rank within the admitted pool."""
    n = len(signals)
    for i, s in enumerate(signals):
        pct = (i + 1) / max(1, n)
        s["grade"] = "S" if pct <= 0.15 else ("A" if pct <= 0.50 else "B")
        s["rank"] = i + 1


def _prev_views(past_issues: list[dict], issue: dict) -> dict[str, int]:
    past = past_issues or []
    prev = next((p for p in reversed(past)
                 if p.get("generated_at") != issue.get("generated_at")), None)
    out: dict[str, int] = {}
    if prev:
        for p in prev.get("items", []):
            u = (p.get("url") or "").strip().rstrip("/")
            if u:
                out[u] = int((p.get("metrics") or {}).get("views", 0) or 0)
    return out


def _embed_of(it: dict, key: str) -> str:
    embed = it.get("embed", "")
    if not embed and it.get("source") == "bili_popular":
        bv = re.search(r"(BV[0-9A-Za-z]+)", key)
        if bv:
            embed = f"https://player.bilibili.com/player.html?bvid={bv.group(1)}&page=1&autoplay=0"
    return embed


def _collect(issue: dict, past_issues: list[dict] | None = None) -> tuple[list[dict], list[dict]]:
    """Split AI-related items into (playable video hotspots, related non-video signals)."""
    prev_views = _prev_views(past_issues or [], issue)
    videos: list[dict] = []
    related: list[dict] = []
    for it in issue.get("items", []):
        if not is_ai_related(it):
            continue
        m = it.get("metrics") or {}
        source = it.get("source", "")
        engagement, eng_kind = engagement_of(it)
        key = (it.get("url") or "").strip().rstrip("/")
        views = int(m.get("views", 0) or 0) if eng_kind == "播放" else 0
        followers = int(m.get("followers", 0) or 0)
        ratio = float(m.get("ratio", 0) or 0)
        if not ratio and views and followers:
            ratio = views / followers
        age = m.get("age_hours")
        try:
            age = float(age) if age is not None else None
        except (ValueError, TypeError):
            age = None
        embed = _embed_of(it, key)

        if source in VIDEO_SOURCES and embed:
            # ---- video hotspot gates (all data-checkable) ----
            if views < HOT_MIN_VIEWS:
                continue
            if age is None or age > HOT_WINDOW_DAYS * 24:
                continue
            p_views = prev_views.get(key, 0)
            delta = views - p_views if p_views else 0
            growth = delta / p_views if p_views else 0.0
            velocity = views / max(1.0, age)
            burst = (
                velocity >= HOT_MIN_VELOCITY
                or ratio >= HOT_MIN_RATIO
                or growth >= HOT_MIN_GROWTH
                or delta >= HOT_MIN_DELTA
            )
            if not burst:
                continue
            videos.append({
                "title": it.get("title", ""), "url": it.get("url", ""),
                "thumbnail": it.get("thumbnail", ""),
                "thumbnail_fallback": it.get("thumbnail_fallback", ""),
                "embed": embed, "source": source,
                "source_label": it.get("source_label", ""),
                "platform": platform_of(it), "kind": "视频",
                "engagement": views, "engagement_kind": "播放",
                "author": it.get("author") or it.get("channel") or "",
                "published": it.get("published", ""), "topic": it.get("topic", ""),
                "views": views, "followers": followers, "ratio": round(ratio, 1),
                "age_hours": age, "age_text": fmt_age(age),
                "delta_views": int(delta), "growth": round(growth, 4),
                "appearances": int(it.get("appearances", 1) or 1),
                "cluster_id": m.get("meme_cluster", ""),
            })
            continue

        # ---- non-video / non-playable: kept as related signals, never ranked ----
        if engagement <= 0:
            continue
        related.append({
            "title": it.get("title", ""), "url": it.get("url", ""),
            "thumbnail": it.get("thumbnail", ""),
            "source": source, "source_label": it.get("source_label", ""),
            "platform": platform_of(it), "kind": kind_of(it),
            "engagement": engagement, "engagement_kind": eng_kind,
            "author": it.get("author") or it.get("channel") or "",
            "published": it.get("published", ""), "topic": it.get("topic", ""),
            "age_text": fmt_age(age), "views": views,
        })
    return videos, related


def build_signals(issue: dict, past_issues: list[dict] | None = None) -> list[dict]:
    """Admit playable AI hotspot videos only; rank by data index."""
    videos, _ = _collect(issue, past_issues)
    for s in videos:
        s.update(compute(s["views"], s["followers"], s["ratio"], s["age_hours"],
                         s["delta_views"], s["growth"], s["appearances"]))
        s["breakout"] = is_breakout(s)
        s["surge"] = is_surge(s)
        s["fast"] = is_fast(s)
    videos.sort(key=lambda x: (x["hot_index"], x["views"]), reverse=True)
    seen: dict[str, int] = defaultdict(int)
    limited = []
    for s in videos:
        if seen[s["source"]] >= MAX_PER_SOURCE:
            continue
        seen[s["source"]] += 1
        limited.append(s)
    grade_by_percentile(limited)
    return limited


def build_related(issue: dict, past_issues: list[dict] | None = None) -> list[dict]:
    """Non-video / non-playable AI signals: shown as coverage, explicitly not ranked."""
    _, related = _collect(issue, past_issues)
    _within_source_percentiles(related)
    kept = [x for x in related if x["engagement_pct"] >= MIN_ENGAGEMENT_PCT]
    kept.sort(key=lambda x: (x["engagement_pct"], x["engagement"]), reverse=True)
    seen: dict[str, int] = defaultdict(int)
    out = []
    for x in kept:
        if seen[x["source"]] >= RELATED_PER_SOURCE:
            continue
        seen[x["source"]] += 1
        out.append(x)
    return out


def _tokens(title: str) -> list[str]:
    low = (title or "").lower()
    en = re.findall(r"[a-z][a-z0-9']{2,}", low)
    zh = re.findall(r"[\u4e00-\u9fff]{2,6}", title or "")
    zh_parts = []
    for chunk in zh:
        zh_parts.append(chunk)
        if len(chunk) >= 4:
            zh_parts.append(chunk[:2])
    return [t for t in en + zh_parts if t not in STOPWORDS and len(t) > 1]


def build_data_clusters(signals: list[dict], limit: int = 6) -> list[dict]:
    """Name clusters by the data itself: high-frequency title tokens weighted by plays."""
    freq: dict[str, list[dict]] = defaultdict(list)
    for s in signals:
        seen = set()
        for t in _tokens(s["title"]):
            if t in seen:
                continue
            seen.add(t)
            freq[t].append(s)
    ranked = sorted(
        ((t, g) for t, g in freq.items() if len(g) >= 2),
        key=lambda x: (len(x[1]) * math.log10(1 + sum(y["views"] for y in x[1])),
                       sum(y["views"] for y in x[1])),
        reverse=True,
    )
    out, used = [], []
    for tok, group in ranked:
        ids = {g["url"] for g in group}
        if any(len(ids & u) / max(1, len(ids)) > 0.7 for u in used):
            continue
        used.append(ids)
        views = sum(g["views"] for g in group)
        out.append({
            "token": tok, "count": len(group), "total_views": views,
            "avg_ratio": round(sum(g["ratio"] for g in group) / len(group), 1),
            "avg_velocity": round(sum(g["velocity"] for g in group) / len(group), 1),
            "delta_views": sum(g["delta_views"] for g in group),
            "top": sorted(group, key=lambda x: x["hot_index"], reverse=True)[:3],
        })
        if len(out) >= limit:
            break
    return out


def screen(signals: list[dict], *, min_ratio: float = 0, min_velocity: float = 0,
           min_growth: float = 0, platform: str = "all", only_breakout: bool = False,
           only_video: bool = True) -> list[dict]:
    """Server-side reference implementation of the page's data filter."""
    return [
        s for s in signals
        if s["ratio"] >= min_ratio
        and s["velocity"] >= min_velocity
        and s["growth"] >= min_growth
        and (platform == "all" or s["platform"] == platform)
        and (not only_breakout or s["breakout"])
        and (not only_video or s["kind"] == "视频")
    ]


def monitor_stats(signals: list[dict], related: list[dict] | None = None) -> dict:
    rel = related or []
    return {
        "pool": len(signals),
        "sources": len({s["source"] for s in signals}),
        "platforms": len({s["platform"] for s in signals}),
        "videos": len(signals),
        "related": len(rel),
        "related_platforms": len({x["platform"] for x in rel}),
        "all_platforms": len({s["platform"] for s in signals} | {x["platform"] for x in rel}),
        "all_sources": len({s["source"] for s in signals} | {x["source"] for x in rel}),
        "tracked": sum(1 for s in signals if s["appearances"] > 1),
        "with_delta": sum(1 for s in signals if s["delta_views"] > 0),
        "breakouts": sum(1 for s in signals if s["breakout"]),
        "surges": sum(1 for s in signals if s["surge"]),
        "fast": sum(1 for s in signals if s["fast"]),
        "total_delta": sum(s["delta_views"] for s in signals),
        "top_index": signals[0]["hot_index"] if signals else 0,
    }
