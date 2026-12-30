"""Rule-based analysis of hot creative-video memes and breakout videos.

Every number shown comes from captured public fields (views, followers, upload
age, publication date). Editorial advice is kept separate from facts.
"""

from __future__ import annotations

import math
from collections import defaultdict

from . import config, metrics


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
    if days < 30:
        return f"{int(days)} 天前"
    return f"{int(days / 30)} 个月前"


def _text_of(it: dict) -> str:
    return " ".join([
        it.get("title", ""), it.get("summary", ""),
        it.get("channel", ""), str(it.get("metrics", {}).get("meme_cluster", "")),
    ]).lower()


def _cluster_id(it: dict) -> str:
    m = it.get("metrics", {})
    cid = m.get("meme_cluster")
    if cid and any(c["id"] == cid for c in config.HOT_MEME_CLUSTERS):
        return cid
    text = _text_of(it)
    for c in config.HOT_MEME_CLUSTERS:
        if any(k.lower() in text for k in c["keywords"]):
            return c["id"]
    return ""


def _format_tag(title: str, cluster_id: str) -> str:
    t = title.lower()
    if any(w in t for w in ["parody", "spoof", "恶搞", "meme", "梗", "funny", "dance"]):
        return "梗向二创"
    if any(w in t for w in ["vs", "duel", "battle", "对决", "fight"]):
        return "角色对决"
    if any(w in t for w in ["short film", "fan film", "动画", "短片", "episode"]):
        return "叙事短片"
    if cluster_id == "pharaoh":
        return "古埃及寓言"
    return "热梗改编"


HOW_BY_CLUSTER = {
    "pharaoh": [
        "抓一个能一句话讲清的「代价转移」设定，用固定视觉符号（红绳 / 壁画分层）降低理解成本",
        "把声音设计成记忆点：惨叫与配乐错位、卡点重复，方便观众二创套用",
        "留出句式填空位（「替 XX 疼的人」），让评论区与跟进视频替你扩散",
    ],
    "thanos": [
        "选全民熟知的经典桥段做反差改写，前 3 秒先给原片记忆点再翻转",
        "用换脸 / 换场景 / 台词重配制造「熟悉 + 意外」，比从零建世界观更快起量",
        "Follow 一条持续可续的系列（每期一个角色视角），吃同一 IP 的复利",
    ],
    "harrypotter": [
        "从角色关系切入（师徒 / 对手 / 双主角），比复述主线更容易引发站队讨论",
        "统一镜头语言与配色，让 AI 生成片段看起来像同一部「平行宇宙」作品",
        "把高辨识度台词或名场面做成系列模板，便于观众点播下一集",
    ],
    "aimeme": [
        "先锁定当下正在扩散的句式或音效，再决定画面；热点窗口通常只有 7–14 天",
        "把时长压到能循环观看的尺度，开头即给反转，减少铺垫",
        "同步准备 2–3 个变体（换角色 / 换场景 / 换职业），测试哪条先被推起来",
    ],
}

CARE_BASE = "播放/订阅倍数为抓取时快照，受平台推荐波动影响；影视 IP 二创注意肖像、版权与 AI 生成标识。"


def _cluster_narrative(c: dict, group: list[dict]) -> tuple[str, str]:
    """Write a data-grounded explanation + stage rationale from real captured fields."""
    top = group[0]
    m = top.get("metrics", {})
    views = int(m.get("views", 0) or 0)
    followers = int(m.get("followers", 0) or 0)
    ratio = float(m.get("ratio", 0) or 0)
    title = top.get("title", "")[:44]
    best_ratio = max(group, key=lambda x: float(x.get("metrics", {}).get("ratio", 0) or 0))
    br = float(best_ratio.get("metrics", {}).get("ratio", 0) or 0)
    bv = int(best_ratio.get("metrics", {}).get("views", 0) or 0)

    bits = [
        f"本轮公开检索命中 {c['count']} 条，合计 {fmt_num(c['total_views'])} 播放",
        f"海外 {c['overseas']} 条 / 中文 {c['cn']} 条",
    ]
    if c["fresh"]:
        bits.append(f"其中 {c['fresh']} 条本期新增")
    if views:
        bits.append(f"播放最高的《{title}》拿到 {fmt_num(views)} 播放")
        if followers:
            bits.append(f"来自 {fmt_num(followers)} 订阅的频道（{ratio:.1f} 倍）")
    if br >= 5 and bv >= 20_000:
        bits.append(f"另有《{best_ratio.get('title', '')[:36]}》达到 {br:.1f} 倍播放/订阅")
    brief = "；".join(bits) + "。"

    reasons = {
        "已成规模": f"总播放 {fmt_num(c['total_views'])} 且海外、中文两端都有作品，已不是单点爆款",
        "跨平台扩散": f"海外 {c['overseas']} 条、中文 {c['cn']} 条同时出现，且累计 {fmt_num(c['total_views'])} 播放",
        "海外萌芽": f"海外 {c['overseas']} 条、中文 {c['cn']} 条，累计仅 {fmt_num(c['total_views'])} 播放，尚未形成跨平台复刻",
        "持续发酵": f"累计 {fmt_num(c['total_views'])} 播放、{c['count']} 条作品在榜，仍有新跟进",
    }
    return brief, f"{c['stage']}：{reasons.get(c['stage'], reasons['持续发酵'])}。"


