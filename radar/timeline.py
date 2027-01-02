"""Data-driven AI creative-video hotspot timeline.

Builds `site/timeline.html` and `site/data/timeline.json` from the current issue
and recent snapshots. Every date, view count and ratio comes from captured public
fields; forward-looking items are explicitly labelled as inferred 14-day windows,
never as confirmed event schedules.
"""

from __future__ import annotations

import html
import json
import re
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from . import config, render, seo, viral

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
DATA = SITE / "data"
WEEKDAYS = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
WINDOW_DAYS = config.BREAKOUT_WINDOW_DAYS


def e(x) -> str:
    return html.escape(str(x or ""), quote=True)


def _beijing_now() -> datetime:
    return datetime.now(timezone(timedelta(hours=8)))


def _issue_time(issue: dict) -> datetime:
    raw = issue.get("generated_at") or ""
    try:
        dt = datetime.fromisoformat(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone(timedelta(hours=8)))
    except (ValueError, TypeError):
        return _beijing_now()


def _parse_date(it: dict, ref: datetime) -> date | None:
    raw = it.get("published") or ""
    if raw:
        try:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone(timedelta(hours=8))).date()
        except (ValueError, TypeError):
            pass
    age = (it.get("metrics") or {}).get("age_hours")
    if age is not None:
        try:
            return (ref - timedelta(hours=float(age))).date()
        except (ValueError, TypeError):
            return None
    return None


def _norm_url(u: str) -> str:
    return (u or "").strip().rstrip("/")


def _cluster_of(it: dict) -> str:
    return viral._cluster_id(it) or (it.get("metrics") or {}).get("meme_cluster", "")


def _lane_of(it: dict) -> str:
    if it.get("source") in ("yt_hot", "bili_popular") or _cluster_of(it):
        return "meme"
    return "tool"


def _event(it: dict, ref: datetime, d: date) -> dict:
    m = it.get("metrics") or {}
    views = int(m.get("views", 0) or 0)
    followers = int(m.get("followers", 0) or 0)
    ratio = float(m.get("ratio", 0) or 0)
    age = m.get("age_hours")
    age_txt = viral.fmt_age(age) if age is not None else f"{d.month} 月 {d.day} 日"
    cid = _cluster_of(it)
    cluster = next((c for c in config.HOT_MEME_CLUSTERS if c["id"] == cid), None)
    lane = _lane_of(it)
    is_breakout = views >= config.BREAKOUT_MIN_VIEWS and followers >= 100 and ratio >= config.BREAKOUT_MIN_RATIO
    source_label = it.get("source_label") or it.get("source", "")
    channel = it.get("channel") or it.get("author") or ""
    extra_bits = []
    if m.get("stars"):
        extra_bits.append(f"★ {int(m['stars']):,}")
    if m.get("stars_today"):
        extra_bits.append(f"+{int(m['stars_today']):,} today")
    if m.get("score"):
        extra_bits.append(f"{int(m['score'])} HN points")
    if m.get("comments"):
        extra_bits.append(f"{int(m['comments'])} comments")
    if m.get("likes"):
        extra_bits.append(f"♥ {int(m['likes']):,}")
    if m.get("downloads"):
        extra_bits.append(f"↓ {int(m['downloads']):,}")
    if m.get("rank"):
        extra_bits.append(f"Rank #{m['rank']}")

    if lane == "meme":
        angle = cluster["angle"] if cluster else "近期在公开平台扩散的创意二创与热梗素材"
        data_bits = [f"{source_label} · {channel}" if channel else source_label]
        if views:
            data_bits.append(f"{viral.fmt_num(views)} 播放")
        if followers:
            data_bits.append(f"{viral.fmt_num(followers)} 订阅 / {ratio:.1f} 倍")
        data_bits.append(age_txt)
        explain = f"{angle}。这条在 {age_txt} 录得 {'、'.join(data_bits[1:])}，可作为判断该梗是否仍在扩散的实数样本。"
        relation = (viral.HOW_BY_CLUSTER.get(cid, viral.HOW_BY_CLUSTER["aimeme"])[0]
                    if cid else "先看前 3 秒的钩子与反转结构，再决定能换哪一层素材做自己的版本。")
    else:
        score = float(it.get("score", 0) or 0)
        explain = f"{source_label} 在 {d.strftime('%m 月 %d 日')} 收录这条「{it.get('topic', '创意技术')}」方向动态；当期热度分 {score:.0f}"
        if extra_bits:
            explain += "，公开指标为 " + " / ".join(extra_bits[:3])
        explain += "。"
        if views:
            explain += f"公开视频播放 {viral.fmt_num(views)}。"
        relation = ("把它当作当期工具或模型的一手样本：先记录画面、节奏与生成限制，"
                    "再用同一条提示词或镜头做一次可对照的复现。")

    return {
        "id": "ev-" + re.sub(r"[^a-zA-Z0-9]+", "-", _norm_url(it.get("url", "")))[-28:].strip("-") or f"ev-{d.isoformat()}",
        "date": d.isoformat(),
        "date_cn": f"{d.month} 月 {d.day} 日",
        "weekday": WEEKDAYS[d.weekday()],
        "lane": lane,
        "title": it.get("title", ""),
        "url": it.get("url", ""),
        "thumbnail": it.get("thumbnail", ""),
        "thumbnail_fallback": it.get("thumbnail_fallback", ""),
        "embed": it.get("embed", ""),
        "source": it.get("source", ""),
        "source_label": source_label,
        "channel": channel,
        "topic": it.get("topic", ""),
        "views": views,
        "followers": followers,
        "ratio": round(ratio, 1),
        "age_text": age_txt,
        "extra_metrics": extra_bits[:3],
        "score": float(it.get("score", 0) or 0),
        "cluster": cluster["name"] if cluster else "",
        "cluster_id": cid,
        "big": bool(is_breakout or (lane == "meme" and views >= 200_000) or float(it.get("score", 0) or 0) >= 75),
        "explain": explain,
        "relation": relation,
    }


