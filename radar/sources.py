"""Public, key-free collectors: YouTube RSS, Hacker News API, GitHub Trending."""

from __future__ import annotations

import concurrent.futures
import html
import json
import re
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

from . import config

ATOM_NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}


def _fetch(url: str, timeout: int | None = None) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": config.USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout or config.REQUEST_TIMEOUT) as resp:
        return resp.read().decode("utf-8", "replace")


def _iso(ts: float | str) -> str:
    if isinstance(ts, (int, float)):
        return datetime.fromtimestamp(ts, timezone.utc).isoformat(timespec="seconds")
    try:
        dt = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat(timespec="seconds")
    except ValueError:
        return datetime.now(timezone.utc).isoformat(timespec="seconds")


def collect_youtube() -> list[dict]:
    items: list[dict] = []
    for ch in config.YOUTUBE_CHANNELS:
        url = "https://www.youtube.com/feeds/videos.xml?channel_id=" + ch["id"]
        try:
            root = ET.fromstring(_fetch(url))
        except Exception as exc:
            print(f"  [youtube] skip {ch['name']}: {exc}")
            continue
        for entry in root.findall("a:entry", ATOM_NS):
            vid = entry.findtext("yt:videoId", default="", namespaces=ATOM_NS)
            title = entry.findtext("a:title", default="", namespaces=ATOM_NS).strip()
            if not vid or not title:
                continue
            Published = entry.findtext("a:published", default="", namespaces=ATOM_NS)
            pub_iso = _iso(Published)
            try:
                pub_dt = datetime.fromisoformat(pub_iso.replace("Z", "+00:00"))
                age_days = max(0.0, (datetime.now(timezone.utc) - pub_dt).total_seconds() / 86400)
                freshness = round(max(0.0, 1.0 - age_days / 14.0) * 100.0, 1)
            except ValueError:
                freshness = 50.0
            items.append({
                "source": "youtube",
                "source_label": "YouTube",
                "channel": ch["name"],
                "channel_tag": ch["tag"],
                "title": html.unescape(title),
                "url": f"https://www.youtube.com/watch?v={vid}",
                "author": ch["name"],
                "published": pub_iso,
                "summary": html.unescape(entry.findtext("a:summary", default="", namespaces=ATOM_NS) or "").strip()[:400],
                "thumbnail": f"https://i.ytimg.com/vi/{vid}/maxresdefault.jpg",
                "thumbnail_fallback": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
                "embed": f"https://www.youtube.com/embed/{vid}",
                "metrics": {"channel_tag": ch["tag"], "freshness": freshness},
                "raw_score": freshness,
            })
    return items


def collect_hn() -> list[dict]:
    try:
        ids = json.loads(_fetch(f"{config.HN_API}/topstories.json"))[: config.HN_TOP_N]
    except Exception as exc:
        print(f"  [hn] topstories failed: {exc}")
        return []

    def one(story_id: int) -> dict | None:
        try:
            d = json.loads(_fetch(f"{config.HN_API}/item/{story_id}.json", timeout=10))
        except Exception:
            return None
        if not d or d.get("type") != "story" or not d.get("title"):
            return None
        return {
            "source": "hackernews",
            "source_label": "Hacker News",
            "channel": "HN Top",
            "title": html.unescape(d["title"]),
            "url": d.get("url") or f"https://news.ycombinator.com/item?id={story_id}",
            "discuss_url": f"https://news.ycombinator.com/item?id={story_id}",
            "author": d.get("by", ""),
            "published": _iso(d.get("time", 0)),
            "summary": "",
            "thumbnail": "",
            "metrics": {"score": d.get("score", 0), "comments": d.get("descendants", 0)},
            "raw_score": float(d.get("score", 0)) + 2.0 * float(d.get("descendants", 0)),
        }

    out: list[dict] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=config.HN_WORKERS) as pool:
        for item in pool.map(one, ids):
            if item:
                out.append(item)
    return out