def build_meme_clusters(issue: dict, limit: int = 4) -> list[dict]:
    """Aggregate hot-meme items into defined clusters with real view totals."""
    items = issue.get("items", [])
    by_cluster: dict[str, list[dict]] = defaultdict(list)
    for it in items:
        cid = _cluster_id(it)
        # only real AI-evidence items feed the clusters
        if cid and metrics.has_ai_evidence(
            f"{it.get('title', '')} {it.get('summary', '')} {it.get('channel', '')} {it.get('author', '')}"
        ):
            by_cluster[cid].append(it)

    out = []
    for c in config.HOT_MEME_CLUSTERS:
        group = by_cluster.get(c["id"], [])
        if not group:
            continue
        group.sort(key=lambda x: (x.get("metrics", {}).get("views", 0), x.get("score", 0)), reverse=True)
        visuals = [x for x in group if x.get("thumbnail")]
        total_views = sum(int(x.get("metrics", {}).get("views", 0) or 0) for x in group)
        fresh = sum(1 for x in group if x.get("is_new"))
        overseas = sum(1 for x in group if x.get("metrics", {}).get("platform") in ("YouTube", "X", "Instagram"))
        cn = sum(1 for x in group if x.get("metrics", {}).get("platform") == "B站")
        if total_views >= 5_000_000:
            stage = "已成规模"
        elif overseas >= 8 and cn >= 3:
            stage = "跨平台扩散"
        elif cn == 0 and overseas < 20:
            stage = "海外萌芽"
        else:
            stage = "持续发酵"
        cluster = {
            "id": c["id"],
            "name": c["name"],
            "short": c["short"],
            "angle": c["angle"],
            "stage": stage,
            "count": len(group),
            "total_views": total_views,
            "fresh": fresh,
            "overseas": overseas,
            "cn": cn,
            "lead": visuals[0] if visuals else group[0],
            "thumbs": visuals[:3],
            "top": group[:3],
        }
        cluster["brief"], cluster["stage_reason"] = _cluster_narrative(cluster, group)
        cluster["how"] = HOW_BY_CLUSTER.get(c["id"], HOW_BY_CLUSTER["aimeme"])[:2]
        cluster["care"] = CARE_BASE
        out.append(cluster)
    out.sort(key=lambda c: (c["total_views"], c["count"]), reverse=True)
    return out[:limit]


def build_breakouts(issue: dict, limit: int = 4) -> list[dict]:
    """Identify low-follower / fast-breakout videos using verifiable ratios."""
    cands = []
    for it in issue.get("items", []):
        m = it.get("metrics", {})
        views = int(m.get("views", 0) or 0)
        followers = int(m.get("followers", 0) or 0)
        ratio = float(m.get("ratio", 0) or 0)
        age = m.get("age_hours")
        if views < config.BREAKOUT_MIN_VIEWS or followers < 100:
            continue
        if ratio < config.BREAKOUT_MIN_RATIO:
            continue
        if age is None or age > config.BREAKOUT_WINDOW_DAYS * 24:
            continue
        if not it.get("embed"):
            continue
        if not metrics.has_ai_evidence(
            f"{it.get('title', '')} {it.get('summary', '')} {it.get('channel', '')} {it.get('author', '')}"
        ):
            continue
        cands.append(it)

    # Balance breakout multiple with absolute reach so 16-subscriber noise doesn't dominate.
    cands.sort(
        key=lambda x: min(float(x["metrics"]["ratio"]), 300.0)
        * math.log10(int(x["metrics"]["views"]) + 1),
        reverse=True,
    )

    out = []
    used_channels: set[str] = set()
    for it in cands:
        m = it["metrics"]
        cid = _cluster_id(it) or m.get("meme_cluster", "aimeme")
        cluster = next((c for c in config.HOT_MEME_CLUSTERS if c["id"] == cid), config.HOT_MEME_CLUSTERS[-1])
        author = it.get("author", "")
        if (author, cid) in used_channels:
            continue
        used_channels.add((author, cid))
        views = int(m["views"])
        followers = int(m["followers"])
        ratio = float(m["ratio"])
        age_text = fmt_age(m.get("age_hours"))

        why = (
            f"发布 {age_text}，{fmt_num(followers)} 订阅的频道拿到 {fmt_num(views)} 播放，"
            f"播放/订阅达 {ratio:.1f} 倍；归属于「{cluster['name']}」信号簇。"
        )
        how = HOW_BY_CLUSTER.get(cid, HOW_BY_CLUSTER["aimeme"])
        out.append({
            "title": it["title"],
            "url": it["url"],
            "thumbnail": it.get("thumbnail", ""),
            "thumbnail_fallback": it.get("thumbnail_fallback", ""),
            "embed": it.get("embed", ""),
            "platform": m.get("platform", "YouTube"),
            "author": author,
            "views": views,
            "followers": followers,
            "ratio": round(ratio, 1),
            "age_text": age_text,
            "cluster": cluster["name"],
            "cluster_id": cid,
            "format": _format_tag(it["title"], cid),
            "why": why,
            "how": how,
            "care": CARE_BASE,
        })
        if len(out) >= limit:
            break
    return out


def viral_stats(issue: dict) -> dict:
    clusters = build_meme_clusters(issue, limit=10)
    breakouts = build_breakouts(issue, limit=10)
    hot_items = [x for x in issue.get("items", []) if x.get("source") in ("yt_hot", "bili_popular")]
    return {
        "clusters": len(clusters),
        "hot": len(hot_items),
        "breakouts": len(breakouts),
        "top_ratio": breakouts[0]["ratio"] if breakouts else 0,
    }
