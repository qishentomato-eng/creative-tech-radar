"""Standalone editorial-notes page renderer.

Manually curated subjective observations live in radar/notes.json and are
rendered to site/notes.html, fully separated from the automated data ranking.
"""

from __future__ import annotations

import json
from pathlib import Path

from . import config, render, seo

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
NOTES_FILE = ROOT / "radar" / "notes.json"

EXTRA_CSS = """
/* Standalone notes page */
.np-hero{padding:62px 0 46px;border-bottom:1px solid var(--line);position:relative;overflow:hidden}
.np-hero .blob{position:absolute;border-radius:50%;filter:blur(2px);opacity:.3}
.np-hero .b1{width:240px;height:240px;background:var(--violet);right:-70px;top:-90px}
.np-hero .b2{width:150px;height:150px;background:var(--coral);left:-50px;bottom:-70px}
.np-hero-in{display:grid;grid-template-columns:minmax(0,1.2fr) minmax(280px,.6fr);gap:40px;align-items:end}
.np-hero h1{margin:10px 0 14px;font-size:clamp(32px,4.4vw,52px);font-weight:900;letter-spacing:-.04em;line-height:1.12}
.np-hero h1 em{font-style:normal;color:var(--lime)}
.np-hero p{margin:0;max-width:640px;color:var(--sub);font-size:14px;line-height:1.85}
.np-actions{display:flex;gap:10px;flex-wrap:wrap;margin-top:22px}
.np-counts{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
.np-count{background:var(--panel);border:1px solid var(--line);border-radius:11px;padding:12px 14px}
.np-count b{display:block;font-family:ui-monospace,Menlo,monospace;font-size:24px;font-weight:900;color:var(--lime)}
.np-count span{font-size:11px;color:var(--sub)}
.np-count.yes b{color:var(--lime)}.np-count.wait b{color:var(--yellow)}.np-count.no b{color:var(--sub)}
.np-strip{border-top:1px solid var(--line);background:var(--panel)}
.np-strip-in{display:flex;gap:18px;flex-wrap:wrap;padding:12px 0;font-size:11px;color:var(--sub);
 font-family:ui-monospace,Menlo,monospace}
.nav-links a.cur{color:var(--lime)}
.np-filters{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:20px}
.np-filter{border:1px solid var(--line);background:var(--panel);color:var(--sub);border-radius:8px;
 padding:8px 15px;font-size:12px;font-weight:800;font-family:inherit;cursor:pointer}
.np-filter:hover{color:var(--ink);border-color:var(--lime)}
.np-filter.on{background:var(--lime);color:#101208;border-color:var(--lime);transform:rotate(-1deg)}
.np-filter i{font-style:normal;font-family:ui-monospace,Menlo,monospace;opacity:.7;margin-left:5px}
.np-card{border:1px solid var(--line);border-left:3px solid var(--violet);border-radius:13px;
 padding:22px 24px;background:var(--panel);display:flex;flex-direction:column;gap:14px}
.np-card[data-verdict="已证实"]{border-left-color:var(--lime)}
.np-card[data-verdict="待验证"]{border-left-color:var(--yellow)}
.np-card[data-verdict="未证实"]{border-left-color:var(--sub)}
.np-card-top{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.np-idx{font-family:ui-monospace,Menlo,monospace;font-size:11px;font-weight:900;color:var(--violet)}
.np-card-top .note-verdict{margin-left:auto}
.np-card h3{margin:0;font-size:20px;font-weight:800;letter-spacing:-.02em}
.np-body{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}
.np-field{background:var(--panel-hi);border:1px solid var(--line);border-radius:9px;padding:13px 15px}
.np-field.wide{grid-column:1/-1}
.np-field b{display:block;font-size:10.5px;letter-spacing:.06em;color:var(--lime);margin-bottom:5px}
.np-field p{margin:0;font-size:12.5px;line-height:1.75;color:#E7E4DC}
html[data-theme="light"] .np-field p{color:#2C2A34}
.np-field.falsifier b{color:var(--coral)}
.np-field.src b{color:var(--violet)}
.np-card .note-links{flex-direction:row;flex-wrap:wrap;gap:10px;font-size:11.5px}
.np-rule{margin-top:32px;border:1px dashed var(--line);border-radius:12px;padding:18px 22px;background:var(--panel)}
.np-rule h3{margin:0 0 8px;font-size:14px;font-weight:800}
.np-rule p{margin:0;font-size:12px;line-height:1.8;color:var(--sub)}
@media(max-width:820px){.np-hero-in,.np-body{grid-template-columns:1fr}}
"""


