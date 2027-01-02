"""Generate robots.txt and sitemap.xml so the static site can be indexed."""

from __future__ import annotations

from datetime import date
from pathlib import Path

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