def _text(fragment: str, pattern: str, default: str = "") -> str:
    m = re.search(pattern, fragment, re.S)
    return html.unescape(re.sub(r"<[^>]+>", " ", m.group(1))).strip() if m else default


def collect_github_trending() -> list[dict]:
    try:
        page = _fetch(config.GITHUB_TRENDING_URL)
    except Exception as exc:
        print(f"  [github] trending failed: {exc}")
        return []
    blocks = re.split(r'<article class="Box-row"', page)[1:]
    items: list[dict] = []
    for block in blocks[: config.GITHUB_MAX_ITEMS]:
        repo = _text(block, r'<h2[^>]*>\s*<a[^>]*href="/([^"]+)"')
        if "/" not in repo:
            continue
        desc = _text(block, r'<p class="col-9[^"]*"[^>]*>(.*?)</p>')
        lang = _text(block, r'itemprop="programmingLanguage"[^>]*>([^<]+)')
        stars = _text(block, r'href="/[^"]+/stargazers"[^>]*>.*?</svg>\s*([0-9,]+)', "0")
        forks = _text(block, r'href="/[^"]+/forks"[^>]*>.*?</svg>\s*([0-9,]+)', "0")
        today = re.search(r"([0-9,]+)\s+stars today", block)
        n_stars = int(stars.replace(",", "") or 0)
        n_forks = int(forks.replace(",", "") or 0)
        n_today = int(today.group(1).replace(",", "")) if today else 0
        title = repo
        items.append({
            "source": "github",
            "source_label": "GitHub Trending",
            "channel": lang or "Repo",
            "title": title,
            "url": "https://github.com/" + repo,
            "author": repo.split("/")[0],
            "published": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "summary": desc,
            "thumbnail": "",
            "metrics": {
                "stars": n_stars,
                "forks": n_forks,
                "stars_today": n_today,
                "language": lang,
            },
            "raw_score": float(n_stars) + 5.0 * float(n_today) + 2.0 * float(n_forks),
        })
    return items


def collect_hn_video_search() -> list[dict]:
    """Keyword search on Hacker News Algolia for recent AI video stories."""
    import time
    import urllib.parse

    cutoff = int(time.time()) - config.HN_SEARCH_DAYS * 86400
    words = config.TOPICS[0][2]
    seen: set[str] = set()
    out: list[dict] = []
    for q in config.HN_SEARCH_QUERIES:
        params = urllib.parse.urlencode({
            "query": q,
            "tags": "story",
            "numericFilters": f"created_at_i>{cutoff}",
            "hitsPerPage": config.HN_SEARCH_PER_QUERY,
        })
        try:
            data = json.loads(_fetch(f"https://hn.algolia.com/api/v1/search_by_date?{params}", timeout=12))
        except Exception as exc:
            print(f"  [hn-search] skip {q}: {exc}")
            continue
        for h in data.get("hits", []):
            title = html.unescape(h.get("title") or "")
            low = (title + " " + (h.get("story_text") or "")).lower()
            if not any(w in low for w in words):
                continue
            key = h.get("objectID") or title
            if key in seen:
                continue
            seen.add(key)
            pts = int(h.get("points") or 0)
            comments = int(h.get("num_comments") or 0)
            out.append({
                "source": "hackernews",
                "source_label": "Hacker News",
                "channel": "关键词检索",
                "title": title,
                "url": h.get("url") or f"https://news.ycombinator.com/item?id={h.get('objectID')}",
                "discuss_url": f"https://news.ycombinator.com/item?id={h.get('objectID')}",
                "author": h.get("author") or "",
                "published": _iso(h.get("created_at") or ""),
                "summary": "",
                "thumbnail": "",
                "metrics": {"score": pts, "comments": comments, "query": q},
                "raw_score": float(pts) + 2.0 * float(comments),
            })
    return out