def _monitor_cards(issue: dict) -> list[dict]:
    """Status cards derived from metric-screened signals, not calendar guesses."""
    from . import metrics as mx

    signals = issue.get("signals") or mx.build_signals(issue)
    out = []
    for s in signals[:4]:
        if s["surge"]:
            status, color = "跨期跃升", "st-coral"
        elif s["breakout"]:
            status, color = "破圈候选", "st-lime"
        elif s["fast"]:
            status, color = "快增", "st-violet"
        else:
            status, color = "高指数", "st-sky"
        out.append({
            "id": "sig-" + str(s["rank"]), "status": status, "color": color,
            "index": s["hot_index"], "title": s["title"], "url": s["url"],
            "thumbnail": s["thumbnail"], "thumbnail_fallback": s["thumbnail_fallback"],
            "embed": s["embed"], "platform": s["platform"], "views": s["views"],
            "followers": s["followers"], "ratio": s["ratio"],
            "velocity": s["velocity"], "delta_views": s["delta_views"],
            "growth": s["growth"], "appearances": s["appearances"],
            "age_text": s["age_text"], "grade": s["grade"],
            "basis": f"热点指数 {s['hot_index']:.1f}（池内第 {s['rank']} 位）· 分级 {s['grade']}；状态由指标阈值判定，非日程预测。",
            "reason": (
                f"{mx.fmt_num(s['views'])} 播放 / {mx.fmt_num(s['followers']) if s['followers'] else '未标注'} 订阅，"
                f"{s['ratio']:.1f}× 破圈倍数，{mx.fmt_num(s['velocity'])} 播放/h；"
                f"本期 Δ +{mx.fmt_num(s['delta_views'])}（{s['growth'] * 100:.1f}%），已在榜 {s['appearances']} 期。"
            ),
        })
    return out


def _history(past_issues: list[dict]) -> list[dict]:
    """YouTube / B站 hotspot appearances across captured snapshots."""
    state: dict[str, dict] = {}
    for issue in past_issues:
        day = issue.get("date") or ""
        for it in issue.get("items", []):
            if it.get("source") not in ("yt_hot", "bili_popular"):
                continue
            key = _norm_url(it.get("url", ""))
            if not key:
                continue
            m = it.get("metrics") or {}
            cur = state.setdefault(key, {
                "title": it.get("title", ""), "url": it["url"],
                "channel": it.get("channel", ""), "thumbnail": it.get("thumbnail", ""),
                "thumbnail_fallback": it.get("thumbnail_fallback", ""),
                "embed": it.get("embed", ""), "views": 0, "ratio": 0.0,
                "first_seen": day, "last_seen": day, "appearances": 0,
                "cluster_id": viral._cluster_id(it),
            })
            cur["appearances"] += 1
            cur["last_seen"] = day
            cur["views"] = max(cur["views"], int(m.get("views", 0) or 0))
            cur["ratio"] = max(cur["ratio"], float(m.get("ratio", 0) or 0))
    out = sorted(state.values(), key=lambda x: (x["appearances"], x["views"]), reverse=True)
    for x in out:
        x["ratio"] = round(x["ratio"], 1)
        x["views_text"] = viral.fmt_num(x["views"])
        x["cluster"] = next((c["short"] for c in config.HOT_MEME_CLUSTERS if c["id"] == x["cluster_id"]), "")
    return out[:12]


