"""Data-grounded news briefs for the headline section.

Every number, video title, author and threshold check below is computed from
the current issue's monitored signals and data clusters. No editorial claim is
invented: the "news" reads as a factual report of what the data shows today.
"""

from __future__ import annotations

from collections import Counter

from . import metrics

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


TEMPLATE_HINTS = {
    "parody": "名场面换台词，短平快反转",
    "potter": "角色关系改写，适合连载",
    "创造公开赛": "活动话题 + 高辨识度设定",
    "christmas": "节日场景 + 熟悉角色二创",
    "pharaoh": "痛觉转移 + 惨叫卡点",
    "thanos": "经典台词 + 响指反差",
}


def _span_days(group: list[dict]) -> int:
    from datetime import date
    ds = sorted({(s.get("published") or "")[:10] for s in group if len((s.get("published") or "")) >= 10})
    if len(ds) < 2:
        return 1
    try:
        return max(1, (date.fromisoformat(ds[-1]) - date.fromisoformat(ds[0])).days)
    except ValueError:
        return 1


def _news_from_cluster(c: dict, date_display: str) -> dict:
    group = sorted(c["members"] or c["top"], key=lambda x: (x.get("hot_index", 0), x["views"]), reverse=True)
    lead = group[0]
    tok = c["token"]
    label = c.get("label") or _label(tok, group)
    count = len(group)
    authors = {s.get("author") or s.get("channel") or "" for s in group}
    authors.discard("")
    n_authors = len(authors)
    views = sum(s["views"] for s in group)
    delta = sum(s.get("delta_views", 0) for s in group)
    avg_vel = round(sum(s.get("velocity", 0) for s in group) / count, 1)
    max_ratio = max((s.get("ratio", 0) for s in group), default=0)
    plats = sorted({s.get("platform", "") for s in group if s.get("platform")})
    span = _span_days(group)
    date_short = date_display.split()[0] if date_display else ""
    kicker = f"热点快报 · {date_short} · {' / '.join(plats) if plats else '全平台'}"

    # Short reference-style title: what the template is + how many accounts follow.
    title = f"{label}，{n_authors}个账号在做" if n_authors >= 2 else f"{label}，{count}条同题"
    sub = f"{count} 条 · {metrics.fmt_num(views)}播放" + (f" · Δ+{metrics.fmt_num(delta)}" if delta >= 1000 else "")
    lead_text = (
        f"近 {span} 天 {n_authors} 个账号跟做，合计 {metrics.fmt_num(views)}播放；"
        f"最高 {max_ratio:.1f}× 粉丝倍数。"
    )
    facts = [
        {"value": metrics.fmt_num(views), "label": "总播放"},
        {"value": str(n_authors), "label": "跟风账号"},
        {
            "value": f"{max_ratio:.1f}×" if max_ratio >= 2 else (metrics.fmt_num(avg_vel) + "/h"),
            "label": "最高倍数" if max_ratio >= 2 else "平均增速",
        },
    ]
    n_break = sum(1 for s in group if s.get("breakout"))
    judge = f"{count} 条过四道门槛，{n_break} 条触发爆发线。"
    hint = TEMPLATE_HINTS.get(tok, "同题多账号复刻，先看代表视频")
    watch = f"{hint}；{' / '.join(plats) if plats else '全平台'}在跟。"

    strength = sum(s.get("hot_index", 0) for s in group) + n_authors * 6 + count * 3 + min(delta, 100000) / 2000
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


# Mutually exclusive, easy-to-scan categories for the index section.
CATEGORIES = [
    {
        "id": "ai-video", "label": "AI 创意视频",
        "desc": "视频生成模型、AI 短片、动画与 VFX，可就地播放",
        "match": lambda x: x.get("topic") == "AI 创意视频"
        and x["source"] not in {"x_mention", "instagram_mention"},
    },
    {
        "id": "social", "label": "海外社媒",
        "desc": "Bluesky、Mastodon 原帖与 Product Hunt、Hugging Face 动态",
        "match": lambda x: x["source"] in {"bluesky", "mastodon", "producthunt", "huggingface"},
    },
    {
        "id": "dev", "label": "开源与模型",
        "desc": "GitHub Trending、Hacker News 与 AI 模型、智能体项目",
        "match": lambda x: x.get("topic") in {"开发者工具与开源", "AI 模型与智能体"}
        and x["source"] not in {"bluesky", "mastodon", "producthunt", "huggingface"},
    },
    {
        "id": "design", "label": "设计工具",
        "desc": "创意软件、界面设计与创作流程",
        "match": lambda x: x.get("topic") == "设计工具与创作流程"
        and x["source"] not in {"bluesky", "mastodon", "producthunt", "huggingface"},
    },
    {
        "id": "mentions", "label": "X · IG 转引",
        "desc": "公开媒体对 X / Instagram 帖子的报道，非原帖直连",
        "match": lambda x: x["source"] in {"x_mention", "instagram_mention"},
    },
    {
        "id": "industry", "label": "行业观察",
        "desc": "平台动态、版权与社区讨论",
        "match": lambda x: x.get("topic") == "行业与社区观察"
        and x["source"] not in {"bluesky", "mastodon", "producthunt", "huggingface"},
    },
]


def build_categories(items: list[dict]) -> list[dict]:
    """Partition items into clear, non-overlapping categories."""
    used = set()
    result = []
    for c in CATEGORIES:
        group = [x for x in items if id(x) not in used and c["match"](x)]
        used.update(id(x) for x in group)
        group.sort(key=lambda x: (bool(x.get("embed")), bool(x.get("is_new")), x["score"]), reverse=True)
        result.append({
            "id": c["id"], "label": c["label"], "desc": c["desc"],
            "count": len(group), "items": group,
        })
    # Safety net for any item missed by the partition rules.
    leftover = [x for x in items if id(x) not in used]
    if leftover:
        result[0]["items"].extend(leftover)
        result[0]["count"] += len(leftover)
    return result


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
