"""Data-grounded news briefs for the headline section.

Every number, video title, author and threshold check below is computed from
the current issue's monitored signals and data clusters. No editorial claim is
invented: the "news" reads as a factual report of what the data shows today.
"""

from __future__ import annotations

import re
from collections import Counter

from . import config, metrics

# Human-readable labels for the automatically discovered title tokens.
TOKEN_LABELS = {
    "parody": "AI 恶搞二创",
    "potter": "哈利波特 AI 同人",
    "创造公开赛": "B站 AI 创造公开赛",
    "christmas": "圣诞主题 AI 二创",
    "ai": "AI 创意视频",
    "video": "AI 视频创作",
    "thanos": "灭霸 / 漫威 AI 二创",
    "harry": "哈利波特 AI 二创",
    "marvel": "漫威 AI 二创",
    "sora": "Sora 视频生成",
    "veo": "Veo 视频生成",
    "kling": "可灵 AI 视频",
    "comfyui": "ComfyUI 工作流",
}


def _hits(text: str, words: list[str]) -> int:
    low = text.lower()
    return sum(1 for w in words if w in low)


def _short(text: str, limit: int = 34) -> str:
    text = (text or "").strip()
    if len(text) <= limit:
        return text
    cut = text[:limit].rstrip()
    # Avoid slicing English words in half.
    if cut[-1].isascii() and cut[-1].isalnum() and text[limit:limit + 1].isascii() and text[limit].isalnum():
        boundary = max(cut.rfind(" "), cut.rfind("-"), cut.rfind("|"), cut.rfind("—"))
        if boundary >= limit * 0.55:
            cut = cut[:boundary].rstrip(" -|—")
    return cut + "…"


def _label(token: str, group: list[dict]) -> str:
    if token in TOKEN_LABELS:
        return TOKEN_LABELS[token]
    # Unknown token: describe it using the dominant platform instead of guessing.
    plat = Counter(s.get("platform", "") for s in group).most_common(1)[0][0]
    return f"{plat}「{token}」相关 AI 视频" if plat else f"「{token}」相关 AI 视频"