def build_timeline(issue: dict, past_issues: list[dict] | None = None) -> dict:
    ref = _issue_time(issue)
    today = ref.date()
    start = today - timedelta(days=180)
    events: dict[str, dict] = {}
    for it in issue.get("items", []):
        d = _parse_date(it, ref)
        if d is None or d < start or d > today + timedelta(days=1):
            continue
        ev = _event(it, ref, d)
        prior = events.get(_norm_url(ev["url"]))
        # Keep the richer variant (thumbnail / higher views) when duplicate URLs exist.
        if prior is None or (bool(ev["thumbnail"]), ev["views"]) > (bool(prior["thumbnail"]), prior["views"]):
            events[_norm_url(ev["url"])] = ev

    all_events = sorted(events.values(), key=lambda x: (x["date"], x["big"], x["views"], x["score"]), reverse=True)

    # Cap monthly event density so the axis and monthly details stay readable.
    by_month_lane: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for ev in all_events:
        by_month_lane[(ev["date"][:7], ev["lane"])].append(ev)
    kept: list[dict] = []
    for (_, _), group in by_month_lane.items():
        group.sort(key=lambda x: (x["big"], x["views"] if x["lane"] == "meme" else 0, x["score"]), reverse=True)
        limit = 8 if group[0]["lane"] == "meme" else 5
        kept.extend(group[:limit])
    kept.sort(key=lambda x: (x["date"], x["views"], x["score"]), reverse=True)

    months_map: dict[str, dict] = {}
    cursor = date(start.year, start.month, 1)
    while cursor <= date(today.year, today.month, 1):
        key = cursor.strftime("%Y-%m")
        months_map[key] = {
            "key": key, "label": f"{cursor.year} 年 {cursor.month} 月",
            "short": f"{cursor.month} 月", "past": cursor <= date(today.year, today.month, 1),
            "events": [],
        }
        cursor = date(cursor.year + (cursor.month == 12), cursor.month % 12 + 1, 1)
    for ev in kept:
        months_map.setdefault(ev["date"][:7], {
            "key": ev["date"][:7], "label": ev["date"][:7], "short": ev["date"][5:7] + " 月",
            "past": True, "events": [],
        })["events"].append(ev)
    months = [months_map[k] for k in sorted(months_map)]

    return {
        "generated_at": issue.get("generated_at", ref.isoformat(timespec="seconds")),
        "date_display": issue.get("date_display", today.strftime("%Y.%m.%d")),
        "site_name": issue.get("site_name", config.SITE_NAME),
        "site_name_en": issue.get("site_name_en", config.SITE_NAME_EN),
        "site_by": issue.get("site_by", config.SITE_BY),
        "range_start": start.strftime("%Y 年 %m 月"),
        "range_end": (today + timedelta(days=180)).strftime("%Y 年 %m 月"),
        "today": today.isoformat(),
        "today_cn": f"{today.year} 年 {today.month} 月 {today.day} 日",
        "window_days": WINDOW_DAYS,
        "stats": {
            "events": len(kept),
            "meme": sum(1 for x in kept if x["lane"] == "meme"),
            "tool": sum(1 for x in kept if x["lane"] == "tool"),
            "big": sum(1 for x in kept if x["big"]),
            "sources": len({x["source"] for x in kept}),
        },
        "monitor": issue.get("monitor") or {},
        "signals_top": _monitor_cards(issue),
        "months": months,
        "history": _history(past_issues or []),
        "brief": issue.get("brief", ""),
    }


