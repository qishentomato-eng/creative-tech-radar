"""Hot meme / viral creative-video collectors (free public endpoints, no API key).

YouTube search results expose real view counts and relative upload age; channel
headers expose subscriber counts. B站 popular feed exposes view / like / author
ids. Together they make "low-follower, fast-breakout" detection verifiable.
"""

from __future__ import annotations

import concurrent.futures
import json
import os
import re
import urllib.parse
from datetime import datetime, timedelta, timezone

from . import config
from .sources import _fetch, _iso

CHANNEL_URL = "https://www.youtube.com/results?search_query={q}&sp={sp}"
CHANNEL_PAGE = "https://www.youtube.com{path}"


def _yt_data(text: str) -> dict:
    m = re.search(r"var ytInitialData = (\{.*?\});</script>", text)
    if not m:
        return {}
    try:
        return json.loads(m.group(1))
    except json.JSONDecodeError:
        return {}


def _walk(obj):
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            yield from _walk(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk(v)


def _views(text: str) -> int:
    s = (text or "").lower().replace("views", "").replace(" ", "").strip()
    if not s:
        return 0
    m = re.search(r"([\d,.]+)\s*([kmb])?", s)
    if not m:
        return 0
    try:
        n = float(m.group(1).replace(",", ""))
    except ValueError:
        return 0
    mult = {"k": 1e3, "m": 1e6, "b": 1e9}.get(m.group(2) or "", 1.0)
    return int(n * mult)


def _age_hours(text: str) -> float | None:
    s = (text or "").lower().strip()
    m = re.search(
        r"(\d+)\s*(seconds?|secs?|minutes?|mins?|hours?|hrs?|days?|d|weeks?|w|months?|mos?|years?|y)\s*ago",
        s,
    )
    if not m:
        return None
    n = float(m.group(1))
    unit = m.group(2).rstrip("s")
    mult = {
        "second": 1 / 3600, "sec": 1 / 3600, "minute": 1 / 60, "min": 1 / 60,
        "hour": 1, "hr": 1, "day": 24, "d": 24,
        "week": 168, "w": 168, "month": 720, "mo": 720, "year": 8760, "y": 8760,
    }.get(unit)
    if mult is None:
        return None
    return round(n * mult, 2)


def _cache_path() -> str:
    return os.path.join("site", "data", config.CHANNEL_CACHE_FILE)


def _load_cache() -> dict:
    try:
        with open(_cache_path(), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}


def _save_cache(cache: dict) -> None:
    try:
        os.makedirs(os.path.dirname(_cache_path()), exist_ok=True)
        with open(_cache_path(), "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False)
    except OSError:
        pass


def _yt_subscribers(path: str) -> int | None:
    """Read subscriber count from a YouTube channel page header."""
    try:
        text = _fetch(CHANNEL_PAGE.format(path=path), timeout=10)
        data = _yt_data(text)
        label = json.dumps(data.get("header", {}), ensure_ascii=False)
        m = re.search(r"([\d.]+)\s*(thousand|million|billion)?\s+subscribers", label, re.I)
        if not m:
            return None
        n = float(m.group(1))
        mult = {"thousand": 1e3, "million": 1e6, "billion": 1e9}.get(
            (m.group(2) or "").lower(), 1.0
        )
        return int(n * mult)
    except Exception:
        return None


def _bili_followers(mid: int) -> int | None:
    try:
        url = config.BILI_FOLLOWER_URL.format(mid=mid)
        req = urllib.request.Request(url, headers={
            "User-Agent": config.USER_AGENT, "Referer": "https://www.bilibili.com/",
        })
        with urllib.request.urlopen(req, timeout=8) as resp:
            d = json.loads(resp.read().decode("utf-8", "replace"))
        return int(d.get("data", {}).get("follower") or 0) or None
    except Exception:
        return None


def _parse_video_renderer(v: dict, cluster: dict) -> dict | None:
    vid = v.get("videoId") or ""
    runs = v.get("title", {}).get("runs", [])
    title = "".join(r.get("text", "") for r in runs).strip()
    if not vid or not title:
        return None
    owner_runs = v.get("ownerText", {}).get("runs", [])
    author = owner_runs[0].get("text", "") if owner_runs else ""
    browse = (
        owner_runs[0].get("navigationEndpoint", {}).get("browseEndpoint", {})
        if owner_runs else {}
    )
    channel_path = browse.get("canonicalBaseUrl") or ""
    if not channel_path and browse.get("browseId"):
        channel_path = "/channel/" + browse["browseId"]

    views = _views(v.get("viewCountText", {}).get("simpleText", ""))
    age_h = _age_hours(v.get("publishedTimeText", {}).get("simpleText", ""))
    pub = _iso(datetime.now(timezone.utc) - timedelta(hours=age_h)) if age_h is not None else ""
    thumb = f"https://i.ytimg.com/vi/{vid}/maxresdefault.jpg"
    return {
        "source": "yt_hot",
        "source_label": "YouTube 热点检索",
        "channel": author,
        "channel_tag": cluster["short"],
        "title": title[:180],
        "url": f"https://www.youtube.com/watch?v={vid}",
        "author": author,
        "published": pub,
        "summary": "",
        "thumbnail": thumb,
        "thumbnail_fallback": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
        "embed": f"https://www.youtube.com/embed/{vid}",
        "metrics": {
            "views": views,
            "age_hours": age_h,
            "meme_cluster": cluster["id"],
            "platform": "YouTube",
            "channel_path": channel_path,
            "duration": (v.get("lengthText") or {}).get("simpleText", ""),
        },
        "raw_score": 0.0,
    }


def _hot_relevant(title: str, cluster: dict) -> bool:
    low = title.lower()
    if any(w.lower() in low for w in config.HOT_NOISE_WORDS):
        return False
    hit_cluster = any(k.lower() in low for k in cluster["keywords"])
    hit_create = any(w.lower() in low for w in config.HOT_CREATE_WORDS)
    return hit_cluster and hit_create


def _search_cluster(cluster: dict, sp: str) -> list[dict]:
    found: dict[str, dict] = {}
    for q in cluster["queries"]:
        url = CHANNEL_URL.format(q=urllib.parse.quote(q), sp=sp)
        try:
            data = _yt_data(_fetch(url, timeout=14))
        except Exception as exc:
            print(f"  [yt_hot] skip {q}: {exc}")
            continue
        for obj in _walk(data):
            v = obj.get("videoRenderer")
            if not v:
                continue
            it = _parse_video_renderer(v, cluster)
            if not it or not _hot_relevant(it["title"], cluster):
                continue
            prev = found.get(it["url"])
            if prev is None or it["metrics"]["views"] > prev["metrics"]["views"]:
                found[it["url"]] = it
    return list(found.values())


def collect_youtube_hot() -> list[dict]:
    """Keyword search across hot meme clusters, restricted to the past week."""
    out: list[dict] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futs = [
            pool.submit(_search_cluster, c, config.YT_SEARCH_SP_WEEK)
            for c in config.HOT_MEME_CLUSTERS
        ]
        for fut in futs:
            try:
                out.extend(fut.result())
            except Exception as exc:
                print(f"  [yt_hot] failed: {exc}")
    # De-duplicate across clusters (same video may match two memes).
    by_url: dict[str, dict] = {}
    for it in out:
        if it["url"] not in by_url or it["metrics"]["views"] > by_url[it["url"]]["metrics"]["views"]:
            by_url[it["url"]] = it
    return list(by_url.values())


def enrich_followers(items: list[dict]) -> None:
    """Attach channel follower/subscriber counts with a persistent local cache."""
    cache = _load_cache()
    jobs: dict[str, str] = {}  # cache key -> channel path / mid
    for it in items:
        m = it.get("metrics", {})
        if it.get("source") == "yt_hot":
            path = m.get("channel_path", "")
            if path:
                jobs["yt:" + path] = path
        elif it.get("source") == "bili_popular":
            mid = m.get("mid")
            if mid:
                jobs["bili:" + str(mid)] = str(mid)
    todo = [k for k in jobs if k not in cache]
    if todo:
        print(f"  [followers] fetching {len(todo)} channels (cache {len(cache)})")

        def _one(key: str):
            if key.startswith("yt:"):
                return key, _yt_subscribers(jobs[key])
            return key, _bili_followers(int(jobs[key]))

        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            for key, val in pool.map(_one, todo[: config.CHANNEL_SUBS_MAX]):
                if val is not None:
                    cache[key] = val
        _save_cache(cache)
    for it in items:
        m = it.setdefault("metrics", {})
        if it.get("source") == "yt_hot" and m.get("channel_path"):
            f = cache.get("yt:" + m["channel_path"])
            if f:
                m["followers"] = f
                m["ratio"] = round(m.get("views", 0) / f, 2) if f else 0
        elif it.get("source") == "bili_popular" and m.get("mid"):
            f = cache.get("bili:" + str(m["mid"]))
            if f:
                m["followers"] = f
                m["ratio"] = round(m.get("views", 0) / f, 2) if f else 0


def collect_bili_popular() -> list[dict]:
    """B站 popular feed as an auxiliary signal for Chinese-origin memes."""
    import urllib.request

    try:
        req = urllib.request.Request(config.BILI_POPULAR_URL, headers={
            "User-Agent": config.USER_AGENT, "Referer": "https://www.bilibili.com/",
        })
        with urllib.request.urlopen(req, timeout=12) as resp:
            data = json.loads(resp.read().decode("utf-8", "replace"))
        rows = data.get("data", {}).get("list", [])
    except Exception as exc:
        print(f"  [bili_popular] failed: {exc}")
        return []

    out: list[dict] = []
    for x in rows:
        title = (x.get("title") or "").strip()
        low = (title + " " + (x.get("desc") or "")[:120] + " " + (x.get("tname") or "")).lower()
        if not any(w.lower() in low for w in config.BILI_RELEVANT_WORDS):
            continue
        stat = x.get("stat") or {}
        views = int(stat.get("view") or 0)
        likes = int(stat.get("like") or 0)
        pub_ts = x.get("pubdate") or 0
        age_h = round((datetime.now(timezone.utc).timestamp() - pub_ts) / 3600, 2) if pub_ts else None
        owner = x.get("owner") or {}
        bvid = x.get("bvid") or ""
        if not bvid:
            continue
        # Identify which hot meme cluster this belongs to, if any.
        cluster = "aimeme"
        for c in config.HOT_MEME_CLUSTERS:
            if any(k.lower() in low for k in c["keywords"]):
                cluster = c["id"]
                break
        out.append({
            "source": "bili_popular",
            "source_label": "B站热门风向",
            "channel": owner.get("name") or "",
            "channel_tag": "中文热梗",
            "title": title[:180],
            "url": f"https://www.bilibili.com/video/{bvid}",
            "author": owner.get("name") or "",
            "published": _iso(pub_ts) if pub_ts else "",
            "summary": (x.get("desc") or "").strip()[:240],
            "thumbnail": x.get("pic") or "",
            "thumbnail_fallback": x.get("first_frame") or "",
            "embed": f"https://player.bilibili.com/player.html?bvid={bvid}&page=1&autoplay=0",
            "metrics": {
                "views": views,
                "likes": likes,
                "age_hours": age_h,
                "meme_cluster": cluster,
                "platform": "B站",
                "mid": owner.get("mid"),
            },
            "raw_score": round(min(100.0, (likes / max(1, views)) * 600), 1),
        })
    return out


def collect_all_hot() -> tuple[list[dict], list[str]]:
    """Collect hot meme items and enrich follower counts in one pass."""
    errors: list[str] = []
    items: list[dict] = []
    for label, fn in [
        ("YouTube 热点检索", collect_youtube_hot),
        ("B站热门风向", collect_bili_popular),
    ]:
        try:
            got = fn()
            print(f"  [{label}] {len(got)} items")
            items.extend(got)
        except Exception as exc:
            errors.append(f"{label}: {exc}")
            print(f"  [{label}] failed: {exc}")
    try:
        enrich_followers(items)
    except Exception as exc:
        errors.append(f"频道订阅数: {exc}")
    return items, errors
