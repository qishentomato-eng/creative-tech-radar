"""Rule-based relevance, percentile heat, topic grouping and trend labels.

No LLM and no paid API: every number shown on the page is computed from public data.
"""

from __future__ import annotations

import math
import re
from datetime import datetime, timedelta, timezone
from collections import defaultdict

from . import config, metrics


def _parse_iso(s: str) -> datetime:
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return datetime.now(timezone.utc)


def _noise(text: str) -> bool:
    low = text.lower()
    return any(w in low for w in config.EXCLUDE_WORDS)


def classify(text: str) -> tuple[str, str, float, bool]:
    """Return (topic_label, topic_slug, relevance_strength, has_specific_hit)."""
    low = text.lower()
    best = ("行业与社区观察", "industry", 0.0, False)
    for label, slug, words in config.TOPICS:
        hits = 0.0
        specific = False
        for w in words:
            if w in low:
                hits += 3.0 if " " in w else 2.0
                if w not in config.GENERIC_WORDS:
                    specific = True
        score_tuple = (hits, specific)
        if score_tuple > (best[2], best[3]):
            best = (label, slug, hits, specific)
    return best


def _percentiles(items: list[dict], key: str) -> None:
    if not items:
        return
    ordered = sorted(items, key=lambda x: x.get(key, 0.0))
    n = len(ordered)
    for i, item in enumerate(ordered):
        item[key + "_pct"] = round(100.0 * (i + 1) / n, 1)


def score_items(items: list[dict]) -> list[dict]:
    clean = []
    for it in items:
        text = f"{it['title']} {it.get('summary', '')} {it.get('channel', '')}"
        if it.get("source") in ("yt_hot", "bili_popular"):
            # Hot-feed videos are only admitted when the text itself carries AI evidence;
            # a plain viral clip that merely surfaced in a popular feed is not an AI hotspot.
            if not metrics.has_ai_evidence(
                f"{it['title']} {it.get('summary', '')} {it.get('channel', '')} {it.get('author', '')}"
            ):
                continue
        if _noise(text):
            continue
        label, slug, rel, specific = classify(text)
        if it.get("source") in ("yt_hot", "bili_popular"):
            # Passed the AI-evidence gate above and comes from an AI hotspot feed:
            # label it as AI creative video regardless of single-word classifier noise.
            label, slug, rel, specific = "AI 创意视频", "ai-video", max(rel, 3.0), True
        it["topic"] = label
        it["topic_slug"] = slug
        it["relevance_raw"] = rel
        it["has_specific_hit"] = specific
        if rel >= 2:
            clean.append(it)

    by_source: dict[str, list[dict]] = defaultdict(list)
    for it in clean:
        by_source[it["source"]].append(it)
    # YouTube heat is absolute freshness (RSS has no view count); other sources use
    # within-source percentile, with zero-engagement social posts capped low.
    for name, group in by_source.items():
        if name == "youtube":
            for it in group:
                it["raw_score_pct"] = round(float(it["raw_score"]), 1)
        elif name == "yt_hot":
            # Absolute view count + breakout ratio, both captured from public pages.
            for it in group:
                m = it.get("metrics", {})
                views = int(m.get("views", 0) or 0)
                ratio = float(m.get("ratio", 0) or 0)
                age = m.get("age_hours")
                heat = (
                    min(70.0, math.log10(views + 1) * 12.0)
                    + min(20.0, ratio / 4.0)
                    + (10.0 if age is not None and age <= 168 else 0.0)
                )
                it["raw_score"] = round(min(100.0, heat), 1)
                it["raw_score_pct"] = it["raw_score"]
        else:
            _percentiles(group, "raw_score")
            if name in ("bluesky", "mastodon", "huggingface", "x_mention", "instagram_mention"):
                for it in group:
                    if float(it["raw_score"]) <= 0:
                        it["raw_score_pct"] = min(float(it["raw_score_pct"]), 32.0)

    scored = []
    for it in clean:
        rel_pct = min(100.0, it["relevance_raw"] / 9.0 * 100.0)
        heat = it.get("raw_score_pct", 0.0)
        it["heat"] = heat
        it["relevance"] = round(rel_pct, 1)
        it["score"] = round(0.45 * heat + 0.55 * rel_pct, 1)
        # Short social posts are noisy; keep them visible but below strong video/project signals.
        if it["source"] in ("bluesky", "mastodon", "x_mention", "instagram_mention"):
            it["score"] = round(it["score"] - 9.0, 1)
        if it["has_specific_hit"] or it.get("raw_score_pct", 0.0) >= 55:
            scored.append(it)
    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored


def build_topics(items: list[dict], history: list[dict] | None = None) -> list[dict]:
    """Group scored items by topic and attach a transparent trend label + signals."""
    now = datetime.now(timezone.utc)
    week_ago = now - timedelta(days=7)
    groups: dict[str, list[dict]] = defaultdict(list)
    for it in items:
        groups[it["topic"]].append(it)

    # Historical topic counts from previous issues (6-hour cadence).
    hist_counts: dict[str, list[int]] = defaultdict(list)
    for issue in (history or [])[-config.HISTORY_LOOKBACK:]:
        for t in issue.get("topics", []):
            hist_counts[t["topic"]].append(t.get("count", 0))

    topics = []
    for label, group in groups.items():
        recent = [x for x in group if _parse_iso(x["published"]) >= week_ago]
        recent_yt = [x for x in recent if x["source"] == "youtube"]
        channels = sorted({x["author"] for x in recent_yt})
        distinct_sources = len({x["source"] for x in group})
        social = sorted({x["source_label"] for x in group if x["source"] in
                         ("bluesky", "mastodon", "producthunt", "huggingface", "x_mention", "instagram_mention")})

        signals = []
        if len(channels) >= 2:
            signals.append(f"{len(channels)} 个 YouTube 频道近 7 天发布")
        if distinct_sources >= 2:
            signals.append(f"{distinct_sources} 个公开来源同时出现")
        if social:
            signals.append("社媒：" + " / ".join(social[:3]))
        top = max(group, key=lambda x: x["score"])
        signals.append(f"最高热度：{top['source_label']}")

        avg_prev = sum(hist_counts.get(label, [])) / max(1, len(hist_counts.get(label, [])))
        if avg_prev and len(group) > avg_prev * 1.35:
            tag, tag_note = "升温", f"较近 3 天均值 {avg_prev:.1f} 条上升"
        elif len(channels) >= 3:
            tag, tag_note = "新起", "多频道近期集中发布"
        elif distinct_sources >= 4:
            tag, tag_note = "观察", f"{distinct_sources} 个来源同时出现"
        elif distinct_sources >= 2:
            tag, tag_note = "观察", "出现两条以上独立信号"
        else:
            tag, tag_note = "持续", "单一信号，持续关注"

        topics.append({
            "topic": label,
            "topic_slug": group[0]["topic_slug"],
            "tag": tag,
            "tag_note": tag_note,
            "count": len(group),
            "recent_count": len(recent),
            "signals": signals[:3],
            "top_score": top["score"],
            "items": sorted(group, key=lambda x: x["score"], reverse=True)[:5],
        })
    topics.sort(key=lambda t: (t["count"] * 1.5 + t["top_score"], t["count"]), reverse=True)
    return topics


def make_brief(items: list[dict], topics: list[dict], tracking: dict | None = None) -> str:
    """One-sentence editorial summary generated from ranked facts, no model calls."""
    if not items:
        return "这一期没有捕获到足够的公开内容，稍后再来看。"
    lead = items[0]
    dominant = max(topics, key=lambda t: t["count"]) if topics else None
    sources = sorted({x["source_label"] for x in items})
    source_text = "、".join(sources[:5]) + (f" 等 {len(sources)} 个公开来源" if len(sources) > 5 else " 等公开来源")
    pieces = [
        f"本期从 {source_text}收录 {len(items)} 条内容，归为 {len(topics)} 个方向；"
        f"其中「{dominant['topic']}」最集中（{dominant['count']} 条），"
        f"单条最高分来自 {lead['source_label']} 的「{lead['title'][:46]}{'…' if len(lead['title']) > 46 else ''}」。"
    ]
    if tracking:
        pieces.append(
            f"跨期追踪：新出现 {tracking.get('new',0)} 条，连续在榜 {tracking.get('continuous',0)} 条，"
            f"热度上升 {tracking.get('rising',0)} 条。"
        )
    rising = [t for t in topics if t["tag"] in ("新起", "升温")]
    rising.sort(key=lambda t: (t["topic"] == "AI 创意视频", t["count"]), reverse=True)
    if rising:
        names = "、".join(t["topic"] for t in rising[:2])
        pieces.append(f"值得先看的是：{names}，判断依据写在各卡片下方。")
    else:
        pieces.append("各方向节奏平稳，可以从下方视觉索引里按来源细看。")
    return "".join(pieces)