TIMELINE_CSS = """
/* Timeline page additions - shares render.CSS design tokens */
.tl-hero{padding:62px 0 56px;border-bottom:1px solid var(--line);position:relative;overflow:hidden}
.tl-hero .blob{position:absolute;border-radius:50%;filter:blur(2px);opacity:.3}
.tl-hero .b1{width:300px;height:300px;background:var(--violet);right:-90px;top:-120px}
.tl-hero .b2{width:190px;height:190px;background:var(--lime);right:18%;bottom:-120px;opacity:.16}
.tl-hero h1{margin:12px 0 16px;font-size:clamp(34px,4.6vw,54px);font-weight:900;letter-spacing:-.04em;line-height:1.12}
.tl-hero h1 em{font-style:normal;color:var(--lime)}
.tl-hero p{max-width:760px;margin:0 0 22px;color:var(--sub);font-size:14px;line-height:1.8}
.tl-meta{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-bottom:16px}
.tl-jump{display:flex;gap:8px;flex-wrap:wrap}
.tl-jump a{border:1px solid var(--line);border-radius:8px;padding:7px 14px;font-size:12px;font-weight:700;background:var(--panel)}
.tl-jump a:hover{border-color:var(--lime);color:var(--lime)}
.lane-head{display:flex;justify-content:space-between;align-items:flex-end;gap:16px;flex-wrap:wrap;margin-bottom:20px}
.lane-head h2{margin:6px 0 6px;font-size:clamp(24px,3vw,34px);font-weight:900;letter-spacing:-.03em}
.lane-head p{margin:0;color:var(--sub);font-size:13px;max-width:720px}
.lane-switch{display:flex;gap:7px;flex-wrap:wrap}
.lane-btn{border:1px solid var(--line);background:transparent;color:var(--sub);border-radius:8px;
 padding:8px 14px;font-size:12px;font-weight:700;cursor:pointer;font-family:inherit}
.lane-btn.on{background:var(--lime);color:#101208;border-color:var(--lime)}
.lane-btn[data-lane="tool"].on{background:var(--violet);color:#fff;border-color:var(--violet)}
.win-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px}
.win-card{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:12px;display:flex;flex-direction:column;gap:9px}
.win-card:nth-child(1){border-top:3px solid var(--coral)}
.win-card:nth-child(2){border-top:3px solid var(--lime)}
.win-card:nth-child(3){border-top:3px solid var(--violet)}
.win-card:nth-child(4){border-top:3px solid var(--sky)}
.win-top{display:flex;gap:10px;align-items:center}
.win-count{background:var(--coral);color:#fff;border-radius:8px;padding:6px 10px;font-family:ui-monospace,Menlo,monospace;
 font-weight:900;font-size:11px;line-height:1.2;text-align:center;transform:rotate(-2deg);flex:none}
.win-count b{font-size:21px;display:block}
.win-title{font-size:14px;font-weight:800;line-height:1.4}
.win-title a:hover{color:var(--lime)}
.win-num{font-family:ui-monospace,Menlo,monospace;font-size:11px;color:var(--lime);font-weight:700}
.win-text{font-size:11.5px;color:var(--sub);line-height:1.6;margin:0}
.win-basis{font-size:10px;color:var(--sub);border-top:1px dashed var(--line);padding-top:7px;margin-top:auto;opacity:.85}
.axis-wrap{position:relative;border:1px solid var(--line);border-radius:16px;background:var(--panel);padding:20px 18px 22px;overflow:hidden}
.axis-hint{font-size:11px;color:var(--sub);margin:0 0 14px;display:flex;justify-content:space-between;gap:10px;flex-wrap:wrap}
.axis-today-dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--lime);margin-right:5px}
.axis-scroll{overflow-x:auto;position:relative;padding-bottom:12px;scrollbar-color:var(--violet) transparent}
.axis-inner{display:flex;gap:0;min-width:max-content;position:relative;border-top:2px solid var(--line);padding-top:18px}
.axis-today{position:absolute;top:0;bottom:0;width:2px;background:var(--lime);z-index:3;pointer-events:none}
.axis-today span{position:absolute;top:-2px;left:-26px;background:var(--lime);color:#101208;
 font-size:10px;font-weight:900;padding:2px 7px;border-radius:0 0 5px 5px;white-space:nowrap}
.axis-month{width:196px;flex:none;padding:0 10px;border-left:1px dashed var(--line);position:relative}
.axis-month h4{margin:0 0 12px;font-size:12px;font-weight:800;color:var(--lime)}
.axis-ev{display:block;position:relative;border-radius:9px;background:var(--panel-hi);border:1px solid var(--line);
 margin-bottom:9px;overflow:hidden;transition:transform .18s,border-color .18s}
.axis-ev:hover{transform:translateX(3px);border-color:var(--lime)}
.axis-ev.big{border-color:var(--coral)}
.axis-ev img{width:100%;aspect-ratio:16/9;object-fit:cover;background:#08080A}
.axis-ev .ax-cap{padding:7px 9px;font-size:11px;font-weight:700;line-height:1.4}
.axis-ev .ax-date{font-family:ui-monospace,Menlo,monospace;font-size:10px;color:var(--lime);margin-right:5px}
.axis-ev.big .ax-date{color:var(--coral)}
.axis-empty{font-size:11px;color:var(--sub);opacity:.65;padding:10px 0}
.month-list{display:flex;flex-direction:column;gap:20px}
.month-block{border:1px solid var(--line);border-radius:14px;background:var(--panel);overflow:hidden}
.month-block summary{cursor:pointer;padding:16px 22px;font-size:16px;font-weight:800;list-style:none;
 display:flex;align-items:center;gap:12px}
.month-block summary::-webkit-details-marker{display:none}
.month-block summary:before{content:"+";color:var(--lime);font-family:ui-monospace,Menlo,monospace;font-size:18px}
.month-block[open] summary:before{content:"−"}
.month-block summary small{font-size:11px;color:var(--sub);font-weight:600}
.ev-list{padding:0 22px 20px;display:flex;flex-direction:column;gap:14px}
.ev{display:grid;grid-template-columns:110px minmax(0,1fr);gap:18px;padding:16px 0;border-top:1px dashed var(--line)}
.ev-date{font-family:ui-monospace,Menlo,monospace;color:var(--lime);font-size:13px;font-weight:800}
.ev-date small{display:block;color:var(--sub);font-size:10.5px;font-weight:600;margin-top:2px}
.ev h4{margin:6px 0 8px;font-size:15px;line-height:1.45;font-weight:800}
.ev h4 a:hover{color:var(--lime)}
.ev-explain{font-size:12.5px;line-height:1.75;color:#E7E4DC;margin:0 0 8px}
html[data-theme="light"] .ev-explain{color:#2C2A34}
.ev-rel{font-size:12px;line-height:1.65;color:var(--sub);padding:8px 12px;border-left:2px solid var(--violet);background:var(--panel-hi);border-radius:0 7px 7px 0;margin:0 0 8px}
.ev-rel b{color:var(--violet)}
.ev-data{display:flex;gap:7px;flex-wrap:wrap;margin-bottom:8px}
.ev-data span{font-family:ui-monospace,Menlo,monospace;font-size:10.5px;font-weight:700;
 border:1px solid var(--line);border-radius:6px;padding:3px 8px;color:var(--lime)}
.ev-src{font-size:11px;color:var(--sub)}
.ev-src a{color:var(--violet);font-weight:700}
.ev-src a:hover{text-decoration:underline}
.hist-table{width:100%;border-collapse:collapse;font-size:12px}
.hist-table th,.hist-table td{text-align:left;padding:11px 12px;border-bottom:1px solid var(--line)}
.hist-table th{font-size:10.5px;letter-spacing:.08em;color:var(--sub);text-transform:uppercase}
.hist-table td a:hover{color:var(--lime)}
.hist-table .num{font-family:ui-monospace,Menlo,monospace;color:var(--lime);font-weight:700}
.ev-play,.hist-play{background:var(--lime);color:#101208;border:0;border-radius:6px;font-size:10.5px;font-weight:900;
 padding:4px 9px;cursor:pointer;margin-right:8px;vertical-align:middle}
.ev-play:hover,.hist-play:hover{background:var(--coral);color:#fff}
.hist-play{padding:3px 7px;font-size:10px;margin-right:0}
@media(max-width:1000px){.win-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:640px){.win-grid{grid-template-columns:1fr}.ev{grid-template-columns:1fr;gap:4px}
 .month-block summary{padding:14px}.ev-list{padding:0 14px 16px}.tl-hero{padding:42px 0}}
"""