def e(x) -> str:
    return render.e(x)


def render_notes(issue: dict | None = None) -> Path:
    if not NOTES_FILE.exists():
        return SITE / "notes.html"
    data = json.loads(NOTES_FILE.read_text(encoding="utf-8"))
    notes = data.get("notes") or []
    site_name = (issue or {}).get("site_name", "Creative Tech Radar")
    site_name_en = (issue or {}).get("site_name_en", "AI / CREATIVE RADAR")
    site_by = (issue or {}).get("site_by", "沈琪")

    vclass = {"已证实": "nv-yes", "待验证": "nv-wait", "未证实": "nv-no"}
    counts = {k: sum(1 for n in notes if n.get("verdict") == k) for k in vclass}

    cards = []
    for i, n in enumerate(notes, 1):
        verdict = n.get("verdict", "未证实")
        links = "".join(
            f'<a href="{e(l["url"])}" target="_blank" rel="noopener">↗ {e(l["label"])}</a>'
            for l in (n.get("links") or [])
        )
        cards.append(f"""<article class="np-card" id="note-{e(n.get('id', i))}" data-verdict="{e(verdict)}">
<div class="np-card-top"><span class="np-idx">NOTE {i:02d}</span>
<span class="eyebrow">主观观察 · 不进自动榜</span>
<span class="note-verdict {e(vclass.get(verdict, 'nv-no'))}">{e(verdict)}</span></div>
<h3>{e(n['title'])}</h3>
<div class="np-body">
<div class="np-field wide"><b>我的判断</b><p>{e(n['claim'])}</p></div>
<div class="np-field src"><b>来源</b><p>{e(n.get('source', '个人观察'))}</p></div>
<div class="np-field"><b>数据校验</b><p>{e(n['check'])}</p></div>
<div class="np-field falsifier wide"><b>推翻条件</b><p>{e(n['falsifier'])}</p></div>
</div>
{f'<div class="note-links">{links}</div>' if links else ''}
</article>""")

    html_text = f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="dark"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="我的判断：主观观察与信息流校准记录，每条附来源、数据校验与推翻条件，与自动热点榜完全隔离。">
<link rel="canonical" href="{e(config.SITE_URL)}notes.html">
<meta property="og:type" content="website">
<meta property="og:title" content="我的判断 · {e(site_name)}">
<meta property="og:url" content="{e(config.SITE_URL)}notes.html">
<title>我的判断 · {e(site_name)}</title>
{seo.json_ld(issue, 'notes', data.get('updated', ''))}
<style>{render.CSS}{EXTRA_CSS}</style></head><body>

<header class="nav"><div class="wrap nav-in">
<a class="brand" href="index.html"><span class="brand-mark">✳</span>{e(site_name)}<small>{e(site_name_en)}</small></a>
<nav class="nav-links"><a href="index.html#monitor">数据监测</a>
<a href="index.html#headlines">本期头条</a><a href="timeline.html">热点时间线</a><a href="index.html#viral">热点拆解</a>
<a href="index.html#index">视频索引</a><a href="notes.html" class="cur">我的判断</a></nav>
<div class="nav-cta"><button class="mini" id="themeBtn" type="button">暗夜 / 日光</button>
<a class="btn btn-lime" style="padding:8px 16px" href="index.html#monitor">回到监测榜</a></div>
</div></header>