def _news_from_cluster(c: dict, date_display: str) -> dict:
    group = sorted(c["top"], key=lambda x: (x.get("hot_index", 0), x["views"]), reverse=True)
    # Re-sort the full cluster members if available so the lead is really the hottest.
    pool = c.get("members") or group
    pool = sorted(pool, key=lambda x: (x.get("hot_index", 0), x["views"]), reverse=True)
    group = pool
    lead = group[0]
    tok = c["token"]
    label = c.get("label") or _label(tok, group)
    count = len(group)
    views = sum(s["views"] for s in group)
    delta = sum(s.get("delta_views", 0) for s in group)
    avg_vel = round(sum(s.get("velocity", 0) for s in group) / count, 1)
    avg_ratio = round(sum(s.get("ratio", 0) for s in group) / count, 1)
    max_ratio = max((s.get("ratio", 0) for s in group), default=0)
    plats = sorted({s.get("platform", "") for s in group if s.get("platform")})
    date_short = date_display.split()[0] if date_display else ""
    kicker = f"热点快报 · {date_short} · {' / '.join(plats) if plats else '全平台'}"

    # Headline: concrete topic + the standout measured fact (no truncated English).
    title = f"{label}：{count} 条视频合计 {metrics.fmt_num(views)}播放"
    if delta >= 3000:
        title += f"，跨期新增 {metrics.fmt_num(delta)}"
    elif avg_vel >= 300:
        title += f"，每小时 {metrics.fmt_num(avg_vel)}播放"
    if max_ratio >= 5:
        title += f"；代表作达 {max_ratio:.1f}× 粉丝倍数"
    sub = f"代表：《{_short(lead['title'], 46)}》 · {lead.get('platform','')} · {lead.get('author','')}"

    # Lead paragraph: what happened, with named examples and real numbers.
    opening = (
        f"本期热点监测中，{label}簇共收录 {count} 条可播放视频，合计 {metrics.fmt_num(views)}次播放"
        + (f"、跨期新增 {metrics.fmt_num(delta)}次" if delta > 0 else f"、平均每小时 {metrics.fmt_num(avg_vel)}次")
        + "。"
    )
    examples = []
    for s in group[:3]:
        bits = [f"《{_short(s['title'], 34)}》（{s.get('platform','')}·{s.get('author','')}）{metrics.fmt_num(s['views'])}播放"]
        if s.get("ratio", 0) >= 1:
            bits.append(f"{s['ratio']:.1f}× 粉丝倍数")
        if s.get("velocity", 0) >= 300:
            bits.append(f"{metrics.fmt_num(s['velocity'])}/小时")
        if s.get("delta_views", 0) >= 5000:
            bits.append(f"Δ+{metrics.fmt_num(s['delta_views'])}")
        examples.append("，".join(bits))
    lead_text = opening + "其中 " + "；".join(examples) + "。"

    # Fact strip: four measured values, never estimated.
    max_views = max((s["views"] for s in group), default=0)
    facts = [
        {"value": metrics.fmt_num(views), "label": "簇总播放"},
        {"value": str(count), "label": "入榜视频"},
        {
            "value": ("+" + metrics.fmt_num(delta)) if delta >= 1000 else (metrics.fmt_num(avg_vel) + "/h"),
            "label": "跨期新增" if delta >= 1000 else "平均每小时",
        },
        (
            {"value": f"{max_ratio:.1f}×", "label": "最高粉丝倍数"}
            if max_ratio >= 2 else
            {"value": metrics.fmt_num(max_views), "label": "最高单条播放"}
        ),
    ]

    # Threshold audit: exactly how many passed each breakout rule.
    n_fast = sum(1 for s in group if s.get("velocity", 0) >= 300)
    n_ratio = sum(1 for s in group if s.get("ratio", 0) >= 5)
    n_surge = sum(1 for s in group if s.get("growth", 0) >= 0.05)
    n_delta = sum(1 for s in group if s.get("delta_views", 0) >= 5000)
    n_break = sum(1 for s in group if s.get("breakout"))
    judge = (
        f"四道门槛核对：{count} 条均带 AI 证据、发布于 14 天内且播放 ≥5,000；"
        f"{n_break} 条触发爆发线（{n_fast} 条 ≥300 播放/小时、{n_ratio} 条 ≥5× 粉丝倍数、"
        f"{n_surge} 条跨期增长 ≥5%、{n_delta} 条 Δ≥5,000）。"
    )

    # Distribution / distribution-mechanism note derived from ratios and platforms.
    plat_counts = Counter(s.get("platform", "") for s in group if s.get("platform"))
    watch = "平台分布：" + "、".join(f"{p} {n} 条" for p, n in plat_counts.most_common()) + "。"
    if avg_ratio < 2 and avg_vel >= 3000:
        watch += "粉丝倍数偏低而绝对增速高，更接近平台活动分发带来的热度，而非账号粉丝基本盘。"
    elif max_ratio >= 10:
        watch += f"最高 {max_ratio:.1f}× 的粉丝倍数说明代表作由小体量账号跑出，属于典型低粉高赞。"
    watch += "点左侧封面可直接播放代表视频。"

    strength = sum(s.get("hot_index", 0) for s in group) + count * 4 + min(delta, 100000) / 2000
    return {
        "id": f"news-{tok}", "kicker": kicker,
        "title": title, "sub": sub,
        "lead_text": lead_text, "facts": facts,
        "judge": judge, "watch": watch,
        "chip": "进入分类 · AI 创意视频", "category": "ai-video",
        "lead": lead, "thumbs": group[1:4],
        "strength": round(strength, 1), "count": count,
    }


def build_headlines(issue: dict, limit: int = 4) -> list[dict]:
    """Build up to `limit` news-style headline cards from real monitored data."""
    signals = issue.get("signals") or metrics.build_signals(issue, issue.get("past_issues"))
    clusters = issue.get("data_clusters") or metrics.build_data_clusters(signals)
    if not signals or not clusters:
        return []
    by_url = {s["url"]: s for s in signals}
    date_display = (issue.get("date_display") or issue.get("date") or "").strip()
    news = []
    covered: set[str] = set()
    for c in clusters[:max(limit * 3, limit)]:
        tok = c["token"]
        full = [s for s in signals if tok.lower() in (s.get("title", "") + " " + s.get("summary", "")).lower()]
        if len(full) < 2:
            full = [by_url.get(x["url"], x) for x in (c.get("top") or [])]
        covered.update(s["url"] for s in full)
        news.append(_news_from_cluster({**c, "members": full}, date_display))

    # If title-token clustering found fewer topics than slots, fill with a
    # platform-level roundup of the remaining hot videos.
    if len(news) < limit:
        by_plat: dict[str, list[dict]] = {}
        for s in signals:
            if s["url"] not in covered:
                by_plat.setdefault(s.get("platform", "全平台"), []).append(s)
        ranked_plats = sorted(
            by_plat.items(),
            key=lambda kv: (sum(x.get("hot_index", 0) for x in kv[1]), len(kv[1])),
            reverse=True,
        )
        for plat, grp in ranked_plats:
            if len(news) >= limit:
                break
            if len(grp) < 2:
                continue
            pseudo = {
                "token": plat, "label": f"{plat} AI 热点速览",
                "count": len(grp), "total_views": sum(x["views"] for x in grp),
                "top": grp, "members": grp,
            }
            news.append(_news_from_cluster(pseudo, date_display))
            covered.update(s["url"] for s in grp)

    news.sort(key=lambda x: x["strength"], reverse=True)
    picked = news[:limit]
    used: set[str] = set()
    out = []
    top_strength = picked[0]["strength"] if picked else 0
    for idx, h in enumerate(picked):
        # Ensure media images do not repeat across headline cards.
        lead = h["lead"]
        if lead["url"] in used:
            alt = next((s for s in signals if s["url"] not in used), None)
            if alt:
                lead = alt
        used.add(lead["url"])
        thumbs = [t for t in h["thumbs"] if t["url"] not in used][:3]
        if len(thumbs) < 3:
            for s in signals:
                if s["url"] not in used and s["url"] != lead["url"]:
                    thumbs.append(s)
                    used.add(s["url"])
                if len(thumbs) >= 3:
                    break
        h["lead"] = lead
        h["thumbs"] = thumbs
        h["grade"] = "S" if idx == 0 or (idx == 1 and h["strength"] >= top_strength * 0.72) else "A"
        out.append(h)
    return out