def _monitor_card(w: dict) -> str:
    from . import metrics as mx

    thumb = (
        f'<img src="{e(w["thumbnail"])}" alt="" loading="lazy"'
        + (f' onerror="this.onerror=null;this.src=\'{e(w["thumbnail_fallback"])}\'"' if w["thumbnail_fallback"] else "")
        + ' style="width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:7px;background:#08080A;cursor:pointer"'
        + f' data-play="{e(w.get("embed", ""))}" data-url="{e(w.get("url", ""))}" data-title="{e(w["title"])}">'
    ) if w["thumbnail"] else ""
    return f"""<article class="win-card">
<div class="win-top"><div class="win-count"><b>{w['index']:.1f}</b>指数</div>
<div class="win-title"><a href="{e(w['url'])}" target="_blank" rel="noopener">{e(w['title'][:40])}</a>
<div class="win-num"><span class="sticker {e(w['color'])}">{e(w['status'])}</span>
{e(w['platform'])} · {e(w['age_text'])} · 在榜 {w['appearances']} 期</div></div></div>
{thumb}
<div class="win-num">{e(mx.fmt_num(w['views']))} 播放 · {w['ratio']:.1f}× · {e(mx.fmt_num(w['velocity']))}/h</div>
<p class="win-text">{e(w['reason'])}</p>
<div class="win-basis">{e(w['basis'])}</div>
</article>"""