def collect_github_video_search() -> list[dict]:
    """Keyword search on GitHub for newly created AI video repositories."""
    date = (datetime.now(timezone.utc) - timedelta(days=30)).strftime("%Y-%m-%d")
    q = urllib.parse.quote(config.GITHUB_VIDEO_QUERY.format(date=date))
    url = (
        "https://api.github.com/search/repositories?"
        f"q={q}&sort=stars&order=desc&per_page={config.GITHUB_VIDEO_PER_PAGE}"
    )
    try:
        req = urllib.request.Request(url, headers={
            "User-Agent": config.USER_AGENT,
            "Accept": "application/vnd.github+json",
        })
        data = json.loads(urllib.request.urlopen(req, timeout=config.REQUEST_TIMEOUT).read().decode("utf-8"))
    except Exception as exc:
        print(f"  [github-search] failed: {exc}")
        return []
    words = config.TOPICS[0][2]
    out: list[dict] = []
    for r in data.get("items", []):
        text = (r.get("full_name", "") + " " + (r.get("description") or "")).lower()
        if not any(w in text for w in words):
            continue
        stars = int(r.get("stargazers_count") or 0)
        forks = int(r.get("forks_count") or 0)
        out.append({
            "source": "github",
            "source_label": "GitHub",
            "channel": "关键词检索",
            "title": r["full_name"],
            "url": r["html_url"],
            "author": (r.get("owner") or {}).get("login", ""),
            "published": _iso(r.get("created_at") or ""),
            "summary": (r.get("description") or "")[:300],
            "thumbnail": "",
            "metrics": {
                "stars": stars,
                "forks": forks,
                "stars_today": 0,
                "language": r.get("language") or "",
                "query": "ai video generation",
            },
            "raw_score": float(stars) + 2.0 * float(forks),
        })
    return out


def collect_bluesky() -> list[dict]:
    """Official Bluesky account timelines via the public AppView API (no key)."""
    out: list[dict] = []
    for handle in config.BLUESKY_ACCOUNTS:
        url = (
            "https://public.api.bsky.app/xrpc/app.bsky.feed.getAuthorFeed"
            f"?actor={urllib.parse.quote(handle)}&limit={config.BLUESKY_PER_ACCOUNT}&filter=posts_no_replies"
        )
        try:
            data = json.loads(_fetch(url, timeout=12))
        except Exception as exc:
            print(f"  [bluesky] skip {handle}: {exc}")
            continue
        for entry in data.get("feed", []):
            post = entry.get("post") or {}
            rec = post.get("record") or {}
            text = (rec.get("text") or "").strip()
            author = (post.get("author") or {}).get("handle") or handle
            rkey = str(post.get("uri", "")).rsplit("/", 1)[-1]
            if not text or not rkey:
                continue
            emb = post.get("embed") or {}
            imgs = emb.get("images") or (emb.get("media") or {}).get("images") or []
            thumb = imgs[0].get("thumb", "") if imgs else (emb.get("external") or {}).get("thumb", "")
            likes = int(post.get("likeCount") or 0)
            reposts = int(post.get("repostCount") or 0)
            replies = int(post.get("replyCount") or 0)
            out.append({
                "source": "bluesky",
                "source_label": "Bluesky",
                "channel": author,
                "channel_tag": "海外社媒",
                "title": re.sub(r"\s+", " ", text)[:180],
                "url": f"https://bsky.app/profile/{author}/post/{rkey}",
                "author": author,
                "published": _iso(rec.get("createdAt") or ""),
                "summary": "",
                "thumbnail": thumb,
                "thumbnail_fallback": "",
                "metrics": {"likes": likes, "reposts": reposts, "replies": replies},
                "raw_score": float(likes) + 3.0 * float(reposts) + 0.5 * float(replies),
            })
    return out