# Video-first, content-based categories for the index section.
# Non-playable items and public citations are not mixed into video categories.
VIDEO_KINDS = [
    {
        "id": "ai-template", "label": "创意模板与跟做",
        "desc": "扎啤小镇 / 替法老疼 / 雨伞绅士：模板正片与 AI 跟做教程",
        "words": [w for t in config.CREATIVE_TEMPLATES for w in t["keywords"]],
    },
    {
        "id": "ai-parody", "label": "AI 二创与恶搞",
        "desc": "角色二创、台词改写、梗与跨界对决，看同一套玩法怎么被复刻",
        "words": ["parody", "meme", "funny", "spoof", "roast", "prank", "crossover",
                  "matchup", "vs", "thanos", "avengers", "marvel", "harry potter",
                  "hogwarts", "pharaoh", "villain", "well well well", "anime",
                  "luffy", "goku", "naruto", "doraemon", "egypt", "整活",
                  "灭霸", "法老", "恶搞", "二创", "反派", "配音", "台词"],
    },
    {
        "id": "ai-film", "label": "AI 短片与视觉",
        "desc": "电影感镜头、动画短片与场景搭建，适合拆光线、运镜和世界观",
        "words": ["cinematic", "film", "trailer", "animation", "animated", "3d",
                  "scene", "visual", "camera", "short", "world", "电影", "短片",
                  "动画", "电影感", "场景", "视觉", "运镜"],
    },
    {
        "id": "ai-tool", "label": "模型实测与教程",
        "desc": "新模型效果对比、提示词与可复现工作流，看工具边界怎么推进",
        "words": ["sora", "veo", "kling", "runway", "luma", "seedance", "higgsfield",
                  "pika", "demo", "test", "tutorial", "workflow", "prompt",
                  "comfyui", "diffusion", "editing", "how to", "实测", "教程",
                  "工作流", "提示词"],
    },
    {
        "id": "ai-design", "label": "设计工具与实操",
        "desc": "Illustrator / Photoshop 等创作软件与品牌、插画、作品集实操",
        "words": ["illustrator", "photoshop", "indesign", "adobe", "creative cloud",
                  "vector", "sketch", "mockup", "portfolio", "brand", "stock panel",
                  "illustration", "设计", "矢量", "插画", "品牌", "作品集"],
    },
    {
        "id": "ai-news", "label": "模型与行业动态",
        "desc": "大模型发布、能力突破与平台动向，用视频讲的行业快讯",
        "words": ["openai", "anthropic", "deepseek", "deepmind", "claude", "gpt",
                  "nvidia", "synthesia", "gemini", "llama", "ai race", "math",
                  "subscription", "trillion", "发布", "行业", "模型"],
    },
]
_OTHER_CAT = {
    "id": "ai-video", "label": "其他 AI 视频",
    "desc": "其余可播放的 AI 创意视频",
}
_SIGNAL_CAT = {
    "id": "signals", "label": "其他来源线索",
    "desc": "非视频条目与公开报道转引，仅作来源核对",
}