def _axis(data: dict) -> str:
    import calendar

    months = data["months"]
    cols = []
    today_col = len(months) - 1
    for mo in months:
        evs = [x for x in mo["events"] if x["big"] or x["views"] >= 50_000 or x["lane"] == "meme"][:6]
        if not evs:
            evs = mo["events"][:4]
        chips = "".join(
            f"""<a class="axis-ev{' big' if x['big'] else ''}" href="#{e(x['id'])}"
 data-lane="{e(x['lane'])}">
{(f'<img src="{e(x["thumbnail"])}" alt="" loading="lazy">' if x['thumbnail'] else '')}
<div class="ax-cap"><span class="ax-date">{e(x['date'][5:].replace('-', '.'))}</span>{e(x['title'][:38])}</div>
</a>""" for x in evs
        ) or '<div class="axis-empty">本轮未抓到该月条目</div>'
        cols.append(f'<div class="axis-month"><h4>{e(mo["short"])}</h4>{chips}</div>')
    y, m, d = (int(x) for x in data["today"].split("-"))
    pos = today_col * 196 + int(196 * d / calendar.monthrange(y, m)[1])
    return f"""<div class="axis-wrap"><p class="axis-hint">
<span><span class="axis-today-dot"></span>柠檬绿竖线 = 今天（{e(data['today_cn'])}）· 带珊瑚红边框的是大热点 / 破圈候选 · 左右滑动看前后半年</span>
<span>点任意卡片跳到逐月讲解</span></p>
<div class="axis-scroll"><div class="axis-inner">
<div class="axis-today" style="left:{pos}px"><span>今天</span></div>
{''.join(cols)}</div></div></div>"""


def _ev_article(ev: dict) -> str:
    metrics = []
    if ev["views"]:
        metrics.append(f"{viral.fmt_num(ev['views'])} 播放")
    if ev["followers"]:
        metrics.append(f"{viral.fmt_num(ev['followers'])} 订阅")
    if ev["ratio"] >= 1:
        metrics.append(f"{ev['ratio']:.1f}×")
    if ev["cluster"]:
        metrics.append(ev["cluster"])
    metrics.append(ev["age_text"])
    metrics.append(f"热度 {ev['score']:.0f}")
    metrics.extend(ev.get("extra_metrics", []))
    return f"""<article class="ev" id="{e(ev['id'])}" data-lane="{e(ev['lane'])}">
<div class="ev-date">{e(ev['date_cn'])}<small>{e(ev['weekday'])}</small>
{('<span class="sticker st-coral" style="margin-top:6px">大热点</span>' if ev['big'] else '')}</div>
<div><div class="ev-data">{''.join(f'<span>{e(m)}</span>' for m in metrics)}</div>
<h4>{f'<button class="ev-play" type="button" data-play="{e(ev["embed"])}" data-url="{e(ev["url"])}" data-title="{e(ev["title"])}">▶ 播放</button>' if ev.get('embed') else ''}<a href="{e(ev['url'])}" target="_blank" rel="noopener">{e(ev['title'])}</a></h4>
<p class="ev-explain">{e(ev['explain'])}</p>
<p class="ev-rel"><b>跟做视频的关系</b> {e(ev['relation'])}</p>
<div class="ev-src">{e(ev['source_label'])}{(' · ' + e(ev['channel'])) if ev['channel'] else ''} ·
<a href="{e(ev['url'])}" target="_blank" rel="noopener">打开原条目 ↗</a></div>
</div></article>"""


def render_timeline(data: dict) -> Path:
    st = data["stats"]
    win_html = "".join(_monitor_card(w) for w in data.get("signals_top", []))
    axis_html = _axis(data)
    months_html = []
    for mo in reversed(data["months"]):
        if not mo["events"]:
            continue
        first = " open" if mo["key"] == data["today"][:7] else ""
        months_html.append(
            f'<details class="month-block"{first}><summary>{e(mo["label"])}'
            f'<small>{len(mo["events"])} 条已收录</small></summary>'
            f'<div class="ev-list">{"".join(_ev_article(x) for x in mo["events"])}</div></details>'
        )
    hist_rows = "".join(
        f"""<tr><td>{f'<button class="hist-play" type="button" data-play="{e(x["embed"])}" data-url="{e(x["url"])}" data-title="{e(x["title"])}" title="播放">▶</button> ' if x.get('embed') else ''}<a href="{e(x['url'])}" target="_blank" rel="noopener">{e(x['title'][:64])}</a></td>
<td>{e(x['channel'])}</td><td class="num">{e(x['views_text'])}</td>
<td class="num">{x['ratio']:.1f}×</td><td class="num">{x['appearances']} 期</td>
<td>{e(x['first_seen'])} → {e(x['last_seen'])}</td></tr>"""
        for x in data["history"]
    ) or '<tr><td colspan="6" style="color:var(--sub)">累积多期快照后将显示跨期追踪的热点。</td></tr>'

    page = f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="dark"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="AI 热点创作时间线：按日期追踪海外 AI 创意视频的跨期在榜、播放增量与爆发趋势，数据来自公开抓取快照。">