def collect_mastodon() -> list[dict]:
    """Public hashtag timelines on Mastodon (no key)."""
    out: list[dict] = []
    seen: set[str] = set()
    for tag in config.MASTODON_TAGS:
        url = f"{config.MASTODON_INSTANCE}/api/v1/timelines/tag/{urllib.parse.quote(tag)}?limit={config.MASTODON_PER_TAG}"
        try:
            rows = json.loads(_fetch(url, timeout=12))
        except Exception as exc:
            print(f"  [mastodon] skip #{tag}: {exc}")
            continue
        for d in rows if isinstance(rows, list) else []:
            link = d.get("url") or ""
            if not link or link in seen:
                continue
            seen.add(link)
            body = re.sub(r"<[^>]+>", " ", d.get("content") or "")
            body = html.unescape(re.sub(r"\s+", " ", body)).strip()
            if not body:
                continue
            media = d.get("media_attachments") or []
            thumb = (media[0].get("preview_url") or media[0].get("url") or "") if media else ""
            fav = int(d.get("favourites_count") or 0)
            boost = int(d.get("reblogs_count") or 0)
            replies = int(d.get("replies_count") or 0)
            acct = (d.get("account") or {}).get("acct") or "Mastodon"
            out.append({
                "source": "mastodon",
                "source_label": "Mastodon",
                "channel": f"#{tag}",
                "channel_tag": "海外社媒",
                "title": body[:180],
                "url": link,
                "author": acct,
                "published": _iso(d.get("created_at") or ""),
                "summary": "",
                "thumbnail": thumb,
                "thumbnail_fallback": "",
                "metrics": {"likes": fav, "reposts": boost, "replies": replies},
                "raw_score": float(fav) + 3.0 * float(boost) + 0.5 * float(replies),
            })
    return out


def collect_producthunt() -> list[dict]:
    """Official Product Hunt Atom feed (no key)."""
    try:
        root = ET.fromstring(_fetch(config.PRODUCTHUNT_FEED, timeout=12))
    except Exception as exc:
        print(f"  [producthunt] failed: {exc}")
        return []
    out: list[dict] = []
    for i, entry in enumerate(root.findall("a:entry", ATOM_NS)):
        if i >= config.PRODUCTHUNT_MAX:
            break
        title = (entry.findtext("a:title", default="", namespaces=ATOM_NS) or "").strip()
        link_el = entry.find("a:link", ATOM_NS)
        link = (link_el.get("href") if link_el is not None else "") or ""
        if not title or not link:
            continue
        raw = entry.findtext("a:summary", default="", namespaces=ATOM_NS) or ""
        summary = html.unescape(re.sub(r"<[^>]+>", " ", raw)).strip()[:300]
        out.append({
            "source": "producthunt",
            "source_label": "Product Hunt",
            "channel": "Today's Launch",
            "channel_tag": "海外新品",
            "title": html.unescape(title),
            "url": link,
            "author": "Product Hunt",
            "published": _iso(entry.findtext("a:updated", default="", namespaces=ATOM_NS)),
            "summary": summary,
            "thumbnail": "",
            "metrics": {"rank": i + 1},
            "raw_score": float(max(1, config.PRODUCTHUNT_MAX - i)),
        })
    return out


def collect_huggingface() -> list[dict]:
    """Public Hugging Face model search (no key)."""
    out: list[dict] = []
    seen: set[str] = set()
    for q in config.HUGGINGFACE_QUERIES:
        url = (
            "https://huggingface.co/api/models?"
            f"search={urllib.parse.quote(q)}&sort=likes&direction=-1&limit={config.HUGGINGFACE_PER_QUERY}"
        )
        try:
            rows = json.loads(_fetch(url, timeout=12))
        except Exception as exc:
            print(f"  [huggingface] skip {q}: {exc}")
            continue
        for m in rows if isinstance(rows, list) else []:
            mid = m.get("id") or ""
            if not mid or mid in seen:
                continue
            seen.add(mid)
            likes = int(m.get("likes") or 0)
            downloads = int(m.get("downloads") or 0)
            tags = (m.get("tags") or [])[:5]
            out.append({
                "source": "huggingface",
                "source_label": "Hugging Face",
                "channel": "Models",
                "channel_tag": "开源模型",
                "title": mid,
                "url": f"https://huggingface.co/{mid}",
                "author": mid.split("/")[0],
                "published": _iso(m.get("lastModified") or ""),
                "summary": ", ".join(tags),
                "thumbnail": "",
                "metrics": {"likes": likes, "downloads": downloads},
                "raw_score": float(likes) + downloads / 200.0,
            })
    return out


