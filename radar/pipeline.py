"""Pipeline: collect -> score -> cross-issue tracking -> snapshot -> render."""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import config, metrics, notes_page, render, score, seo, sources, timeline, viral

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
DATA = SITE / "data"

SOCIAL_SOURCES = {"bluesky", "mastodon", "producthunt", "huggingface", "x_mention", "instagram_mention"}


def _beijing_now() -> datetime:
    return datetime.now(timezone(timedelta(hours=8)))


def _norm_url(u: str) -> str:
    u = (u or "").strip()
    u = re.sub(r"([?&])(utm_[^=&]+|ref=[^=&]+)", "", u)
    return u.rstrip("/")


def _history() -> tuple[list[dict], list[dict]]:
    """Return (past issue summaries, raw past issues) sorted chronologically."""
    if not DATA.exists():
        return [], []
    files = sorted(
        (p for p in DATA.glob("*.json")
         if p.name not in ("latest.json", config.CHANNEL_CACHE_FILE, "timeline.json")),
        key=lambda p: p.stem.replace("_", ""),
    )
    issues = []
    for p in files:
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "items" in data and "date" in data:
                issues.append(data)
        except Exception:
            continue
    summaries = [
        {
            "date": x.get("date"),
            "topics": [
                {"topic": t["topic"], "count": t.get("count", 0)}
                for t in x.get("topics", [])
            ],
        }
        for x in issues
    ]
    return summaries, issues


def _tracking(past_issues: list[dict]) -> dict[str, dict]:
    """Compute cross-issue appearance history for every URL in recent snapshots."""
    state: dict[str, dict] = {}
    for idx, issue in enumerate(past_issues[-config.HISTORY_LOOKBACK:]):
        date_str = issue.get("date", "")
        for it in issue.get("items", []):
            key = _norm_url(it.get("url", ""))
            if not key:
                continue
            prev = state.get(key)
            if prev and prev["last_idx"] == idx - 1:
                streak = prev["streak"] + 1
            else:
                streak = 1
            state[key] = {
                "first_date": prev["first_date"] if prev else date_str,
                "last_idx": idx,
                "streak": streak,
                "count": (prev["count"] if prev else 0) + 1,
                "last_score": float(it.get("score", 0.0)),
            }
    return state


def _attach_monitoring(issue: dict, past_issues: list[dict]) -> None:
    """Attach cross-issue deltas and the metric-ranked signal pool to an issue."""
    prev = next((p for p in reversed(past_issues)
                 if p.get("generated_at") != issue.get("generated_at")), None)
    prev_views: dict[str, int] = {}
    if prev:
        for p in prev.get("items", []):
            u = _norm_url(p.get("url", ""))
            if u:
                prev_views[u] = int((p.get("metrics") or {}).get("views", 0) or 0)
    for it in issue["items"]:
        m = it.setdefault("metrics", {})
        views = int(m.get("views", 0) or 0)
        p_views = prev_views.get(_norm_url(it.get("url", "")), 0)
        delta = views - p_views if p_views else 0
        growth = delta / p_views if p_views else 0.0
        m["delta_views"] = delta
        m["growth"] = round(growth, 4)
        age = m.get("age_hours")
        m["velocity"] = round(views / max(1.0, float(age)), 1) if age else 0.0
    issue["signals"] = metrics.build_signals(issue, past_issues)
    issue["related_signals"] = metrics.build_related(issue, past_issues)
    issue["data_clusters"] = metrics.build_data_clusters(issue["signals"])
    issue["monitor"] = metrics.monitor_stats(issue["signals"], issue["related_signals"])
    issue["metric_defs"] = metrics.METRIC_DEFS
    issue["data_availability"] = metrics.DATA_AVAILABILITY
    issue["thresholds"] = {
        "breakout": metrics.BREAKOUT, "signal_min_views": metrics.SIGNAL_MIN_VIEWS,
        "hot_window_days": metrics.HOT_WINDOW_DAYS,
        "hot_min_velocity": metrics.HOT_MIN_VELOCITY, "hot_min_ratio": metrics.HOT_MIN_RATIO,
        "hot_min_growth": metrics.HOT_MIN_GROWTH, "hot_min_delta": metrics.HOT_MIN_DELTA,
        "fast_velocity": metrics.FAST_VELOCITY, "surge_growth": metrics.SURGE_GROWTH,
        "surge_delta": metrics.SURGE_DELTA, "weights": metrics.HOT_INDEX_WEIGHTS,
    }