def _cat_hit(item: dict, words: list[str]) -> bool:
    text = " ".join(str(item.get(k) or "") for k in ("title", "summary", "author", "topic")).lower()
    for w in words:
        wl = w.lower()
        if any("\u4e00" <= ch <= "\u9fff" for ch in wl):
            if wl in text:
                return True
        elif re.search(r"(?<![a-z0-9])" + re.escape(wl) + r"s?(?![a-z0-9])", text):
            return True
    return False


def build_categories(items: list[dict]) -> list[dict]:
    """Partition items by video content first; non-video / citations go last."""
    videos = [x for x in items if x.get("embed")]
    others = [x for x in items if not x.get("embed")]
    def key(x):
        return (bool(x.get("is_new")), x.get("score", 0), x.get("views", 0))

    used: set[int] = set()
    result = []
    for k in VIDEO_KINDS:
        group = sorted(
            [x for x in videos if id(x) not in used and _cat_hit(x, k["words"])],
            key=key, reverse=True,
        )
        used.update(id(x) for x in group)
        result.append({
            "id": k["id"], "label": k["label"], "desc": k["desc"],
            "count": len(group), "items": group,
        })
    rest_v = sorted([x for x in videos if id(x) not in used], key=key, reverse=True)
    result.append({
        "id": _OTHER_CAT["id"], "label": _OTHER_CAT["label"], "desc": _OTHER_CAT["desc"],
        "count": len(rest_v), "items": rest_v,
    })
    others.sort(key=key, reverse=True)
    result.append({
        "id": _SIGNAL_CAT["id"], "label": _SIGNAL_CAT["label"], "desc": _SIGNAL_CAT["desc"],
        "count": len(others), "items": others,
    })
    return [c for c in result if c["count"] > 0]


# Video-topic clusters for the "视频题材" module. Built only from real, playable items.
VIDEO_TOPICS = [
    {
        "name": "AI 角色对决与跨界混剪",
        "desc": "把不同作品的角色放进同一场对决，用熟悉的人物制造悬念与反差，跨平台都有可复用的叙事模板。",
        "words": ["vs", "matchup", "crossover", "anime", "fight", "battle", "luffy", "goku", "naruto", "one piece", "thanos", "marvel", "doraemon"],
    },
    {
        "name": "电影感 AI 短片与场景",
        "desc": "用统一光线、运镜和世界观把单镜头串成短片，适合做分镜拆解与风格参考。",
        "words": ["cinematic", "film", "trailer", "story", "scene", "3d", "animation", "movie", "helicopter", "parthenon", "short"],
    },
    {
        "name": "视频模型发布与效果实测",
        "desc": "新模型与版本的第一时间对比测试，重点看指令服从度、画面稳定性与连续镜头表现。",
        "words": ["sora", "veo", "kling", "runway", "luma", "higgsfield", "seedance", "pika", "demo", "test", "model", "claude", "gpt"],
    },
    {
        "name": "创作工作流与实操教程",
        "desc": "从草图到成片的可复现流程，适合对照自己的制作链路挑一个环节改进。",
        "words": ["comfyui", "tutorial", "workflow", "how to", "masterclass", "prompt", "diffusion", "editing", "illustrator", "photoshop", "vector"],
    },
]


def build_video_topics(issue: dict, limit: int = 4) -> list[dict]:
    """Group playable videos into 2x2-illustrated topic cards using real fields."""
    pool = [x for x in issue.get("items", []) if x.get("embed") and x.get("thumbnail")]
    used: set[str] = set()
    out = []
    for t in VIDEO_TOPICS:
        words = t["words"]
        group = [
            x for x in pool
            if _hits(" ".join([x.get("title", ""), x.get("summary", ""), x.get("channel", "")]).lower(), words) >= 1
        ]
        if len(group) < 2:
            continue
        fresh = [x for x in group if x["url"] not in used]
        if len(fresh) < 2:
            continue
        fresh.sort(key=lambda x: (bool(x.get("is_new")), x["score"]), reverse=True)
        thumbs = fresh[:4]
        used.update(x["url"] for x in thumbs)
        authors = sorted({x["channel"] for x in fresh if x.get("channel")})
        new_cnt = sum(1 for x in fresh if x.get("is_new"))
        lead = max(fresh, key=lambda x: x["score"])
        out.append({
            "name": t["name"], "desc": t["desc"],
            "tag": "新起" if new_cnt >= max(2, len(fresh) * 0.6)
            else ("升温" if len(fresh) >= 20 or len(authors) >= 6 else "持续"),
            "count": len(fresh), "authors": len(authors), "new": new_cnt,
            "top_score": lead["score"], "lead": lead, "items": thumbs,
        })
    out.sort(key=lambda x: (x["count"], x["authors"], x["top_score"]), reverse=True)
    return out[:limit]
