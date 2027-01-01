"""Creative-template trend detection: accounts following a meme, not single hits.

All counts come from captured items/signals. Predefined classic templates
(e.g. "well well well" villain entrance) are never fabricated: when no current
item matches, they are reported as "本期未检出".
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict

from . import config, metrics


def _match(text: str, keywords: list[str]) -> bool:
    low = (text or "").lower()
    for kw in keywords:
        k = kw.lower()
        if k.isascii():
            if re.search(r"(?<![a-z0-9])" + re.escape(k) + r"(?![a-z0-9])", low):
                return True
        elif k in low:
            return True
    return False


def _item_text(it: dict) -> str:
    return " ".join([
        it.get("title", ""), it.get("summary", ""),
        it.get("channel", ""), it.get("author", ""),
    ])


def _platform(it: dict) -> str:
    m = it.get("metrics", {})
    return m.get("platform") or it.get("platform") or it.get("source_label", "").split()[0]


def _author(it: dict) -> str:
    return (it.get("author") or it.get("channel") or it.get("source_label") or "匿名").strip()


def _published(it: dict) -> str:
    pub = it.get("published") or it.get("metrics", {}).get("published") or ""
    return pub[:10]


def _span_days(dates: list[str]) -> int:
    ds = sorted(d for d in dates if len(d) == 10)
    if len(ds) < 2:
        return 0
    from datetime import date
    try:
        return (date.fromisoformat(ds[-1]) - date.fromisoformat(ds[0])).days
    except ValueError:
        return 0


def _stage(authors: int, platforms: int, videos: int) -> str:
    if authors >= 5 or (authors >= 3 and platforms >= 2):
        return "已成群"
    if authors >= 2:
        return "跟风扩散"
    if videos >= 1:
        return "单点起势"
    return "本期未检出"


def _pack(name: str, short: str, origin: str, template: str, group: list[dict]) -> dict:
    group = sorted(group, key=lambda x: (
        x.get("hot_index", 0), x.get("metrics", {}).get("views", 0), x.get("score", 0)
    ), reverse=True)
    playable = [x for x in group if x.get("embed")]
    lead = playable[0] if playable else (group[0] if group else None)
    authors = sorted({_author(x) for x in group})
    platforms = sorted({_platform(x) for x in group})
    views = sum(int(x.get("views") or x.get("metrics", {}).get("views") or 0) for x in group)
    delta = sum(int(x.get("delta_views") or x.get("metrics", {}).get("delta_views") or 0) for x in group)
    ratios = [float(x.get("ratio") or x.get("metrics", {}).get("ratio") or 0) for x in group]
    max_ratio = max(ratios, default=0)
    fresh = sum(1 for x in group if x.get("is_new"))
    dates = [_published(x) for x in group]
    span = _span_days(dates)
    stage = _stage(len(authors), len(platforms), len(group))
    lead_views = int(lead.get("views") or lead.get("metrics", {}).get("views") or 0) if lead else 0
    if stage == "本期未检出":
        why = "本期未检出跟进视频"
    elif len(authors) >= 2:
        why = f"近 {max(1, span) + (1 if span == 0 else 0)} 天 {len(authors)} 个账号在做" + (
            f"，最高单条 {metrics.fmt_num(lead_views)}播放" if lead_views else ""
        )
    else:
        why = f"1 个账号在做，单条 {metrics.fmt_num(lead_views)}播放" if lead_views else "单点信号"
    samples = []
    seen_authors = set()
    for x in playable:
        a = _author(x)
        if a in seen_authors:
            continue
        seen_authors.add(a)
        samples.append(x)
        if len(samples) >= 3:
            break
    return {
        "id": short, "name": name, "short": short,
        "origin": origin, "template": template, "stage": stage,
        "videos": len(group), "playable": len(playable),
        "authors": len(authors), "platforms": platforms,
        "views": views, "delta": delta, "max_ratio": round(max_ratio, 1),
        "fresh": fresh, "span": span, "why": why,
        "lead": lead, "samples": samples,
    }


def build_trends(issue: dict, limit: int = 6) -> dict:
    """Return active creative-template trends + classic early-template lineage."""
    signals = issue.get("signals") or []
    items = issue.get("items") or []
    sig_urls = {s["url"] for s in signals}
    # Pool: all monitored hot videos + all items with AI evidence (dedup by URL).
    pool = list(signals)
    seen = set(sig_urls)
    for it in items:
        if it["url"] in seen:
            continue
        if not (it.get("embed") or it.get("metrics", {}).get("views")):
            continue
        if not metrics.has_ai_evidence(_item_text(it)):
            continue
        pool.append(it)
        seen.add(it["url"])

    classic, active = [], []
    covered: set[str] = set()
    for t in config.CREATIVE_TEMPLATES:
        group = [
            x for x in pool
            if int(x.get("views") or x.get("metrics", {}).get("views") or 0) >= 5000
            and _match(_item_text(x), t["keywords"])
        ]
        pack = _pack(t["name"], t["short"], t["origin"], t["template"], group)
        covered.update(x["url"] for x in group)
        if t["origin"] == "早期热点":
            classic.append(pack)
        else:
            active.append(pack)

    # Data-driven new clusters: title tokens shared by 2+ distinct authors.
    defs = issue.get("data_clusters") or metrics.build_data_clusters(signals)
    related_labels = {}
    try:
        from .analysis import TOKEN_LABELS
        related_labels = TOKEN_LABELS
    except ImportError:
        pass
    for c in defs:
        tok = c["token"]
        group = [
            s for s in signals
            if tok.lower() in (s.get("title", "") + " " + s.get("summary", "")).lower()
        ]
        if len({_author(x) for x in group}) < 2:
            continue
        if len(set(x["url"] for x in group) & covered) / max(1, len(group)) > 0.6:
            continue
        name = related_labels.get(tok, f"「{tok}」跟风群")
        short = related_labels.get(tok, tok)[:8]
        pack = _pack(name, short, "新起趋势", f"同题复刻 · {tok}", group)
        active.append(pack)
        covered.update(x["url"] for x in group)

    active = [a for a in active if a["videos"] > 0 and a["playable"] > 0]
    active.sort(key=lambda x: (x["authors"], x["videos"], x["views"]), reverse=True)
    classic.sort(key=lambda x: (x["videos"], x["views"]), reverse=True)
    return {"active": active[:limit], "classic": classic}