<link rel="canonical" href="{e(config.SITE_URL)}timeline.html">
<meta property="og:type" content="website">
<meta property="og:title" content="AI 热点创作时间线 · {e(data['site_name'])}">
<meta property="og:url" content="{e(config.SITE_URL)}timeline.html">
<title>AI 热点创作时间线 · {e(data['site_name'])}</title>
{seo.json_ld({'date': str(data.get('generated_at', ''))[:10]}, 'timeline')}
<style>{render.CSS}{TIMELINE_CSS}</style></head><body>

<header class="nav"><div class="wrap nav-in">
<a class="brand" href="index.html"><span class="brand-mark">✳</span>{e(data['site_name'])}<small>TIMELINE</small></a>
<nav class="nav-links"><a href="index.html">最新一期</a><a href="index.html#monitor">数据监测</a>
<a href="timeline.html" style="color:var(--lime)">热点时间线</a><a href="index.html#viral">热点拆解</a><a href="index.html#topics">视频题材</a>
<a href="index.html#index">分类索引</a><a href="index.html#past">往期</a></nav>
<div class="nav-cta"><button class="mini" id="themeBtn" type="button">暗夜 / 日光</button>
<a class="btn btn-lime" style="padding:8px 16px" href="index.html">回到本期</a></div>
</div></header>

<section class="tl-hero"><span class="blob b1"></span><span class="blob b2"></span>
<div class="wrap"><span class="eyebrow">AI CREATIVE TIMELINE · 数据驱动</span>
<h1>AI 热点<em>创作时间线</em></h1>
<p>以今天为中心，把实际抓取到的 AI 二创热梗、低粉破圈视频与模型工具动态按发布日期排成一条线。
往回看一个梗怎么扩散，往今看当期数据监测状态；每条都附播放、订阅与发布时间，视频可直接点播。
所有日期与数字来自公开接口；热点状态由指标阈值判定，不虚构官宣日程或未来发布日。</p>
<div class="tl-meta"><span class="sticker st-lime">{e(data['range_start'])} — {e(data['range_end'])}</span>
<span class="sticker st-coral">一共 {st['events']} 件</span>
<span class="sticker st-violet">{st['sources']} 个公开来源</span>
<span class="sticker st-ghost">每日 07:15 更新 · 本期 {e(data['date_display'])}</span></div>
<div class="tl-jump"><a href="#windows">当期监测状态</a><a href="#axis">横向时间轴</a>
<a href="#months">逐月看 · 文字讲解</a><a href="#history">YouTube 历史热点</a></div>
</div></section>

<section id="windows"><div class="wrap">
<div class="lane-head"><div><span class="eyebrow">Metric-defined status</span>
<h2>当期监测状态</h2>
<p>按首页「热点数据监测」公开的热点指数与阈值筛出的前 4 条；状态（破圈 / 快增 / 跨期跃升）全部由播放、倍数、增速与跨期增量判定，不是日程预测或人工挑选。</p></div>
<a class="btn btn-outline" href="index.html#monitor">查看指标定义与筛选 →</a></div>
<div class="win-grid">{win_html}</div>
</div></section>

<section id="axis"><div class="wrap">
<div class="lane-head"><div><span class="eyebrow">Timeline axis</span>
<h2>时间轴</h2>
<p>过去半年到今天，按「创作热点线」与「模型与工具线」混排；卡片带图为可播放视频或带公开封面的条目。</p></div>
<div class="lane-switch" id="laneSwitch">
<button class="lane-btn on" data-lane="all" type="button">全部 {st['events']}</button>
<button class="lane-btn" data-lane="meme" type="button">创作热点线 {st['meme']}</button>
<button class="lane-btn" data-lane="tool" type="button">模型与工具线 {st['tool']}</button>
</div></div>
{axis_html}
</div></section>

<section id="months"><div class="wrap">
<div class="lane-head"><div><span class="eyebrow">Month by month</span>
<h2>逐月看 · 文字讲解与数据支撑</h2>
<p>按月份展开每条节点的现象说明、播放 / 订阅 / 倍数实数，以及「跟做视频的关系」；同一热点跨月发酵时可以直接对照。</p></div></div>
<div class="month-list" id="monthList">{''.join(months_html)}</div>
</div></section>