def run() -> dict:
    print("[1/4] Collecting public sources...")
    items, errors = sources.collect_all()
    history, past_issues = _history()

    print("[2/4] Scoring and grouping...")
    scored = score.score_items(items)
    track = _tracking(past_issues)
    now = _beijing_now()
    date_str = now.strftime("%Y-%m-%d")
    slot = now.strftime("%H%M")
    snapshot_name = f"{now.strftime('%Y-%m-%d_%H%M')}.json"

    for it in scored:
        t = track.get(_norm_url(it.get("url", "")))
        base_score = float(it["score"])
        it["is_new"] = t is None
        it["streak"] = t["streak"] if t else 0
        it["appearances"] = t["count"] if t else 0
        it["first_seen"] = t["first_date"] if t else date_str
        it["score_delta"] = round(base_score - t["last_score"], 1) if t else None
        # Repeated items get a mild decay so genuinely new content surfaces each 6h issue.
        it["score"] = round(base_score - min(6.0, it["appearances"] * 1.5), 1)
        it["continuous"] = (t["streak"] + 1) >= 2 if t else False
        it["heat_up"] = it["score_delta"] is not None and it["score_delta"] > 2.0

    scored.sort(key=lambda x: x["score"], reverse=True)
    tracking_stats = {
        "new": sum(1 for x in scored if x["is_new"]),
        "continuous": sum(1 for x in scored if x["continuous"]),
        "rising": sum(1 for x in scored if x["heat_up"]),
    }
    topics = score.build_topics(scored, history)
    brief = score.make_brief(scored, topics, tracking_stats)
    issue_no = len(past_issues) + 1
    sources_ok = sorted({x["source_label"] for x in scored})
    video_count = sum(1 for x in scored if x.get("topic") == "AI 创意视频")
    social_count = sum(1 for x in scored if x["source"] in SOCIAL_SOURCES)
    issue = {
        "date": date_str,
        "slot": slot,
        "date_display": now.strftime("%Y.%m.%d %H:%M"),
        "issue_no": issue_no,
        "generated_at": now.isoformat(timespec="seconds"),
        "site_name": config.SITE_NAME,
        "site_name_en": config.SITE_NAME_EN,
        "site_by": config.SITE_BY,
        "site_url": config.SITE_URL,
        "time_label": config.TIME_LABEL,
        "brief": brief,
        "stats": {
            "total": len(scored),
            "topics": len(topics),
            "sources": len(sources_ok),
            "channels": len(config.YOUTUBE_CHANNELS),
            "video": video_count,
            "social": social_count,
            "hot": sum(1 for x in scored if x.get("source") in ("yt_hot", "bili_popular")),
            **viral.viral_stats({"items": scored}),
            **tracking_stats,
        },
        "topics": topics,
        "items": scored,
        "source_status": {"ok": sources_ok, "errors": errors},
        "past_issues": [
            {
                "date": x.get("date"),
                "date_display": x.get("date_display", x.get("date", "")),
                "issue_no": x.get("issue_no"),
                "brief": x.get("brief", ""),
            }
            for x in past_issues
        ][-config.HISTORY_LOOKBACK:],
        "archive_count": len(past_issues),
    }
    _attach_monitoring(issue, past_issues)

    print("[3/4] Saving snapshot...")
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / snapshot_name).write_text(
        json.dumps(issue, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (DATA / "latest.json").write_text(
        json.dumps(issue, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    snapshots = sorted(
        (p for p in DATA.glob("*.json")
         if p.name not in ("latest.json", config.CHANNEL_CACHE_FILE)),
        key=lambda p: p.stem.replace("_", ""),
    )
    for old in snapshots[:-config.MAX_SNAPSHOTS]:
        old.unlink()

    print("[4/4] Rendering static pages...")
    tl_data = timeline.build_timeline(issue, past_issues)
    out = render.render(issue, tl_data)
    tl_out = timeline.render_timeline(tl_data)
    notes_out = notes_page.render_notes(issue)
    seo.render_seo(issue)
    print(f"Done. Issue #{issue_no} ({date_str} {slot}) -> {out}, {tl_out}, {notes_out}")
    return issue


def render_only() -> Path | None:
    latest = DATA / "latest.json"
    if not latest.exists():
        print("No snapshot yet. Run `python -m radar run` first.")
        return None
    issue = json.loads(latest.read_text(encoding="utf-8"))
    issue["time_label"] = config.TIME_LABEL  # display copy follows current config
    _, past_issues = _history()
    if not issue.get("signals") or "related_signals" not in issue:
        _attach_monitoring(issue, past_issues)
    tl_data = timeline.build_timeline(issue, past_issues)
    render.render(issue, tl_data)
    out = timeline.render_timeline(tl_data)
    notes_page.render_notes(issue)
    seo.render_seo(issue)
    print(f"Rendered -> {out}")
    return out


def serve(port: int = 8792) -> None:
    import functools

    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(SITE))
    print(f"Serving {SITE} at http://127.0.0.1:{port}")
    with ThreadingHTTPServer(("127.0.0.1", port), handler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
