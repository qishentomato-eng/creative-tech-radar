"""Generate robots.txt and sitemap.xml so the static site can be indexed."""

from __future__ import annotations

from datetime import date
from pathlib import Path
import json

from . import config

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"

PAGES = [
    ("", "daily", "1.0"),
    ("timeline.html", "daily", "0.8"),
    ("notes.html", "weekly", "0.7"),
]


def render_seo(issue: dict | None = None) -> Path:
    base = config.SITE_URL.rstrip("/")
    lastmod = (issue or {}).get("date") or date.today().isoformat()
    urls = "\n".join(
        f"  <url>\n    <loc>{base}/{path}</loc>\n"
        f"    <lastmod>{lastmod}</lastmod>\n"
        f"    <changefreq>{freq}</changefreq>\n"
        f"    <priority>{prio}</priority>\n  </url>"
        for path, freq, prio in PAGES
    )
    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{urls}\n</urlset>\n"
    )
    robots = f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n"
    SITE.mkdir(parents=True, exist_ok=True)
    (SITE / "robots.txt").write_text(robots, encoding="utf-8")
    out = SITE / "sitemap.xml"
    out.write_text(sitemap, encoding="utf-8")
    return out


def json_ld(issue: dict | None = None, page: str = "index", notes_updated: str = "") -> str:
    """Return a JSON-LD script tag with only verifiable, captured facts."""
    base = config.SITE_URL.rstrip("/")
    issue = issue or {}
    lastmod = issue.get("date") or date.today().isoformat()
    author = {"@type": "Person", "name": config.SITE_BY}
    website = {
        "@type": "WebSite",
        "@id": base + "/#website",
        "url": base + "/",
        "name": "信号笔记 · 海外 AI 创意视频每日雷达",
        "description": "每日公开检索 YouTube、B站、TikTok、Instagram、Facebook、X 等平台的 AI 创意视频，按播放、增速、倍数与跨期增长计算热点指数。",
        "inLanguage": "zh-CN",
        "publisher": author,
    }
    graph = [website]
    if page == "index":
        stats = issue.get("stats") or {}
        graph.append({
            "@type": "CollectionPage",
            "@id": base + "/#page",
            "url": base + "/",
            "name": f"信号笔记 · 海外 AI 创意视频每日雷达 Vol. {issue.get('issue_no', '')}",
            "dateModified": lastmod,
            "inLanguage": "zh-CN",
            "isPartOf": {"@id": base + "/#website"},
            "about": "AI 创意视频与海外社媒热点数据监测",
        })
        graph.append({
            "@type": "Dataset",
            "@id": base + "/#dataset",
            "name": f"信号笔记第 {issue.get('issue_no', '')} 期公开视频监测数据",
            "description": (
                f"每日聚合 {stats.get('total', len(issue.get('items', [])))} 条公开条目，"
                f"其中 {stats.get('video', 0)} 条为可播放 AI 视频；"
                "含播放量、增速、倍数、跨期增量与热点指数，来源为公开接口与公开转引。"
            ),
            "url": base + "/data/latest.json",
            "dateModified": lastmod,
            "creator": author,
            "inLanguage": "zh-CN",
            "distribution": {
                "@type": "DataDownload",
                "contentUrl": base + "/data/latest.json",
                "encodingFormat": "application/json",
            },
        })
    elif page == "timeline":
        graph.append({
            "@type": "CollectionPage",
            "@id": base + "/timeline.html#page",
            "url": base + "/timeline.html",
            "name": "AI 热点创作时间线 · 信号笔记",
            "description": "按日期追踪海外 AI 创意视频的跨期在榜、播放增量与爆发趋势。",
            "dateModified": lastmod,
            "inLanguage": "zh-CN",
            "isPartOf": {"@id": base + "/#website"},
        })
    elif page == "notes":
        graph.append({
            "@type": "WebPage",
            "@id": base + "/notes.html#page",
            "url": base + "/notes.html",
            "name": "我的判断 · 信号笔记",
            "description": "主观观察与信息流校准记录，每条附来源、数据校验与推翻条件，与自动热点榜完全隔离。",
            "dateModified": notes_updated or lastmod,
            "inLanguage": "zh-CN",
            "author": author,
            "isPartOf": {"@id": base + "/#website"},
        })
    payload = json.dumps({"@context": "https://schema.org", "@graph": graph},
                         ensure_ascii=False, indent=2).replace("</", "<\\/")
    return f'<script type="application/ld+json">\n{payload}\n</script>'