<section id="history"><div class="wrap">
<div class="sec-head"><div><span class="eyebrow">Cross-issue tracking</span>
<h2>YouTube / B 站历史热点</h2>
<p>按 URL 跨期追踪最近 14 期快照，保留在榜期数、峰值播放与最高播放/订阅倍数。</p></div></div>
<div class="panel" style="overflow-x:auto"><table class="hist-table">
<thead><tr><th>视频</th><th>频道</th><th>峰值播放</th><th>最高倍数</th><th>在榜</th><th>首见 → 末见</th></tr></thead>
<tbody>{hist_rows}</tbody></table></div>
</div></section>

<footer><div class="wrap foot-bottom">
<span>© {e(data['generated_at'][:4])} {e(data['site_name'])} · {e(data['site_by'])} · 独立项目</span>
<span>所有日期、播放与订阅数均为公开抓取快照；热点状态由指标阈值判定</span>
</div></footer>

<div id="modal"><div style="width:min(1080px,100%);position:relative">
<button id="modalClose" type="button" class="player-close">×</button>
<div id="modalFrame" style="aspect-ratio:16/9;background:#000;border-radius:12px;overflow:hidden;box-shadow:0 30px 90px rgba(0,0,0,.6)"></div>
<div id="modalTitle" style="margin-top:12px;color:#F5F2EB;font-size:13px;font-weight:700;text-align:center"></div>
<div id="modalBar"><a id="modalOut" target="_blank" rel="noopener">↗ 在平台观看原视频</a><span id="modalNote"></span></div>
</div></div>

<script>
var theme=localStorage.getItem('sn-theme')||'dark';
document.documentElement.dataset.theme=theme;
document.getElementById('themeBtn').onclick=function(){{
 theme=theme==='dark'?'light':'dark';document.documentElement.dataset.theme=theme;
 localStorage.setItem('sn-theme',theme);
}};
var laneBtns=document.querySelectorAll('#laneSwitch .lane-btn');
laneBtns.forEach(function(b){{b.onclick=function(){{
 laneBtns.forEach(function(x){{x.classList.remove('on')}});b.classList.add('on');
 var lane=b.dataset.lane;
 document.querySelectorAll('.axis-ev,.ev').forEach(function(el){{
  el.style.display=(lane==='all'||el.dataset.lane===lane)?'':'none';
 }});
 document.querySelectorAll('.axis-month').forEach(function(mo){{
  var vis=mo.querySelectorAll('.axis-ev:not([style*="display: none"])');
  var emp=mo.querySelector('.axis-empty');
  if(emp)emp.style.display=vis.length?'none':'block';
 }});
}};}});
var modal=document.getElementById('modal'),mFrame=document.getElementById('modalFrame'),mTitle=document.getElementById('modalTitle'),
 mOut=document.getElementById('modalOut'),mNote=document.getElementById('modalNote');
function canEmbed(){{
 try{{
  if(location.protocol!=='http:'&&location.protocol!=='https:')return false;
  return window.self===window.top;
 }}catch(err){{return false;}}
}}
function openPlayer(embed,title,url){{
 url=url||embed;if(!url)return;
 if(embed){{
  mFrame.innerHTML='<iframe src="'+embed+'" allow="accelerometer; autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe>';
 }}else{{
  mFrame.innerHTML='<div style="display:flex;align-items:center;justify-content:center;height:100%;color:#F5F2EB;font-size:13px;padding:20px;text-align:center">该条目无可内嵌播放源，请点下方「在平台观看原视频」</div>';
 }}
 mTitle.textContent=title||'';mOut.href=url;
 if(!canEmbed()){{
  mNote.textContent='本地预览不支持内嵌平台播放器 → 已尝试在新窗口打开，或点右侧链接';
  try{{window.open(url,'_blank','noopener');}}catch(err){{}}
 }}else{{mNote.textContent='';}}
 modal.style.display='flex';
}}
function closePlayer(){{mFrame.innerHTML='';modal.style.display='none';}}
document.getElementById('modalClose').onclick=closePlayer;
modal.onclick=function(ev){{if(ev.target===modal)closePlayer();}};
document.addEventListener('keydown',function(ev){{if(ev.key==='Escape')closePlayer();}});
document.addEventListener('click',function(ev){{
 var el=ev.target.closest('[data-play]');
 if(el){{ev.preventDefault();openPlayer(el.dataset.play,el.dataset.title,el.dataset.url);}}
}});
</script></body></html>"""

    SITE.mkdir(parents=True, exist_ok=True)
    DATA.mkdir(parents=True, exist_ok=True)
    (SITE / "timeline.html").write_text(page, encoding="utf-8")
    (DATA / "timeline.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return SITE / "timeline.html"


def build_and_render(issue: dict, past_issues: list[dict] | None = None) -> Path:
    data = build_timeline(issue, past_issues)
    return render_timeline(data)