<section class="np-hero"><span class="blob b1"></span><span class="blob b2"></span>
<div class="wrap np-hero-in">
<div><span class="eyebrow">Editorial notes · 独立页</span>
<h1>我的<em>判断</em></h1>
<p>{e(data.get('intro', ''))}</p>
<div class="np-actions"><a class="btn btn-lime" href="index.html#monitor">看客观数据榜 →</a>
<a class="btn btn-outline" href="timeline.html">看热点时间线</a></div></div>
<div class="np-counts">
<div class="np-count"><b>{len(notes)}</b><span>观察条目</span></div>
<div class="np-count yes"><b>{counts['已证实']}</b><span>已证实</span></div>
<div class="np-count wait"><b>{counts['待验证']}</b><span>待验证</span></div>
<div class="np-count no"><b>{counts['未证实']}</b><span>未证实</span></div>
</div></div>
<div class="np-strip"><div class="wrap np-strip-in">
<span>手动维护 · 最近更新 {e(data.get('updated', ''))}</span>
<span>与自动监测榜 / 热点指数 / 自动分类完全隔离</span>
<span>每条附数据校验与推翻条件</span>
</div></div></section>

<section><div class="wrap">
<div class="sec-head"><div><span class="eyebrow">Judgment log</span>
<h2>观察清单</h2><p>按校验状态筛选；「已证实」也只代表站内或站外可核验，不代表自动榜已入榜。</p></div>
<span style="font-size:11.5px;color:var(--sub);text-align:right">来源：radar/notes.json<br>不参与每日自动采集与排序</span></div>
<div class="np-filters" id="npFilters">
<button class="np-filter on" type="button" data-v="all">全部 <i>{len(notes)}</i></button>
<button class="np-filter" type="button" data-v="已证实">已证实 <i>{counts['已证实']}</i></button>
<button class="np-filter" type="button" data-v="待验证">待验证 <i>{counts['待验证']}</i></button>
<button class="np-filter" type="button" data-v="未证实">未证实 <i>{counts['未证实']}</i></button>
</div>
<div class="note-grid" style="grid-template-columns:1fr" id="npList">{''.join(cards) or '<div class="empty">暂无观察条目。</div>'}</div>
<div class="np-rule"><h3>这一页的规则</h3>
<p>每条判断都写清「我的判断 / 来源 / 数据校验 / 推翻条件 / 证据链接」，和首页由公开抓取数据自动计算的榜单严格分开；
数据变化时按推翻条件手动修订，绝不把个人刷屏印象塞进热点榜或自动分类。想核对数据口径，见
<a href="index.html#method" style="color:var(--lime);text-decoration:underline">首页文末「口径依据」</a>。</p></div>
</div></section>

<footer><div class="wrap foot-bottom">
<span>© {e((issue or {}).get('date', '2027')[:4])} {e(site_name)} · {e(site_by)} · 独立项目</span>
<span>Subjective notes · manually maintained · not part of the metric ranking</span>
</div><div class="wrap foot-links"><a href="index.html#monitor">数据监测</a><a href="index.html#headlines">本期头条</a>
<a href="timeline.html">热点时间线</a><a href="index.html#method">口径依据</a><a href="index.html">返回首页</a></div></footer>

<script>
var theme=localStorage.getItem('sn-theme')||'dark';
document.documentElement.dataset.theme=theme;
document.getElementById('themeBtn').onclick=function(){{
 theme=theme==='dark'?'light':'dark';document.documentElement.dataset.theme=theme;
 localStorage.setItem('sn-theme',theme);
}};
var btns=document.querySelectorAll('#npFilters .np-filter'),
 cards=Array.prototype.slice.call(document.querySelectorAll('#npList .np-card'));
btns.forEach(function(b){{b.onclick=function(){{
 btns.forEach(function(x){{x.classList.remove('on')}});b.classList.add('on');
 var v=b.dataset.v;
 cards.forEach(function(c){{c.style.display=(v==='all'||c.dataset.verdict===v)?'':'none';}});
}};}});
</script></body></html>"""

    SITE.mkdir(parents=True, exist_ok=True)
    out = SITE / "notes.html"
    out.write_text(html_text, encoding="utf-8")
    return out