def collect_social_mentions() -> list[dict]:
    """Google News RSS citations of X / Instagram / TikTok / Facebook posts (转引)."""
    out: list[dict] = []
    for source, label, query in config.SOCIAL_MENTION_QUERIES:
        url = (
            "https://news.google.com/rss/search?"
            f"q={urllib.parse.quote(query)}&hl=en-US&gl=US&ceid=US%3Aen"
        )
        try:
            root = ET.fromstring(_fetch(url, timeout=12))
        except Exception as exc:
            print(f"  [{label}] failed: {exc}")
            continue
        for i, item in enumerate(root.findall(".//item")[: config.SOCIAL_MENTION_MAX]):
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            if not title or not link:
                continue
            pub = item.findtext("pubDate") or ""
            try:
                from email.utils import parsedate_to_datetime
                pub_iso = _iso(parsedate_to_datetime(pub))
            except Exception:
                pub_iso = _iso("")
            # Google News matches loosely on site: queries; keep only AI visual/video items.
            clean_title = re.sub(r"\s+-\s+[^-]{2,60}$", "", title).strip()
            low = clean_title.lower()
            visual_hint = ["video", "animation", "film", "image", "3d", "vfx", "motion",
                           "cinematic", "visual", "render", "sora", "veo", "kling",
                           "reel", "reels", "clip", "filter", "trend", "viral", "short"]
            if not any(w in low for w in config.SOCIAL_STRONG_AI):
                continue
            if not any(w in low for w in visual_hint):
                continue
            if any(w in low for w in config.SOCIAL_NOISE_WORDS):
                continue
            out.append({
                "source": source,
                "source_label": label,
                "channel": "公开报道转引",
                "channel_tag": "平台转引",
                "title": clean_title[:180],
                "url": link,
                "author": "Google News 转引",
                "published": pub_iso,
                "summary": f"公开媒体对 {label.split('（')[0]} 平台内容的报道转引；原平台播放数据需官方凭据，故不参与播放类阈值。",
                "thumbnail": "",
                "metrics": {"origin": source, "rank": i + 1, "platform": label.split("（")[0]},
                "raw_score": float(max(1, config.SOCIAL_MENTION_MAX - i)),
            })
    return out


def collect_all() -> tuple[list[dict], list[str]]:
    from . import hot_sources  # local import avoids circular dependency
    collectors = [
        ("YouTube RSS", collect_youtube),
        ("Hacker News", collect_hn),
        ("Hacker News 视频检索", collect_hn_video_search),
        ("GitHub Trending", collect_github_trending),
        ("GitHub 视频检索", collect_github_video_search),
        ("Bluesky", collect_bluesky),
        ("Mastodon", collect_mastodon),
        ("Product Hunt", collect_producthunt),
        ("Hugging Face", collect_huggingface),
        ("X / Ins / TikTok / FB 转引", collect_social_mentions),
        ("热点视频检索", hot_sources.collect_all_hot),
    ]
    items: list[dict] = []
    errors: list[str] = []
    for label, func in collectors:
        try:
            got = func()
            print(f"  [{label}] {len(got)} items")
            if isinstance(got, tuple):
                items.extend(got[0])
                errors.extend(got[1])
            else:
                items.extend(got)
        except Exception as exc:
            errors.append(f"{label}: {exc}")
            print(f"  [{label}] failed: {exc}")
    return items, errors
