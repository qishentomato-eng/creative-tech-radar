"""Static single-page renderer - creator-collage palette with structured analysis.

Distinct from the earlier blue/teal night look: warm charcoal + lime / coral /
violet sticker accents, bold type, slight rotation and hand-drawn doodles.
Sections: Hero -> Headline S/A analysis -> Video topics -> Category index ->
Past issues -> Sources & footer. Zero third-party dependencies.
"""

from __future__ import annotations

import html
import json
from pathlib import Path

from . import analysis, config, metrics, viral

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"

CSS = """
:root{
 --bg:#0D0D10; --panel:#17171C; --panel-hi:#1E1E25; --ink:#F5F2EB; --sub:#9C99A8;
 --line:rgba(255,255,255,.12); --lime:#C9FF3E; --coral:#FF4E62; --violet:#9B6BFF;
 --sky:#43C6FF; --yellow:#FFD166; --r:14px;
}
html[data-theme="light"]{
 --bg:#FAF8F2; --panel:#FFFFFF; --panel-hi:#F1EFE8; --ink:#15141A; --sub:#666270;
 --line:rgba(21,20,26,.12); --lime:#88C400; --coral:#E8354C; --violet:#7340E0;
 --sky:#0B8EC9; --yellow:#B87900;
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;color:var(--ink);font-size:14px;line-height:1.65;
 font-family:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;
 background:var(--bg);-webkit-font-smoothing:antialiased;overflow-x:hidden}
a{color:inherit;text-decoration:none}
img{display:block;max-width:100%}
.wrap{max-width:1220px;margin:0 auto;padding:0 28px;position:relative}
section{padding:66px 0;position:relative}
.eyebrow{font-size:11px;font-weight:800;letter-spacing:.18em;text-transform:uppercase;color:var(--lime)}
.sec-head{display:flex;justify-content:space-between;align-items:flex-end;gap:20px;flex-wrap:wrap;margin-bottom:26px}
.sec-head h2{margin:6px 0 4px;font-size:clamp(25px,3.2vw,36px);font-weight:800;letter-spacing:-.03em;line-height:1.2}
.sec-head p{margin:0;color:var(--sub);font-size:13px}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:var(--r)}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:8px;padding:11px 22px;
 border-radius:9px;font-size:13px;font-weight:700;border:1px solid transparent;cursor:pointer;font-family:inherit;
 transition:transform .18s,background .18s,border-color .18s}
.btn:hover{transform:translateY(-2px)}
.btn-lime{background:var(--lime);color:#101208;box-shadow:4px 4px 0 var(--violet)}
.btn-coral{background:var(--coral);color:#fff;box-shadow:4px 4px 0 var(--lime)}
.btn-outline{border-color:var(--line);color:var(--ink);background:transparent}
.btn-outline:hover{border-color:var(--lime);color:var(--lime)}

/* Stickers & doodles */
.sticker{display:inline-block;padding:3px 10px;border-radius:6px;font-size:11px;font-weight:800;
 letter-spacing:.04em;transform:rotate(-2deg);white-space:nowrap}
.st-lime{background:var(--lime);color:#101208}
.st-coral{background:var(--coral);color:#fff;transform:rotate(2deg)}
.st-violet{background:var(--violet);color:#fff}
.st-ghost{border:1px solid var(--line);color:var(--sub);transform:none}
.doodle{position:absolute;pointer-events:none;z-index:0}

/* Nav */
header.nav{position:sticky;top:0;z-index:60;background:rgba(13,13,16,.94);
 border-bottom:1px solid var(--line);backdrop-filter:blur(14px)}
html[data-theme="light"] header.nav{background:rgba(250,248,242,.94)}
.nav-in{display:flex;align-items:center;justify-content:space-between;gap:20px;height:66px}
.brand{display:flex;align-items:center;gap:10px;font-weight:800;font-size:18px;letter-spacing:-.02em}
.brand-mark{width:30px;height:30px;border-radius:8px;background:var(--lime);color:#101208;
 display:grid;place-items:center;font-size:17px;font-weight:900;transform:rotate(-8deg);flex:none}
.brand small{font-size:10px;font-weight:700;letter-spacing:.14em;color:var(--sub);margin-left:4px}
.nav-links{display:flex;gap:18px;font-size:13px;font-weight:600;color:var(--sub);flex:none}
.nav-links a{white-space:nowrap}
.nav-links a:hover{color:var(--lime)}
button.mini{background:transparent;border:1px solid var(--line);color:var(--sub);border-radius:7px;
 padding:7px 11px;font-size:11px;font-weight:700;cursor:pointer;font-family:inherit}
button.mini:hover{color:var(--ink);border-color:var(--lime)}

/* Hero: collage, not blue tech gradient */
.hero{overflow:hidden;border-bottom:1px solid var(--line)}
.hero .blob{position:absolute;border-radius:50%;filter:blur(2px);opacity:.85}
.hero .b1{width:260px;height:260px;background:var(--violet);right:-70px;top:-80px;opacity:.32}
.hero .b2{width:160px;height:160px;background:var(--coral);left:-60px;bottom:-70px;opacity:.26}
.hero-in{padding:74px 0 80px;display:grid;grid-template-columns:minmax(0,1.05fr) minmax(320px,.75fr);gap:46px;align-items:center}
.hero h1{margin:14px 0 18px;font-size:clamp(36px,5vw,60px);font-weight:900;line-height:1.1;letter-spacing:-.04em}
.hero h1 em{font-style:normal;position:relative;display:inline-block;color:var(--lime)}
.hero h1 em:after{content:"";position:absolute;left:-2%;right:-2%;bottom:-6px;height:9px;
 background:var(--coral);border-radius:8px;transform:rotate(-1.2deg);opacity:.85;z-index:-1}
.hero p{margin:0 0 26px;max-width:520px;color:var(--sub);font-size:14.5px}
.hero-actions{display:flex;gap:12px;flex-wrap:wrap}
.hero-feature{background:var(--panel);border:2px solid var(--lime);border-radius:16px;padding:12px;
 box-shadow:10px 10px 0 var(--coral);transform:rotate(1.2deg)}
.hf-visual{position:relative;aspect-ratio:16/9;border-radius:9px;overflow:hidden;background:#08080A;cursor:pointer}
.hf-visual img{width:100%;height:100%;object-fit:cover;transition:transform .4s}
.hf-visual:hover img{transform:scale(1.04)}
.hf-play{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);z-index:2;
 width:56px;height:56px;border-radius:50%;display:grid;place-items:center;
 background:var(--lime);color:#101208;box-shadow:0 0 0 8px rgba(201,255,62,.22);transition:transform .2s}
.hf-visual:hover .hf-play{transform:translate(-50%,-50%) scale(1.08)}
.hf-play svg{width:20px;height:20px;margin-left:3px;fill:currentColor}
.hf-k{position:absolute;left:12px;top:10px;z-index:2;background:var(--coral);color:#fff;
 padding:4px 9px;border-radius:5px;font-size:10px;font-weight:800;letter-spacing:.08em}
.hf-cap{padding:12px 6px 4px}
.hf-cap a{font-size:14px;font-weight:700;line-height:1.45;display:block}
.hf-cap a:hover{color:var(--lime)}
.hf-m{font-size:11px;color:var(--sub);margin-top:6px;display:flex;justify-content:space-between;gap:10px}
.hero-strip{border-top:1px solid var(--line);background:var(--panel)}
.hero-strip-in{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;padding:12px 0;
 font-size:11px;color:var(--sub);font-family:ui-monospace,Menlo,monospace}

/* Status row */
.status-in{display:flex;gap:22px;flex-wrap:wrap;align-items:center;padding:16px 22px;font-size:12px;color:var(--sub)}
.status-in b{color:var(--lime);font-family:ui-monospace,Menlo,monospace;font-size:16px;margin-right:4px}
.status-k{font-weight:800;color:var(--ink);letter-spacing:.04em}
.status-n{margin-left:auto;font-size:11px;opacity:.85}

/* Headlines: S/A analysis cards */
.headlines{display:flex;flex-direction:column;gap:22px}
.hl{display:grid;grid-template-columns:minmax(0,.94fr) minmax(0,1.06fr);overflow:hidden}
.hl-media{padding:18px;display:flex;flex-direction:column;gap:10px;border-right:1px solid var(--line)}
.hl-main{position:relative;aspect-ratio:16/9;border-radius:9px;overflow:hidden;background:#08080A;cursor:pointer}
.hl-main img,.hl-main svg{width:100%;height:100%}
.hl-main img{object-fit:cover;transition:transform .4s}
.hl-main:hover img{transform:scale(1.03)}
.hl-main .hf-play{width:52px;height:52px}
.hl-main .hf-play svg{width:18px;height:18px}
.hl-cap{font-size:12px;font-weight:600;line-height:1.45}
.hl-cap a:hover{color:var(--lime)}
.hl-cap small{display:block;margin-top:3px;font-size:10.5px;font-weight:500;color:var(--sub);
 font-family:ui-monospace,Menlo,monospace}
.hl-thumbs{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
.hl-thumb{position:relative;aspect-ratio:16/9;border-radius:6px;overflow:hidden;background:#08080A;cursor:pointer}
.hl-thumb img{width:100%;height:100%;object-fit:cover}
.hl-thumb:after{content:"▶";position:absolute;inset:0;display:grid;place-items:center;font-size:11px;
 color:#fff;background:rgba(5,5,8,.36);text-shadow:0 1px 6px #000}
.hl-body{padding:24px 28px;display:flex;flex-direction:column}
.hl-top{display:flex;align-items:flex-start;gap:13px}
.grade{width:36px;height:36px;border-radius:9px;flex:none;display:grid;place-items:center;
 font-size:19px;font-weight:900;font-family:ui-monospace,Menlo,monospace;transform:rotate(-6deg)}
.grade.S{background:var(--coral);color:#fff;box-shadow:3px 3px 0 var(--lime)}
.grade.A{background:var(--lime);color:#101208;box-shadow:3px 3px 0 var(--violet)}
.hl-title{flex:1;min-width:0}
.hl-title h3{margin:0;font-size:18px;font-weight:800;line-height:1.4}
.news-kicker{margin-bottom:5px;font-size:10.5px;font-weight:800;letter-spacing:.06em;
 color:var(--violet);font-family:ui-monospace,Menlo,monospace}
.news-lead{margin:16px 0 0;font-size:13px;line-height:1.85;color:#E7E4DC}
html[data-theme="light"] .news-lead{color:#2C2A34}
.news-facts{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin-top:14px}
.news-fact{border:1px solid var(--line);border-radius:8px;padding:9px 8px;background:rgba(255,255,255,.025)}
.news-fact b{display:block;font-size:15px;font-weight:900;font-family:ui-monospace,Menlo,monospace;color:var(--lime)}
.news-fact span{display:block;margin-top:3px;font-size:10px;color:var(--sub)}
.hl-sub{margin-top:5px;font-size:12px;color:var(--lime);font-weight:700;line-height:1.5}
.share{border:1px solid var(--line);background:transparent;color:var(--sub);border-radius:6px;
 padding:5px 10px;font-size:11px;font-weight:700;cursor:pointer;font-family:inherit;white-space:nowrap}
.share:hover{color:var(--ink);border-color:var(--lime)}
.hl-rows{margin-top:16px;display:flex;flex-direction:column;gap:9px}
.hl-row{display:grid;grid-template-columns:52px minmax(0,1fr);gap:10px;align-items:baseline;font-size:12.5px;line-height:1.7}
.hl-row b{font-size:11.5px;font-weight:800;letter-spacing:.04em;color:var(--sub)}
.hl-row.why b,.hl-row.how b,.hl-row.next b{color:var(--lime)}
.hl-row span{color:#E7E4DC}
html[data-theme="light"] .hl-row span{color:#2C2A34}
.hl-chip{align-self:flex-start;margin-top:auto;padding-top:14px}
.chip{border:1px solid var(--violet);background:transparent;color:var(--ink);
 border-radius:7px;padding:5px 11px;font-size:11px;font-weight:800;cursor:pointer;font-family:inherit}
.chip:hover{background:var(--violet);color:#fff}

/* Video topics: two-column collage cards */
.topic-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:22px}
.tcard{padding:22px;display:flex;flex-direction:column;position:relative;overflow:hidden}
.tcard:nth-child(even){border-top:3px solid var(--violet)}
.tcard:nth-child(odd){border-top:3px solid var(--lime)}
.tcard-head{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.tcard-head h3{margin:0;font-size:19px;font-weight:800;letter-spacing:-.02em;flex:1}
.tcard-head .share{margin-left:auto}
.tcard-desc{margin:12px 0 10px;color:#E7E4DC;font-size:13px;line-height:1.75}
html[data-theme="light"] .tcard-desc{color:#2C2A34}
.tcard-stats{font-size:11.5px;color:var(--yellow);font-family:ui-monospace,Menlo,monospace;font-weight:600}
.tcard-lead{font-size:11.5px;color:var(--sub);margin:8px 0 14px}
.tcard-lead b{color:var(--ink)}
.tshot-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
.tshot{background:var(--panel-hi);border:1px solid var(--line);border-radius:9px;overflow:hidden;cursor:pointer}
.tshot-media{position:relative;aspect-ratio:16/9;background:#08080A}
.tshot-media img{width:100%;height:100%;object-fit:cover}
.tshot-media:after{content:"▶";position:absolute;inset:0;display:grid;place-items:center;font-size:12px;
 color:#fff;background:rgba(5,5,8,.32);text-shadow:0 1px 6px #000}
.tshot p{margin:0;padding:8px 10px 9px;font-size:11px;font-weight:700;line-height:1.4;
 display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.tshot small{display:block;margin-top:3px;font-size:10px;color:var(--sub);font-weight:500}

/* Category index */
.controls{display:flex;justify-content:space-between;align-items:center;gap:14px;flex-wrap:wrap;margin-bottom:14px}
.tabs{display:flex;gap:7px;flex-wrap:wrap}
.tab{border:1px solid var(--line);background:transparent;color:var(--sub);border-radius:8px;
 padding:8px 15px;font-size:12px;font-weight:700;cursor:pointer;font-family:inherit}
.tab:hover{color:var(--ink);border-color:var(--lime)}
.tab.on{background:var(--lime);color:#101208;border-color:var(--lime);transform:rotate(-1deg)}
.tab i{font-style:normal;opacity:.7;margin-left:5px;font-family:ui-monospace,Menlo,monospace;font-size:10.5px}
.signals-fold{margin-top:28px;border:1px solid var(--line);border-radius:10px;background:var(--panel);padding:12px 16px}
.signals-fold summary{cursor:pointer;font-size:12px;font-weight:700;color:var(--sub)}
.signals-fold summary:hover{color:var(--ink)}
.signals-list{margin-top:12px;max-height:340px;overflow:auto;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px 18px}
.sig-line{font-size:11.5px;line-height:1.45;border-bottom:1px solid var(--line);padding-bottom:6px}
.sig-line a{color:var(--ink);text-decoration:none}
.sig-line a:hover{color:var(--lime)}
.sig-line small{display:block;color:var(--sub);font-size:10.5px;margin-top:2px}
input.search{border:1px solid var(--line);background:var(--panel);color:var(--ink);border-radius:8px;
 padding:8px 14px;font-size:12px;min-width:230px;font-family:inherit;outline:none}
input.search::placeholder{color:var(--sub)}
input.search:focus{border-color:var(--lime)}
.qchips{display:flex;align-items:center;flex-wrap:wrap;gap:7px;margin-bottom:20px}
.q-label{font-size:11.5px;color:var(--sub);font-weight:700;margin-right:4px}
.qchip{border:1px solid var(--line);background:transparent;color:var(--sub);border-radius:999px;
 padding:4px 11px;font-size:11px;cursor:pointer;font-family:inherit}
.qchip:hover{color:var(--ink)}
.qchip.on{background:var(--coral);border-color:var(--coral);color:#fff;font-weight:700}
.card-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:18px}
.gcard{overflow:hidden;display:flex;flex-direction:column;transition:transform .2s,border-color .2s}
.gcard:hover{transform:translateY(-3px);border-color:var(--lime)}
.gcard-media{position:relative;cursor:pointer}
.gcard-img{width:100%;aspect-ratio:16/9;object-fit:cover;background:#08080A}
.gcard svg.gcard-img{display:block}
.gcard-play{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);z-index:2;
 width:42px;height:42px;border-radius:50%;display:grid;place-items:center;
 background:var(--lime);color:#101208;opacity:0;transition:opacity .2s,transform .2s}
.gcard-media:hover .gcard-play{opacity:1;transform:translate(-50%,-50%) scale(1.08)}
.gcard-play svg{width:16px;height:16px;margin-left:2px;fill:currentColor}
.gcard-tag{position:absolute;left:10px;top:10px;z-index:2;font-size:9.5px;font-weight:800;letter-spacing:.08em;
 background:var(--coral);color:#fff;padding:3px 8px;border-radius:4px}
.gcard-body{padding:14px 16px 16px;flex:1;display:flex;flex-direction:column}
.gcard-src{font-size:10.5px;font-weight:800;color:var(--lime);margin-bottom:6px}
.gcard h3{margin:0 0 8px;font-size:13.5px;font-weight:700;line-height:1.5}
.gcard h3 a:hover{color:var(--lime)}
.gcard p{margin:0 0 10px;color:var(--sub);font-size:11.5px;
 display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.gcard-foot{margin-top:auto;padding-top:9px;border-top:1px solid var(--line);
 display:flex;justify-content:space-between;gap:8px;font-size:10.5px;color:var(--sub)}
.tflag{font-size:9.5px;font-weight:800;padding:2px 6px;border-radius:4px;margin-right:4px}
.tflag.new{background:var(--lime);color:#101208}
.tflag.keep{background:var(--violet);color:#fff}
.tflag.cite{background:var(--panel-hi);color:var(--sub)}
.more-row{text-align:center;margin-top:24px}
.empty{padding:36px;text-align:center;color:var(--sub);border:1px dashed var(--line);grid-column:1/-1}

/* Past issues */
.past-list{display:flex;flex-direction:column;gap:10px}
.past-row{display:grid;grid-template-columns:138px minmax(0,1fr);gap:18px;align-items:baseline;
 padding:15px 20px;border:1px solid var(--line);border-radius:11px;background:var(--panel)}
.past-row:hover{border-color:var(--lime)}
.past-date{color:var(--lime);font-weight:800;font-size:13px;font-family:ui-monospace,Menlo,monospace}
.past-row small{display:block;font-size:10px;color:var(--sub);font-weight:600}
.past-line{font-size:12.5px;color:#E7E4DC}
html[data-theme="light"] .past-line{color:#2C2A34}
.past-more{text-align:center;margin-top:18px}
.past-extra{display:none;margin-top:10px}
.past-extra.open{display:flex}

/* About + Footer */
.about-in{display:flex;justify-content:space-between;gap:28px;flex-wrap:wrap;align-items:center;padding:26px 30px}
.about-in p{margin:8px 0 0;color:var(--sub);font-size:12.5px;max-width:740px}
.about-stats{display:flex;gap:24px;flex-wrap:wrap}
.about-stats b{display:block;font-family:ui-monospace,Menlo,monospace;font-size:22px;color:var(--lime)}
.about-stats span{font-size:11px;color:var(--sub)}
footer{color:var(--sub);padding:30px 0 34px;font-size:11.5px;border-top:1px solid var(--line)}
.foot-bottom{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}
.foot-links{display:flex;gap:14px;flex-wrap:wrap;padding-bottom:24px;font-size:11.5px;color:var(--sub)}
.foot-links a:hover{color:var(--lime)}

#modal{display:none;position:fixed;inset:0;z-index:100;background:rgba(8,8,11,.86);
 backdrop-filter:blur(10px);align-items:center;justify-content:center;padding:24px}
#modalFrame iframe{width:100%;height:100%;border:0;display:block;background:#000}
#modalBar{display:flex;gap:12px;align-items:center;justify-content:center;flex-wrap:wrap;margin-top:10px;font-size:12px}
#modalOut{color:#C9FF3E;font-weight:800;text-decoration:none;border:1px solid rgba(201,255,62,.45);padding:5px 13px;border-radius:999px}
#modalOut:hover{background:#C9FF3E;color:#101208}
#modalNote{color:#FF8A96;font-size:11.5px}
.player-close{position:absolute;right:-12px;top:-14px;z-index:3;width:36px;height:36px;border-radius:50%;
 border:1px solid rgba(255,255,255,.3);background:var(--coral);color:#fff;cursor:pointer;font-size:20px;line-height:1}
/* Hot meme & breakout analysis */
.viral-sub{margin:28px 0 14px;display:flex;align-items:baseline;gap:12px;flex-wrap:wrap}
.viral-sub h3{font-size:16px;margin:0;letter-spacing:.01em}
.viral-sub span{font-size:11.5px;color:var(--sub)}
.meme-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}
.meme-card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:12px;
 display:flex;flex-direction:column;gap:8px;position:relative}
.meme-card:nth-child(1){border-top:3px solid var(--lime)}
.meme-card:nth-child(2){border-top:3px solid var(--coral)}
.meme-card:nth-child(3){border-top:3px solid var(--violet)}
.meme-card:nth-child(4){border-top:3px solid var(--lime)}
.meme-visual{aspect-ratio:16/9;border-radius:8px;overflow:hidden;position:relative;background:#191820;cursor:pointer}
.meme-visual img{width:100%;height:100%;object-fit:cover;display:block;transition:transform .3s}
.meme-visual:hover img{transform:scale(1.04)}
.meme-play{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:38px;height:38px;
 border-radius:50%;background:var(--lime);color:#101208;display:grid;place-items:center;box-shadow:0 0 0 6px rgba(201,255,62,.22)}
.meme-nums{display:flex;gap:10px;flex-wrap:wrap;font-size:11px;font-family:ui-monospace,Menlo,monospace;color:var(--lime)}
.meme-angle{font-size:11.5px;color:var(--sub);line-height:1.55}
.meme-top{margin-top:auto;padding-top:8px;border-top:1px dashed var(--line);display:flex;flex-direction:column;gap:5px}
.meme-top a{font-size:11px;color:var(--ink);text-decoration:none;line-height:1.4;display:block}
.meme-top a:hover{color:var(--lime)}
.bo-list{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}
.bo-card{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:14px;
 display:grid;grid-template-columns:43% minmax(0,1fr);gap:14px;position:relative}
.bo-card:first-child{border:2px solid var(--lime);box-shadow:6px 6px 0 var(--violet)}
.bo-media{aspect-ratio:16/9;border-radius:8px;overflow:hidden;position:relative;background:#191820;cursor:pointer}
.bo-media img{width:100%;height:100%;object-fit:cover;display:block}
.bo-ratio{position:absolute;left:8px;top:8px;background:var(--coral);color:#fff;font-weight:900;
 font-size:13px;padding:4px 8px;border-radius:6px;transform:rotate(-2deg);font-family:ui-monospace,Menlo,monospace}
.bo-body h4{font-size:13px;line-height:1.4;margin:6px 0 8px}
.bo-body h4 a{color:var(--ink);text-decoration:none}
.bo-body h4 a:hover{color:var(--lime)}
.bo-metrics{display:flex;gap:10px;flex-wrap:wrap;font-size:10.5px;color:var(--lime);font-family:ui-monospace,Menlo,monospace}
.bo-row{margin-top:8px;font-size:11.5px;line-height:1.55;color:var(--sub)}
.bo-row b{color:var(--lime);margin-right:6px;font-weight:800}
.bo-row.care b{color:var(--coral)}
html[data-theme="light"] .bo-row{color:#3B3844}

/* Reading guide & category roadmap */
.guide-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}
.guide-card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px;
 display:flex;flex-direction:column;gap:7px;transition:transform .18s,border-color .18s}
.guide-card:hover{transform:translateY(-3px);border-color:var(--lime)}
.guide-card:nth-child(2n){border-top:3px solid var(--coral)}
.guide-card:nth-child(odd){border-top:3px solid var(--lime)}
.guide-num{font-family:ui-monospace,Menlo,monospace;font-size:11px;font-weight:900;color:var(--lime)}
.guide-card h3{margin:0;font-size:14px;font-weight:800}
.guide-card p{margin:0;font-size:11px;color:var(--sub);line-height:1.55}
.guide-card .guide-foot{margin-top:auto;font-size:10.5px;font-weight:800;color:var(--violet)}
.catmap-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin-top:18px}
.catmap{background:var(--panel);border:1px solid var(--line);border-radius:11px;padding:14px 16px;
 display:flex;flex-direction:column;gap:6px;cursor:pointer;text-align:left;font-family:inherit;color:var(--ink)}
.catmap:hover{border-color:var(--lime);transform:translateY(-2px)}
.catmap-top{display:flex;justify-content:space-between;align-items:baseline;gap:10px}
.catmap-top b{font-size:14px;font-weight:800}
.catmap-top span{font-family:ui-monospace,Menlo,monospace;font-size:12px;font-weight:900;color:var(--lime)}
.catmap small{font-size:11px;color:var(--sub);line-height:1.55}
.catmap-go{font-size:10.5px;font-weight:800;color:var(--coral);margin-top:2px}

/* Timeline preview on index */
.tlprev-head{display:flex;justify-content:space-between;align-items:center;gap:14px;flex-wrap:wrap;margin-bottom:18px}
.tlprev-track{display:flex;gap:12px;overflow-x:auto;padding:4px 2px 14px;scrollbar-color:var(--violet) transparent}
.tlprev-step{flex:none;width:212px;background:var(--panel);border:1px solid var(--line);border-radius:12px;
 padding:13px;position:relative;display:flex;flex-direction:column;gap:7px}
.tlprev-step.big{border-color:var(--coral)}
.tlprev-step:before{content:"";position:absolute;left:0;right:0;top:-4px;height:3px;border-radius:3px;background:var(--lime)}
.tlprev-step.big:before{background:var(--coral)}
.tlprev-date{font-family:ui-monospace,Menlo,monospace;font-size:11px;font-weight:800;color:var(--lime)}
.tlprev-step.big .tlprev-date{color:var(--coral)}
.tlprev-step h4{margin:0;font-size:12.5px;line-height:1.45;font-weight:800}
.tlprev-step h4 a:hover{color:var(--lime)}
.tlprev-step p{margin:0;font-size:11px;color:var(--sub);line-height:1.55}
.tlprev-meta{font-family:ui-monospace,Menlo,monospace;font-size:10.5px;color:var(--lime);margin-top:auto}

/* Hotspot narrative + evidence table */
.viral-lead{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--lime);
 border-radius:11px;padding:16px 20px;margin-bottom:20px;font-size:13px;line-height:1.8}
.viral-lead b{color:var(--lime)}
.evidence-wrap{overflow-x:auto;margin-bottom:22px;border:1px solid var(--line);border-radius:11px;background:var(--panel)}
.evidence{width:100%;border-collapse:collapse;font-size:12px;min-width:760px}
.evidence th,.evidence td{text-align:left;padding:11px 13px;border-bottom:1px solid var(--line)}
.evidence th{font-size:10.5px;letter-spacing:.06em;color:var(--sub);font-weight:800;white-space:nowrap}
.evidence tr:last-child td{border-bottom:0}
.evidence .num{font-family:ui-monospace,Menlo,monospace;font-weight:800;color:var(--lime)}
.evidence .coral{color:var(--coral)}
.meme-narr{font-size:11.5px;line-height:1.65;color:#E7E4DC;margin:0}
html[data-theme="light"] .meme-narr{color:#2C2A34}
.meme-narr b{color:var(--lime)}
.meme-why{font-size:10.5px;color:var(--sub);line-height:1.55;border-top:1px dashed var(--line);padding-top:7px;margin:0}
.meme-how{font-size:11px;line-height:1.55;color:var(--sub);margin:0}
.meme-how b{color:var(--violet)}
/* Metric-driven monitoring: definitions, thresholds, filter, ranking */
.def-table{width:100%;border-collapse:collapse;font-size:12px;min-width:800px}
.def-table th,.def-table td{text-align:left;padding:10px 13px;border-bottom:1px solid var(--line);vertical-align:top}
.def-table th{font-size:10.5px;letter-spacing:.06em;color:var(--sub);font-weight:800}
.def-table td:first-child{color:var(--lime);font-family:ui-monospace,Menlo,monospace;font-weight:800;white-space:nowrap}
.def-table td:nth-child(3){font-family:ui-monospace,Menlo,monospace;font-size:11px;color:var(--sky)}
.def-table tr:last-child td{border-bottom:0}
.def-wrap{overflow-x:auto;border:1px solid var(--line);border-radius:11px;background:var(--panel)}
.thresh-row{display:flex;gap:9px;flex-wrap:wrap;margin:16px 0 20px}
.thresh{border:1px solid var(--line);background:var(--panel);border-radius:9px;padding:9px 13px;font-size:11.5px}
.thresh b{color:var(--lime);font-family:ui-monospace,Menlo,monospace}
/* Appendix: collapsed data basis at the end */
#method{padding-top:26px;border-top:1px solid var(--line)}
.appendix-head h2{font-size:17px;font-weight:800;margin:4px 0 0;color:var(--sub)}
.appendix-head p{font-size:12px;color:var(--sub);margin:5px 0 0}
.appendix-grid{display:grid;grid-template-columns:1fr;gap:10px}
.appendix-box{border:1px solid var(--line);border-radius:10px;background:rgba(255,255,255,.015)}
.appendix-box summary{cursor:pointer;padding:12px 15px;font-size:12.5px;font-weight:700;
 color:var(--sub);list-style:none;display:flex;align-items:center;gap:10px}
.appendix-box summary::-webkit-details-marker{display:none}
.appendix-box summary:before{content:"▸";color:var(--lime);font-size:12px;transition:transform .2s}
.appendix-box[open] summary:before{transform:rotate(90deg)}
.appendix-box summary:hover{color:var(--ink)}
.appendix-box summary small{font-weight:500;font-size:10.5px;opacity:.7}
.appendix-box .def-wrap{margin:0 14px 14px;border-radius:8px}
.appendix-box .def-table{min-width:640px;font-size:11.5px}
.appendix-box .def-table td:first-child{white-space:normal;color:var(--ink);font-family:inherit}
.appendix-box .def-table td:nth-child(3){font-family:inherit;font-size:11.5px;color:var(--sub)}
.appendix-rules{margin:0 14px 14px;padding-left:18px;font-size:11.5px;line-height:1.8;color:var(--sub)}
.appendix-rules b{color:var(--lime)}
@media(max-width:640px){.appendix-grid{gap:8px}}
.time-views{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:8px}
.tv{border:1px solid var(--line);background:var(--panel);color:var(--sub);border-radius:9px;
 padding:8px 14px;font-size:12px;font-weight:800;font-family:inherit;cursor:pointer;transition:border-color .18s,color .18s}
.tv i{font-style:normal;font-family:ui-monospace,Menlo,monospace;opacity:.75;margin-left:5px}
.tv.on{border-color:var(--lime);color:var(--lime);background:var(--panel-hi)}
.view-note{font-size:11.5px;color:var(--sub);margin:0 0 12px;line-height:1.55}
.note-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px}
.note-card{border:1px dashed var(--line);border-radius:12px;padding:18px;background:var(--panel);
 display:flex;flex-direction:column;gap:10px}
.note-top{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap}
.note-title{margin:0;font-size:16px;font-weight:800;letter-spacing:-.01em}
.note-verdict{font-size:10.5px;font-weight:800;padding:3px 9px;border-radius:6px;white-space:nowrap}
.nv-yes{background:var(--lime);color:#101208}
.nv-wait{background:var(--yellow);color:#1A1400}
.nv-no{border:1px solid var(--line);color:var(--sub)}
.note-row{font-size:12px;line-height:1.65;color:var(--sub)}
.note-row b{display:block;font-size:10.5px;letter-spacing:.06em;color:var(--lime);margin-bottom:2px}
.note-src{font-size:11px;color:var(--sub);opacity:.8}
.note-links{display:flex;flex-direction:column;gap:4px;margin-top:auto;padding-top:6px}
.note-links a{font-size:11px;color:var(--sky);text-decoration:underline;text-underline-offset:2px}
@media(max-width:900px){.note-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:640px){.note-grid{grid-template-columns:1fr}}
.filter-bar{display:flex;gap:10px;flex-wrap:wrap;align-items:center;padding:14px 16px;
 border:1px solid var(--line);border-radius:11px;background:var(--panel);margin-bottom:14px}
.filter-bar label{font-size:11.5px;color:var(--sub);font-weight:700;display:flex;align-items:center;gap:6px}
.filter-bar select,.filter-bar button{border:1px solid var(--line);background:var(--panel-hi);color:var(--ink);
 border-radius:7px;padding:6px 10px;font-size:11.5px;font-family:inherit;cursor:pointer}
.filter-bar select:focus{border-color:var(--lime);outline:none}
.filter-hit{margin-left:auto;font-size:12px;font-weight:800;color:var(--lime);font-family:ui-monospace,Menlo,monospace}
.sig-wrap{overflow-x:auto;border:1px solid var(--line);border-radius:11px;background:var(--panel)}
.sig-table{width:100%;border-collapse:collapse;font-size:11.5px;min-width:1150px}
.sig-table th,.sig-table td{padding:10px 11px;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap}
.sig-table th{font-size:10px;letter-spacing:.04em;color:var(--sub);font-weight:800;cursor:default}
.sig-table tr:last-child td{border-bottom:0}
.sig-table td.num{font-family:ui-monospace,Menlo,monospace;color:var(--lime);font-weight:700}
.sig-table td.delta{font-family:ui-monospace,Menlo,monospace;color:var(--sky);font-weight:700}
.sig-table td.idx{font-family:ui-monospace,Menlo,monospace;font-weight:900;color:var(--coral)}
.sig-table a{color:var(--ink);font-weight:700}
.sig-table a:hover{color:var(--lime)}
.sig-grade{display:inline-grid;place-items:center;width:22px;height:22px;border-radius:6px;
 font-size:11px;font-weight:900;font-family:ui-monospace,Menlo,monospace}
.sig-grade.S{background:var(--coral);color:#fff}.sig-grade.A{background:var(--lime);color:#101208}
.sig-grade.B{background:var(--panel-hi);color:var(--sub)}
.sig-flag{font-size:9.5px;font-weight:800;padding:2px 6px;border-radius:4px;margin-right:3px}
.sig-flag.bo{background:var(--coral);color:#fff}.sig-flag.fast{background:var(--violet);color:#fff}
.sig-flag.surge{background:var(--sky);color:#101208}
.sig-play{background:var(--lime);color:#101208;border:0;border-radius:5px;width:20px;height:20px;
 font-size:9px;cursor:pointer;margin-right:7px;vertical-align:middle;padding:0}
.sig-play:hover{background:var(--coral);color:#fff}
.cluster-strip{display:flex;gap:10px;flex-wrap:wrap;margin-top:16px}
.cluster-pill{border:1px solid var(--violet);border-radius:9px;padding:9px 13px;background:var(--panel);font-size:11.5px}
.cluster-pill b{color:var(--violet);font-family:ui-monospace,Menlo,monospace}
.cluster-pill span{color:var(--sub);margin-left:8px}
.sig-title{background:none;border:0;padding:0;margin:0;color:var(--ink);font:inherit;font-weight:700;
 text-align:left;cursor:pointer}
.sig-title:hover{color:var(--lime);text-decoration:underline}
.sig-src{margin-left:7px;font-size:11px;color:var(--sub);text-decoration:none}
.sig-src:hover{color:var(--coral)}
.rel-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin-top:14px}
.rel-card{border:1px solid var(--line);border-radius:10px;background:var(--panel);padding:11px 12px;font-size:11.5px;line-height:1.5}
.rel-card a{color:var(--ink);font-weight:700;display:block;margin:6px 0 5px}
.rel-card a:hover{color:var(--lime)}
.rel-top{display:flex;gap:6px;align-items:center}
.rel-plat{font-size:10px;font-weight:800;color:var(--violet)}
.rel-kind{font-size:10px;color:var(--sub)}
.rel-meta{color:var(--sub);font-family:ui-monospace,Menlo,monospace;font-size:10.5px}
@media(max-width:960px){
 .meme-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
 .rel-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
 .bo-list{grid-template-columns:1fr}
 .hero-in,.hl,.topic-grid{grid-template-columns:1fr}
 .hl-media{border-right:0;border-bottom:1px solid var(--line)}
 .card-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
 .nav-links{display:none}.status-n{margin-left:0}
 .guide-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
 .catmap-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
}
@media(max-width:620px){
 .meme-grid,.bo-card{grid-template-columns:1fr}
}
@media(max-width:640px){
 .guide-grid,.catmap-grid{grid-template-columns:1fr}
 .card-grid{grid-template-columns:1fr}
 .hl-thumbs,.tshot-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
 .news-facts{grid-template-columns:repeat(2,minmax(0,1fr))}
 .signals-list{grid-template-columns:1fr}
 input.search{width:100%}.wrap{padding:0 18px}section{padding:46px 0}
 .hero-in{padding:54px 0}.hl-body{padding:20px}.hl-media{padding:14px}
 .past-row{grid-template-columns:1fr;gap:4px}.tcard{padding:16px}
}
"""


def e(x) -> str:
    return html.escape(str(x or ""), quote=True)


PLAY_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 4.5l13 7.5-13 7.5z"/></svg>'


def _img(url: str, fallback: str, alt: str, cls: str = "") -> str:
    err = f' onerror="this.onerror=null;this.src=\'{e(fallback)}\'"' if fallback else ""
    return f'<img class="{cls}" src="{e(url)}" alt="{e(alt)}" loading="lazy"{err}>'


def _svg(source: str, label: str) -> str:
    tag = {
        "github": "GH", "hackernews": "HN", "bluesky": "BS", "mastodon": "MS",
        "producthunt": "PH", "huggingface": "HF",
        "x_mention": "X", "instagram_mention": "IG",
    }.get(source, "SN")
    return f"""<svg class="gcard-img" viewBox="0 0 400 200" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{e(label)}">
<rect width="400" height="200" fill="rgba(255,255,255,.04)"/>
<path d="M20 140L120 60L210 105L300 35L380 85" stroke="var(--lime)" stroke-width="2" fill="none" opacity=".75"/>
<path d="M20 175L130 120L230 155L330 95L380 130" stroke="var(--violet)" stroke-width="2" fill="none" opacity=".65"/>
<circle cx="120" cy="60" r="5" fill="var(--coral)"/><circle cx="300" cy="35" r="5" fill="var(--lime)"/>
<text x="18" y="30" font-family="ui-monospace,Menlo,monospace" font-size="14" font-weight="700" fill="var(--sub)">{tag}</text></svg>"""


def _metric_line(it: dict) -> str:
    m = it.get("metrics", {})
    s = it["source"]
    if s == "youtube":
        return f"{it['channel']} · {it.get('published','')[:10]}"
    if s == "hackernews":
        return f"{m.get('score',0)} pts · {m.get('comments',0)} comments"
    if s == "github":
        bits = [f"★ {m.get('stars',0):,}"]
        if m.get("stars_today"):
            bits.append(f"+{m['stars_today']:,} today")
        return " · ".join(bits)
    if s in ("bluesky", "mastodon", "huggingface"):
        bits = []
        if m.get("likes"):
            bits.append(f"♥ {m['likes']:,}")
        if m.get("reposts"):
            bits.append(f"↻ {m['reposts']:,}")
        if m.get("downloads"):
            bits.append(f"↓ {m['downloads']:,}")
        return (" · ".join(bits) or it.get("channel", "")) + f" · {it.get('published','')[:10]}"
    if s in ("x_mention", "instagram_mention"):
        return "公开报道转引 · 非原帖直连"
    if s == "producthunt":
        return f"Rank #{m.get('rank',0)} · {it.get('published','')[:10]}"
    return it.get("channel", "")


def _card(x: dict, cat_id: str) -> str:
    embed = x.get("embed", "")
    if x.get("thumbnail"):
        media = f"""<div class="gcard-media" data-play="{e(embed)}" data-url="{e(x['url'])}" data-title="{e(x['title'])}">
{_img(x['thumbnail'], x.get('thumbnail_fallback', ''), x['title'], 'gcard-img')}
{f'<span class="gcard-tag">▶ VIDEO</span><span class="gcard-play">{PLAY_SVG}</span>' if embed else ''}
</div>"""
    else:
        media = _svg(x["source"], x["topic"])
    flags = []
    if x.get("is_new"):
        flags.append('<span class="tflag new">NEW</span>')
    elif x.get("continuous"):
        flags.append(f'<span class="tflag keep">连续 {x.get("streak",0)+1} 期</span>')
    if x["source"].endswith("mention"):
        flags.append('<span class="tflag cite">转引</span>')
    return f"""<article class="panel gcard" data-cat="{e(cat_id)}"
 data-search="{e((x['title']+' '+x.get('summary','')+' '+x['topic']+' '+x['source_label']+' '+x.get('channel','')).lower())}">
{media}<div class="gcard-body">
<div class="gcard-src">{e(x['source_label'])} · {e(x['topic'])}</div>
{('<div>' + ''.join(flags) + '</div>') if flags else ''}
<h3><a href="{e(x['url'])}" target="_blank" rel="noopener">{e(x['title'])}</a></h3>
{f'<p>{e(x["summary"][:130])}</p>' if x.get('summary') else ''}
<div class="gcard-foot"><span>{e(_metric_line(x))}</span><span>{x['score']:.0f} 分</span></div>
</div></article>"""


def _media_metric_line(it: dict) -> str:
    """Metric line for a monitored signal (used in headline media captions)."""
    if "hot_index" in it:
        bits = [it.get("author", "")]
        if it.get("views"):
            bits.append(f"{metrics.fmt_num(it['views'])}播放")
        if it.get("ratio"):
            bits.append(f"{it['ratio']:.1f}×")
        if it.get("age_text"):
            bits.append(it["age_text"])
        return " · ".join(b for b in bits if b)
    return _metric_line(it)


def _cat_for(item: dict):
    if not item.get("embed"):
        return "signals", "其他来源线索"
    for k in analysis.VIDEO_KINDS:
        if analysis._cat_hit(item, k["words"]):
            return k["id"], k["label"]
    return "ai-video", "其他 AI 视频"


def _headline(h: dict, idx: int) -> str:
    lead = h["lead"]
    cat_id, cat_label = _cat_for(lead)
    thumbs = [t for t in h["thumbs"] if t["url"] != lead["url"]][:3]
    main = f"""<div class="hl-main" data-play="{e(lead.get('embed',''))}" data-url="{e(lead['url'])}" data-title="{e(lead['title'])}">
{_img(lead['thumbnail'], lead.get('thumbnail_fallback',''), lead['title'])}
{f'<span class="hf-play">{PLAY_SVG}</span>' if lead.get('embed') else ''}
</div>""" if lead.get("thumbnail") else _svg(lead["source"], lead["topic"])
    score_label = f"热点指数 {lead['hot_index']:.0f}" if "hot_index" in lead else f"{lead.get('score', 0):.0f} 分"
    caption = f"""<div class="hl-cap"><a href="{e(lead['url'])}" target="_blank" rel="noopener">{e(lead['title'][:90])}</a>
<small>{e(lead['source_label'])} · {e(_media_metric_line(lead))} · {e(score_label)}</small></div>"""
    thumb_html = "".join(
        f"""<div class="hl-thumb" data-play="{e(t.get('embed',''))}" data-url="{e(t['url'])}" data-title="{e(t['title'])}">
{_img(t['thumbnail'], t.get('thumbnail_fallback',''), t['title'])}</div>"""
        for t in thumbs
    )
    facts_html = "".join(
        f"""<div class="news-fact"><b>{e(f['value'])}</b><span>{e(f['label'])}</span></div>"""
        for f in h.get("facts", [])
    )
    return f"""<article class="panel hl news" id="hl-{idx}">
<div class="hl-media">{main}{caption}{f'<div class="hl-thumbs">{thumb_html}</div>' if thumb_html else ''}</div>
<div class="hl-body"><div class="hl-top">
<div class="grade {e(h['grade'])}">{e(h['grade'])}</div>
<div class="hl-title"><div class="news-kicker">{e(h.get('kicker',''))}</div>
<h3>{e(h['title'])}</h3><div class="hl-sub">{e(h['sub'])}</div></div>
<button class="share" type="button" data-share="hl-{idx}">分享</button>
</div><p class="news-lead">{e(h['lead_text'])}</p>
<div class="news-facts">{facts_html}</div>
<div class="hl-rows">
<div class="hl-row why"><b>数据判读</b><span>{e(h['judge'])}</span></div>
<div class="hl-row"><b>观察点</b><span>{e(h['watch'])}</span></div>
</div><div class="hl-chip"><button class="chip" type="button" data-cat-go="{e(cat_id)}">{e('进入分类 · ' + cat_label)} →</button></div>
</div></article>"""


def _topic_sticker(tag: str) -> str:
    return {"新起": "st-lime", "升温": "st-coral"}.get(tag, "st-violet")


def _topic_card(t: dict) -> str:
    shots = "".join(
        f"""<div class="tshot" data-play="{e(x.get('embed',''))}" data-url="{e(x['url'])}" data-title="{e(x['title'])}">
<div class="tshot-media">{_img(x['thumbnail'], x.get('thumbnail_fallback',''), x['title'])}</div>
<p>{e(x['title'][:80])}<small>{e(x['channel'])} · {e(x['source_label'])} · {x['score']:.0f} 分</small></p>
</div>"""
        for x in t["items"]
    )
    lead = t["lead"]
    return f"""<article class="panel tcard">
<div class="tcard-head"><span class="sticker {_topic_sticker(t['tag'])}">{e(t['tag'])}</span>
<h3>{e(t['name'])}</h3><span class="sticker st-ghost">内容题材</span>
<button class="share" type="button" data-share="topic-{e(t['name'])}">分享</button></div>
<p class="tcard-desc">{e(t['desc'])}</p>
<div class="tcard-stats">{t['count']} 条视频 · {t['authors']} 个作者 · {t['new']} 条新出现 · 最高 {t['top_score']:.0f} 分</div>
<div class="tcard-lead">代表条目：<b>《{e(lead['title'][:64])}》</b> · {e(lead['channel'])}</div>
<div class="tshot-grid">{shots}</div>
</article>"""


def _past_line(brief: str) -> str:
    """Turn an issue brief into one concise archive line, without inventing facts."""
    text = (brief or "").strip()
    if not text:
        return "本期公开来源持续检索与主题归并已存档。"
    if "值得先看的是" in text:
        tail = text.split("值得先看的是", 1)[1].split("。")[0]
        head = text.split("；")[0]
        return f"{head}；值得先看的是{tail}。"
    return text[:96] + ("…" if len(text) > 96 else "")


def _past_label(raw: str) -> str:
    """'2026.12.31 01:49' -> '12 月 31 日 · 01:49'."""
    digits = "".join(ch for ch in (raw or "") if ch.isdigit())
    if len(digits) >= 12:
        return f"{int(digits[4:6])} 月 {int(digits[6:8])} 日 · {digits[8:10]}:{digits[10:12]}"
    if len(digits) >= 8:
        return f"{int(digits[4:6])} 月 {int(digits[6:8])} 日"
    return raw or ""


def _past_row(label: str, brief: str, sub: str = "已存档") -> str:
    return f"""<div class="past-row"><div class="past-date">{e(label)}<small>{e(sub)}</small></div>
<div class="past-line">{e(_past_line(brief))}</div></div>"""


def _viral_section(issue: dict) -> str:
    """Hot meme clusters + low-follower / fast-breakout video teardowns."""
    clusters = viral.build_meme_clusters(issue, limit=4)
    breakouts = viral.build_breakouts(issue, limit=4)
    stats = issue.get("stats", {})
    if not clusters and not breakouts:
        return ""

    total_cluster_views = sum(c["total_views"] for c in clusters)
    total_cluster_items = sum(c["count"] for c in clusters)
    lead = clusters[0] if clusters else None
    narrative = (
        f"本轮公开热点检索共 <b>{stats.get('hot', 0)}</b> 条，按梗归入 <b>{len(clusters)}</b> 个热点簇、"
        f"合计 <b>{total_cluster_items}</b> 条视频与 <b>{viral.fmt_num(total_cluster_views)}</b> 播放；"
        f"筛出 <b>{stats.get('breakouts', len(breakouts))}</b> 条低粉短期高赞候选，最高播放/订阅倍数 "
        f"<b>{stats.get('top_ratio', breakouts[0]['ratio'] if breakouts else 0):.1f}×</b>。"
    )
    if lead:
        narrative += (
            f"当前体量最大的是「{lead['name']}」：{lead['count']} 条、{viral.fmt_num(lead['total_views'])} 播放，"
            f"海外 {lead['overseas']} / 中文 {lead['cn']}，判定为「{lead['stage']}」。"
            "下表与卡片中的条目数、播放、订阅、倍数与发布时间均为抓取快照实数；"
            "「为什么值得跟」是依据这些数字做的阶段判断，不是平台官方榜单。"
        )

    table_rows = "".join(
        f"""<tr><td><b>{e(c['name'])}</b></td><td><span class="sticker {'st-lime' if c['stage'] in ('已成规模','跨平台扩散') else 'st-coral' if c['stage']=='海外萌芽' else 'st-violet'}">{e(c['stage'])}</span></td>
<td class="num">{c['count']}</td><td class="num">{e(viral.fmt_num(c['total_views']))}</td>
<td class="num">海外 {c['overseas']} / 中文 {c['cn']}</td><td class="num">{c['fresh']}</td>
<td>{e(c['lead'].get('title','')[:44])}</td></tr>"""
        for c in clusters
    )
    evidence = f"""<div class="evidence-wrap"><table class="evidence">
<thead><tr><th>热点簇</th><th>扩散阶段</th><th>条目</th><th>合计播放</th><th>平台分布</th><th>本期新增</th><th>代表作品</th></tr></thead>
<tbody>{table_rows}</tbody></table></div>""" if clusters else ""

    meme_cards = []
    for c in clusters:
        lead_item = c["lead"]
        pic = _img(
            lead_item.get("thumbnail", ""), lead_item.get("thumbnail_fallback", ""),
            lead_item["title"], "meme-img",
        ) if lead_item.get("thumbnail") else ""
        visual = (
            f'<div class="meme-visual" data-play="{e(lead_item.get("embed", ""))}" data-url="{e(lead_item["url"])}" '
            f'data-title="{e(lead_item["title"])}">{pic}'
            f'<span class="meme-play">{PLAY_SVG}</span></div>'
            if pic else ""
        )
        top_links = "".join(
            f'<a href="{e(x["url"])}" target="_blank" rel="noopener">'
            f'{e(x["title"][:56])}</a>'
            for x in c["top"][:2]
        )
        meme_cards.append(f"""<article class="meme-card">
{visual}
<div class="meme-nums"><span>{c['count']} 条</span><span>{e(viral.fmt_num(c['total_views']))} 播放</span>
<span>海外 {c['overseas']} · 中文 {c['cn']}</span></div>
<span class="sticker {'st-lime' if c['stage'] in ('已成规模', '跨平台扩散') else 'st-coral' if c['stage'] == '海外萌芽' else 'st-violet'}">{e(c['stage'])}</span>
<p class="meme-narr"><b>热点讲解</b> {e(c['brief'])}</p>
<p class="meme-angle">{e(c['angle'])}</p>
<p class="meme-why">{e(c['stage_reason'])}</p>
<p class="meme-how"><b>怎么跟做</b> {e(c['how'][0])}</p>
<div class="meme-top">{top_links}</div>
</article>""")

    bo_cards = []
    for b in breakouts:
        pic = _img(
            b["thumbnail"], b["thumbnail_fallback"], b["title"], "bo-img",
        ) if b.get("thumbnail") else ""
        media = (
            f'<div class="bo-media" data-play="{e(b.get("embed", ""))}" data-url="{e(b["url"])}" '
            f'data-title="{e(b["title"])}">{pic}'
            f'<span class="bo-ratio">{b["ratio"]:.1f}×</span>'
            f'<span class="meme-play">{PLAY_SVG}</span></div>'
            if pic else ""
        )
        how = "；".join(b["how"][:2])
        bo_cards.append(f"""<article class="bo-card">
{media}<div class="bo-body">
<div class="bo-metrics"><span>{e(b['platform'])}</span><span>{e(b['age_text'])}</span>
<span>{e(viral.fmt_num(b['views']))} 播放</span><span>{e(viral.fmt_num(b['followers']))} 订阅</span></div>
<h4><a href="{e(b['url'])}" target="_blank" rel="noopener">{e(b['title'][:72])}</a></h4>
<div class="bo-row"><b>为什么爆</b>{e(b['why'])}</div>
<div class="bo-row"><b>怎么做</b>{e(how)}。</div>
<div class="bo-row care"><b>要注意</b>{e(b['care'])}</div>
</div></article>""")

    return f"""<section id="viral"><div class="wrap">
<div class="sec-head"><div><span class="eyebrow">Hot meme &amp; breakout</span>
<h2>热点创作监测</h2>
<p>追踪法老替疼、灭霸、哈利波特等热点二创的跨平台扩散，并拆解低粉短期高赞视频；播放、订阅与发布时长均为公开抓取实数。</p></div>
<span style="font-size:12px;color:var(--sub);max-width:360px;text-align:right">
本轮热点检索 <b style="color:var(--lime)">{stats.get('hot', 0)}</b> 条 ·
破圈候选 <b style="color:var(--coral)">{stats.get('breakouts', 0)}</b> 条</span></div>
<div class="viral-lead">{narrative}</div>
{evidence}
<div class="viral-sub"><h3>热点梗扩散 · 逐簇讲解</h3><span>每一簇先列数据，再给扩散判断与可执行的跟做方向</span></div>
<div class="meme-grid">{''.join(meme_cards)}</div>
<div class="viral-sub"><h3>低粉短期高赞 · 拆解</h3><span>14 天内发布、播放/订阅 ≥ 5 倍，按倍数与绝对播放综合排序</span></div>
<div class="bo-list">{''.join(bo_cards)}</div>
</div></section>"""


def _monitor_section(issue: dict) -> str:
    """Data definitions + metric-driven screening + video hotspot ranking."""
    from collections import Counter
    from . import metrics as mx

    signals = issue.get("signals") or mx.build_signals(issue)
    related = issue.get("related_signals")
    if related is None:
        related = mx.build_related(issue)
    clusters = issue.get("data_clusters") or mx.build_data_clusters(signals)
    mon = issue.get("monitor") or mx.monitor_stats(signals, related)
    defs = issue.get("metric_defs") or mx.METRIC_DEFS
    th = issue.get("thresholds") or {}
    br = th.get("breakout", mx.BREAKOUT)
    win_d = th.get("hot_window_days", mx.HOT_WINDOW_DAYS)
    min_vel = th.get("hot_min_velocity", mx.HOT_MIN_VELOCITY)
    min_ratio = th.get("hot_min_ratio", mx.HOT_MIN_RATIO)
    min_growth = th.get("hot_min_growth", mx.HOT_MIN_GROWTH)
    min_delta = th.get("hot_min_delta", mx.HOT_MIN_DELTA)
    if not signals and not related:
        return ""

    platform_counts = Counter(s["platform"] for s in signals)
    platform_options = "".join(
        f'<option value="{e(p)}">{e(p)} ({n})</option>'
        for p, n in sorted(platform_counts.items(), key=lambda x: -x[1])
    )
    source_line = " · ".join(f"{e(p)} {n}" for p, n in sorted(platform_counts.items(), key=lambda x: -x[1]))
    avail = issue.get("data_availability") or mx.DATA_AVAILABILITY
    compact_rules = (
        f'<div class="thresh"><b>筛选门槛</b> · AI 证据 + 时效 ≤{win_d} 天 + 播放 ≥{mx.fmt_num(mx.HOT_MIN_VIEWS)}'
        f' + 爆发四条之一（≥{min_vel:.0f}/h · ≥{min_ratio:.1f}× · 增长 ≥{min_growth * 100:.0f}% · Δ≥{mx.fmt_num(min_delta)}）</div>'
        f'<div class="thresh"><b>口径依据</b> · 指标定义、分级权重与六平台可得性折叠在文末「口径依据」中备查</div>'
    )
    w = th.get("weights", mx.HOT_INDEX_WEIGHTS)
    zh_w = {"volume": "体量(播放)", "ratio": "破圈倍数", "velocity": "每小时增速",
            "growth": "跨期增长", "persistence": "在榜期数"}
    weight_line = " + ".join(f"{v:.0f}·{zh_w.get(k, k)}" for k, v in w.items())

    rows = []
    for s in signals:
        flags = (
            ('<span class="sig-flag bo">破圈</span>' if s["breakout"] else "")
            + ('<span class="sig-flag fast">快增</span>' if s["fast"] else "")
            + ('<span class="sig-flag surge">跃升</span>' if s["surge"] else "")
        )
        title = (
            f'<button class="sig-play" type="button" data-play="{e(s["embed"])}" data-url="{e(s["url"])}" '
            f'data-title="{e(s["title"])}" title="播放">▶</button>'
            f'<button class="sig-title" type="button" data-play="{e(s["embed"])}" data-url="{e(s["url"])}" '
            f'data-title="{e(s["title"])}">{e(s["title"][:50])}</button>'
            f'<a class="sig-src" href="{e(s["url"])}" target="_blank" rel="noopener" title="打开原视频">↗</a>'
        )
        rows.append(f"""<tr class="sig-row" data-ratio="{s['ratio']}" data-velocity="{s['velocity']}"
 data-growth="{s['growth']}" data-platform="{e(s['platform'])}" data-breakout="{int(s['breakout'])}"
 data-hot="{s['hot_index']}" data-appeara="{s['appearances']}" data-delta="{s['delta_views']}"
 data-grade="{e(s['grade'])}" data-rank="{s['rank']}" data-video="1">
<td><span class="sig-grade {s['grade']}">{s['grade']}</span></td><td class="num">{s['rank']}</td>
<td>{title}</td>
<td>{e(s['platform'])}</td>
<td class="num">{e(mx.fmt_num(s['views']))}</td>
<td class="num">{e(mx.fmt_num(s['followers'])) if s['followers'] else '—'}</td>
<td class="num">{(f"{s['ratio']:.1f}×" if s['ratio'] else '—')}</td><td>{e(s['age_text'])}</td>
<td class="num">{e(mx.fmt_num(s['velocity'])) + '/h' if s['velocity'] else '—'}</td>
<td class="delta">{'+' + mx.fmt_num(s['delta_views']) if s['delta_views'] else '—'}</td>
<td class="delta">{s['growth'] * 100:.1f}%</td><td class="num">{s['appearances']} 期</td>
<td class="idx">{s['hot_index']:.1f}</td><td>{flags}</td></tr>""")

    cluster_html = "".join(
        f"""<div class="cluster-pill"><b>#{e(c['token'])}</b>
<span>{c['count']} 条 · {e(mx.fmt_num(c['total_views']))} 播放 · 均值 {c['avg_ratio']:.1f}× ·
Δ {e(mx.fmt_num(c['delta_views']))}</span></div>"""
        for c in clusters
    )
    rel_cards = "".join(
        f"""<div class="rel-card"><div class="rel-top"><span class="rel-plat">{e(r['platform'])}</span>
<span class="rel-kind">{e(r['kind'])}</span></div>
<a href="{e(r['url'])}" target="_blank" rel="noopener">{e(r['title'][:66])}</a>
<div class="rel-meta">{e(r['engagement_kind'])} {e(mx.fmt_num(r['engagement']))} · {e(r['age_text'])}</div></div>"""
        for r in related
    )
    rel_block = (
        '<div class="viral-sub"><h3>关联信号 · 不入热点榜</h3>'
        '<span>非视频条目与仅有公开报道转引的社媒内容（GitHub / Hacker News / 模型 / Product Hunt / X / Instagram / TikTok / Facebook）；'
        '没有可比的公开播放数，因此不参与热点指数排序，只作为来源覆盖与线索</span></div>'
        + (f'<div class="rel-grid">{rel_cards}</div>' if rel_cards else '')
    )

    snap_n = len(issue.get("past_issues", [])) + 1
    peak_n = sum(1 for s in signals if s["grade"] == "S" or s["velocity"] >= mx.FAST_VELOCITY)
    sustain_n = sum(1 for s in signals if s["appearances"] >= 2)
    view_note = (
        f'<div class="view-note" id="fViewNote"'
        f' data-all="全部入榜：按热点指数降序（{e(weight_line)}），本期共 {len(signals)} 条可播 AI 热点视频。"'
        f' data-peak="本期峰值：当期快照的数据最高点，热点指数 S 级（前 15%）或增速 ≥{e(mx.fmt_num(mx.FAST_VELOCITY))}/h，共 {peak_n} 条。"'
        f' data-sustain="持续热点：连续在榜 ≥2 期，按在榜期数与跨期 Δ 排序，共 {sustain_n} 条；已积累 {snap_n} 期快照，满 14 期后即两周窗口。">'
        f'全部入榜：按热点指数降序（{e(weight_line)}），本期共 {len(signals)} 条可播 AI 热点视频。</div>'
    )

    return f"""<section id="monitor"><div class="wrap">
<div class="sec-head"><div><span class="eyebrow">Metric-driven monitoring</span>
<h2>热点数据监测</h2>
<p>热点榜只收<b style="color:var(--lime)">可播放的 AI 热点视频</b>：按 AI 证据、时效、体量与爆发门槛筛出，再由数据决定谁入榜、谁排前面；
播放很高但没有 AI 证据、发布时间不可核验或不满足爆发条件的视频一律不入榜。本期入榜
<b style="color:var(--coral)">{mon['pool']}</b> 条（全部可点播），{mon['tracked']} 条跨期在榜、
{mon['with_delta']} 条有真实播放增量（合计 +{e(mx.fmt_num(mon['total_delta']))}）；
另有 {mon.get('related', 0)} 条非视频 / 转引关联信号单列。</p></div>
<span style="font-size:11.5px;color:var(--sub);max-width:320px;text-align:right">
排序唯一依据：热点指数<br>{e(weight_line)}</span></div>
<div class="thresh-row" style="margin:0 0 18px"><div class="thresh"><b>入榜来源覆盖</b> · {source_line}</div>{compact_rules}</div>

<div class="viral-sub"><h3>按数据筛选 · AI 热点视频榜</h3><span>全部为可播放视频，点 ▶ 或标题即播；时间视图只切换同一指标下的观察尺度，不重复计数</span></div>
<div class="time-views" id="fViews">
<button class="tv on" type="button" data-view="all">全部入榜 <i>{len(signals)}</i></button>
<button class="tv" type="button" data-view="peak">本期峰值 <i>{peak_n}</i></button>
<button class="tv" type="button" data-view="sustain">持续热点 <i>{sustain_n}</i></button>
</div>
{view_note}
<div class="filter-bar">
<label>倍数 ≥ <select id="fRatio"><option value="0">不限</option><option value="5">5×</option>
<option value="10">10×</option><option value="20">20×</option><option value="50">50×</option></select></label>
<label>增速 ≥ <select id="fVel"><option value="0">不限</option><option value="1000">1,000/h</option>
<option value="5000">5,000/h</option><option value="20000">20,000/h</option></select></label>
<label>增长率 ≥ <select id="fGrowth"><option value="0">不限</option><option value="0.01">1%</option>
<option value="0.05">5%</option></select></label>
<label>平台 <select id="fPlatform"><option value="all">全部平台</option>{platform_options}</select></label>
<label><button id="fBreakout" type="button" data-on="0">只看破圈</button></label>
<span class="filter-hit" id="fHit">命中 {len(signals)} / {len(signals)}</span>
</div>
<div class="sig-wrap"><table class="sig-table">
<thead><tr><th>级</th><th>#</th><th>AI 热点视频 · 点击播放</th><th>平台</th><th>播放</th><th>订阅</th><th>倍数</th>
<th>发布</th><th>增速/h</th><th>Δ播放</th><th>增长率</th><th>在榜</th><th>指数</th><th>数据标记</th></tr></thead>
<tbody id="sigBody">{''.join(rows)}</tbody></table></div>
{rel_block}
<div class="viral-sub"><h3>数据自动成簇</h3><span>由入榜视频标题高频词 + 播放加权生成，非人工预设梗名单</span></div>
<div class="cluster-strip">{cluster_html}</div>
</div></section>"""


def _guide_section(issue: dict, categories: list[dict]) -> str:
    """Explicit reading roadmap + mutually exclusive category map."""
    stats = issue.get("stats", {})
    steps = [
        ("01", "热点数据监测", "由 AI 证据、时效、体量与爆发门槛筛出可播放热点并排名；完整口径折叠在文末", "#monitor", f"{(issue.get('monitor') or {}).get('pool', 0)} 条入榜视频"),
        ("02", "本期头条", "S / A 分级的热点新闻：讲清发生了什么、代表视频是谁、数据支撑在哪", "#headlines", f"{len(analysis.build_headlines(issue, 4))} 条精选"),
        ("03", "热点时间线", "以今天为中心看前后半年，含观察窗口、逐月文字讲解与历史热点", "timeline.html", f"{stats.get('hot', 0)} 条热点"),
        ("04", "热点创作监测", "法老替疼、灭霸、哈利波特等二创簇的扩散讲解，与低粉高赞视频拆解", "#viral", f"{stats.get('clusters', 0)} 簇 · {stats.get('breakouts', 0)} 条破圈"),
        ("05", "视频题材", "把可播放视频按题材聚成小专题，点封面直接看片", "#topics", "按题材看片"),
        ("06", "分类索引", "按视频内容分题材筛选可播视频，支持关键词搜索", "#index", f"{stats.get('video', 0)} 条可播视频"),
        ("07", "往期", "每天一期存档，回看判断与热点是怎么变化的", "#past", f"已存 {len(issue.get('past_issues', []))} 期"),
        ("08", "我的判断", "主观观察与信息流校准：写清判断、数据核对与推翻条件", "#notes", "与自动榜隔离"),
        ("09", "口径依据", "指标定义、阈值与六平台可得性折叠备查，全部可核验", "#method", "0 密钥 · 0 费用"),
    ]
    cards = "".join(
        f"""<a class="guide-card" href="{e(href)}"><span class="guide-num">{num}</span>
<h3>{e(label)}</h3><p>{e(desc)}</p><span class="guide-foot">{e(foot)} →</span></a>"""
        for num, label, desc, href, foot in steps
    )
    video_cats = [c for c in categories if c["id"] != "signals"]
    catmap = "".join(
        f"""<button class="catmap" type="button" data-cat-go="{e(c['id'])}">
<div class="catmap-top"><b>{e(c['label'])}</b><span>{c['count']} 条</span></div>
<small>{e(c['desc'])}</small><span class="catmap-go">跳到该分类 →</span></button>"""
        for c in video_cats
    )
    return f"""<section id="guide"><div class="wrap">
<div class="sec-head"><div><span class="eyebrow">Reading guide</span>
<h2>怎么读这一期</h2><p>先看导览选入口，再按视频题材直接跳到想看的片子；分类看内容，不看来源。</p></div>
<span style="font-size:11.5px;color:var(--sub);max-width:330px;text-align:right">
所有数字来自公开抓取快照 · 无密钥、无付费源</span></div>
<div class="guide-grid">{cards}</div>
<div class="viral-sub" style="margin-top:24px"><h3>视频内容分类</h3>
<span>按题材看可播视频；非视频与公开报道转引收在「分类索引」末项</span></div>
<div class="catmap-grid">{catmap}</div>
</div></section>"""


def _timeline_preview(issue: dict, data: dict | None) -> str:
    """Compact timeline module on the main page, linking to the full timeline."""
    if not data:
        return ""
    steps = []
    for mo in reversed(data.get("months", [])):
        for ev in mo.get("events", []):
            if ev.get("big") or ev.get("lane") == "meme":
                steps.append(ev)
        if len(steps) >= 9:
            break
    steps = sorted(steps, key=lambda x: (x["date"], x["views"], x["score"]), reverse=True)[:8]
    if not steps:
        return ""
    cards = "".join(
        f"""<a class="tlprev-step{' big' if x['big'] else ''}" href="timeline.html#{e(x['id'])}">
<span class="tlprev-date">{e(x['date'][5:].replace('-', '.'))} · {e(x['weekday'])}</span>
<h4>{e(x['title'][:48])}</h4>
<p>{e(x['explain'][:74])}…</p>
<span class="tlprev-meta">{e(x['source_label'])}{(' · ' + viral.fmt_num(x['views']) + ' 播放') if x['views'] else ''}</span>
</a>""" for x in steps
    )
    wins = (data.get("signals_top") or [])[:2]
    win_line = "".join(
        f'<span class="sticker {"st-coral" if i == 0 else "st-lime"}" style="margin-right:8px">'
        f'{e(w["status"])} · 指数 {w["index"]:.1f}</span>'
        for i, w in enumerate(wins)
    )
    return f"""<section id="timeline-preview"><div class="wrap">
<div class="tlprev-head"><div><span class="eyebrow">Hotspot timeline</span>
<h2 style="margin:6px 0 4px;font-size:clamp(24px,3vw,34px);font-weight:900;letter-spacing:-.03em">热点时间线</h2>
<p style="margin:0;color:var(--sub);font-size:13px">按发布日期串起近半年热点，每条附播放 / 订阅 / 发布时间与跟做解读。{win_line}</p></div>
<a class="btn btn-lime" href="timeline.html">打开完整时间线 →</a></div>
<div class="tlprev-track">{cards}</div>
</div></section>"""


def _past_section(issue: dict) -> str:
    rows = []
    # Current issue first so the archive is useful from day one.
    rows.append(_past_row(
        _past_label(issue.get("date_display", "")), issue.get("brief", ""), f"本期 · Vol. {issue.get('issue_no', 1):03d}"
    ))
    past = issue.get("past_issues", [])
    for p in reversed(past):
        if isinstance(p, str):
            rows.append(_past_row(_past_label(p), "已归档的每日检索快照。", "往期"))
        elif isinstance(p, dict):
            no = p.get("issue_no")
            sub = f"Vol. {no:03d}" if isinstance(no, int) else "往期"
            rows.append(_past_row(_past_label(p.get("date_display") or p.get("date", "")), p.get("brief", ""), sub))
    head, extra = rows[:7], rows[7:]
    extra_html = f'<div class="past-list past-extra" id="pastExtra">{"".join(extra)}</div>' if extra else ""
    btn = (
        f'<div class="past-more"><button class="btn btn-outline" id="pastBtn" type="button">'
        f'查看全部 {len(rows)} 期存档 ↓</button></div>'
        if len(rows) > 7 else
        (f'<div class="past-more"><span style="font-size:11.5px;color:var(--sub)">'
         f'已存档 {len(rows)} 期 · 每天 08:00 自动新增一期</span></div>')
    )
    return f"""<section id="past"><div class="wrap">
<div class="sec-head"><div><span class="eyebrow">Archive</span><h2>往期</h2>
<p>每天一期的判断留档，可回看趋势是怎么变化的。</p></div></div>
<div class="past-list">{"".join(head)}</div>{extra_html}{btn}
</div></section>"""


NOTES_FILE = ROOT / "radar" / "notes.json"


def _notes_section() -> str:
    """Editorial personal-judgment column, strictly separate from measured data."""
    if not NOTES_FILE.exists():
        return ""
    data = json.loads(NOTES_FILE.read_text(encoding="utf-8"))
    notes = data.get("notes") or []
    if not notes:
        return ""
    vclass = {"已证实": "nv-yes", "待验证": "nv-wait", "未证实": "nv-no"}
    cards = []
    for n in notes:
        links = "".join(
            f'<a href="{e(l["url"])}" target="_blank" rel="noopener">↗ {e(l["label"])}</a>'
            for l in (n.get("links") or [])
        )
        cards.append(f"""<article class="note-card">
<div class="note-top"><span class="eyebrow">My note · 主观观察</span>
<span class="note-verdict {e(vclass.get(n['verdict'], 'nv-no'))}">{e(n['verdict'])}</span></div>
<h3 class="note-title">{e(n['title'])}</h3>
<div class="note-row"><b>我的判断</b>{e(n['claim'])}</div>
<div class="note-src">来源：{e(n.get('source', '个人观察'))}</div>
<div class="note-row"><b>数据校验</b>{e(n['check'])}</div>
<div class="note-row"><b>推翻条件</b>{e(n['falsifier'])}</div>
{f'<div class="note-links">{links}</div>' if links else ''}
</article>""")
    return f"""<section id="notes"><div class="wrap">
<div class="sec-head"><div><span class="eyebrow">Editorial notes</span>
<h2>我的判断</h2><p>{e(data.get('intro', ''))}</p></div>
<span style="font-size:11.5px;color:var(--sub);max-width:300px;text-align:right">
手动维护 · 最近更新 {e(data.get('updated', ''))}<br>与自动监测榜完全隔离</span></div>
<div class="note-grid">{''.join(cards)}</div>
</div></section>"""


def _appendix_section(issue: dict) -> str:
    """Collapsed data basis at the end of the page: metric definitions & platform availability."""
    from . import metrics as mx

    defs = issue.get("metric_defs") or mx.METRIC_DEFS
    avail = issue.get("data_availability") or mx.DATA_AVAILABILITY
    th = issue.get("thresholds") or {}
    br = th.get("breakout", mx.BREAKOUT)
    w = th.get("weights", mx.HOT_INDEX_WEIGHTS)
    zh_w = {"volume": "体量(播放)", "ratio": "破圈倍数", "velocity": "每小时增速",
            "growth": "跨期增长", "persistence": "在榜期数"}
    weight_line = " + ".join(f"{v:.0f}·{zh_w.get(k, k)}" for k, v in w.items())
    win_d = th.get("hot_window_days", mx.HOT_WINDOW_DAYS)
    min_vel = th.get("hot_min_velocity", mx.HOT_MIN_VELOCITY)
    min_ratio = th.get("hot_min_ratio", mx.HOT_MIN_RATIO)
    min_growth = th.get("hot_min_growth", mx.HOT_MIN_GROWTH)
    min_delta = th.get("hot_min_delta", mx.HOT_MIN_DELTA)

    def_rows = "".join(
        f"<tr><td><code>{e(d['key'])}</code> · <b>{e(d['name'])}</b></td>"
        f"<td>{e(d['formula'])}</td><td>{e(d['src'])} · {e(d['use'])}</td></tr>"
        for d in defs
    )
    avail_rows = "".join(
        f"<tr><td><b>{e(a['platform'])}</b></td><td>{e(a['access'])}</td>"
        f"<td>{e(a['metrics'])} · {e(a['video'])} · {e(a['screen'])}</td></tr>"
        for a in avail
    )
    rules = [
        ("AI 证据", "标题 / 摘要 / 频道名命中 AI 生成词（英文词边界），泛热门不入榜"),
        ("时效与体量", f"可核验发布时间 ≤{win_d} 天；公开播放 ≥{mx.fmt_num(mx.HOT_MIN_VIEWS)}"),
        ("爆发", f"四条满足其一：≥{min_vel:.0f}/h · ≥{min_ratio:.1f}× · 增长 ≥{min_growth * 100:.0f}% · Δ≥{mx.fmt_num(min_delta)}"),
        ("破圈 / 快增 / 跃升", f"{br['window_days']} 天内播放 ≥{mx.fmt_num(br['min_views'])}、订阅 ≥{br['min_followers']}、倍数 ≥{br['min_ratio']}×；快增 ≥{mx.fmt_num(mx.FAST_VELOCITY)}/h，跃升增长 ≥{mx.SURGE_GROWTH * 100:.0f}% 或 Δ≥{mx.fmt_num(mx.SURGE_DELTA)}"),
        ("分级与排序", f"按热点指数（{weight_line}）分位：S 前 15% / A 前 50% / B 其余；全部入榜视频带播放源，非视频与转引单列"),
    ]
    rule_html = "".join(f"<li><b>{e(k)}</b>：{e(v)}</li>" for k, v in rules)
    return f"""<section id="method"><div class="wrap">
<div class="sec-head appendix-head"><div><span class="eyebrow">Appendix · Data basis</span>
<h2>口径依据</h2><p>指标定义、阈值与六平台可得性折叠备查，供核对榜单计算方式，不作为主要阅读路径。</p></div></div>
<div class="appendix-grid">
<details class="appendix-box"><summary>指标口径与数据定义 <small>{len(defs)} 项 · 点击展开</small></summary>
<div class="def-wrap"><table class="def-table">
<thead><tr><th>字段 / 指标</th><th>定义 / 公式</th><th>来源 · 作用</th></tr></thead>
<tbody>{def_rows}</tbody></table></div>
<ul class="appendix-rules">{rule_html}</ul>
</details>
<details class="appendix-box"><summary>六平台数据可得性 <small>{len(avail)} 个平台 · 点击展开</small></summary>
<div class="def-wrap"><table class="def-table">
<thead><tr><th>平台</th><th>接入方式</th><th>可核验指标 · 形态 · 参与筛选</th></tr></thead>
<tbody>{avail_rows}</tbody></table></div>
</details>
</div></div></section>"""


def render(issue: dict, timeline_data: dict | None = None) -> Path:
    if timeline_data is None:
        from . import timeline as _timeline
        timeline_data = _timeline.build_timeline(issue)
    items = issue.get("items", [])
    stats = issue.get("stats", {})
    headlines = analysis.build_headlines(issue, limit=4)
    video_topics = analysis.build_video_topics(issue, limit=4)
    categories = analysis.build_categories(items)
    lead_video = headlines[0]["lead"] if headlines else (items[0] if items else None)

    hero_feature = ""
    if lead_video and lead_video.get("thumbnail"):
        hero_feature = f"""<div class="hero-feature">
<div class="hf-visual" data-play="{e(lead_video.get('embed',''))}" data-url="{e(lead_video['url'])}" data-title="{e(lead_video['title'])}">
<span class="hf-k">▶ 本期主推视频</span>
{_img(lead_video['thumbnail'], lead_video.get('thumbnail_fallback',''), lead_video['title'])}
<span class="hf-play">{PLAY_SVG}</span>
</div><div class="hf-cap"><a href="{e(lead_video['url'])}" target="_blank" rel="noopener">{e(lead_video['title'][:78])}</a>
<div class="hf-m"><span>{e(lead_video['source_label'])} · {e(lead_video['topic'])}</span><span>{lead_video.get('score', lead_video.get('hot_index', 0)):.0f} 分</span></div></div>
</div>"""

    video_cats = [c for c in categories if c["id"] != "signals" and c["count"] > 0]
    signal_items = next((c["items"] for c in categories if c["id"] == "signals"), [])
    tabs = "".join(
        f'<button class="tab{" on" if i == 0 else ""}" type="button" data-cat="{e(c["id"])}">'
        f'{e(c["label"])}<i>{c["count"]}</i></button>'
        for i, c in enumerate(video_cats)
    )
    desc = "".join(
        f'<span class="cat-desc" data-desc="{e(c["id"])}" style="{"display:inline" if i == 0 else "display:none"}">'
        f'— {e(c["desc"])}</span>'
        for i, c in enumerate(video_cats)
    )
    cards = "".join(_card(x, c["id"]) for c in video_cats for x in c["items"])
    if not cards:
        cards = '<div class="empty">本期暂无可播放视频。</div>'
    initial_cat = video_cats[0]["id"] if video_cats else ""
    signal_lines = "".join(
        f'<div class="sig-line"><a href="{e(x["url"])}" target="_blank" rel="noopener">'
        f'{e(x["title"][:88])}</a><small>{e(x.get("source_label", ""))} · {e(x.get("topic", ""))}</small></div>'
        for x in signal_items
    )
    signal_fold = (
        f'<details class="signals-fold"><summary>其他来源线索 {len(signal_items)} 条'
        f'（非视频与公开报道转引，不参与上方视频筛选）</summary>'
        f'<div class="signals-list">{signal_lines}</div></details>'
        if signal_items else ""
    )

    html_text = f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="dark"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex">
<title>{e(issue['site_name'])} · Vol. {issue['issue_no']}</title>
<style>{CSS}</style></head><body>

<header class="nav"><div class="wrap nav-in">
<a class="brand" href="#top"><span class="brand-mark">✳</span>{e(issue['site_name'])}<small>{e(issue['site_name_en'])}</small></a>
<nav class="nav-links"><a href="#monitor">数据监测</a>
<a href="#headlines">本期头条</a><a href="timeline.html">热点时间线</a><a href="#viral">热点拆解</a>
<a href="#index">视频索引</a><a href="#notes">我的判断</a></nav>
<div class="nav-cta"><button class="mini" id="themeBtn" type="button">暗夜 / 日光</button>
<a class="btn btn-lime" style="padding:8px 16px" href="#monitor">看监测榜</a></div>
</div></header>

<section class="hero" id="top">
<span class="blob b1"></span><span class="blob b2"></span>
<svg class="doodle" style="right:6%;bottom:14%;width:80px" viewBox="0 0 80 80" fill="none"><path d="M40 4L47 31L74 22L53 42L74 58L46 51L40 76L33 51L6 58L27 42L6 22L33 31Z" stroke="var(--lime)" stroke-width="2"/></svg>
<div class="wrap hero-in">
<div><span class="eyebrow">Overseas AI &amp; Creative Technology · Vol. {issue['issue_no']:03d}</span>
<h1>每天一期<br><em>海外创意技术速读</em></h1>
<p>从 YouTube、Bluesky、Mastodon、Product Hunt、Hugging Face、Hacker News 与 GitHub 的公开内容里持续检索，X / Instagram 以公开报道转引补充。不堆信息流，只留下有数据依据的判断与可看的视频。</p>
<div class="hero-actions"><a class="btn btn-lime" href="#monitor">看热点数据监测</a>
<a class="btn btn-outline" href="timeline.html">看热点时间线</a></div>
</div>{hero_feature}
</div><div class="hero-strip"><div class="wrap hero-strip-in">
<span>Vol. {issue['issue_no']:03d} · {e(issue['date_display'])}</span>
<span>{stats.get('video',0)} AI VIDEOS</span><span>{stats.get('total',0)} ITEMS</span>
<span>{stats.get('sources',0)} PUBLIC SOURCES</span><span>{e(issue['time_label'])}</span>
</div></div></section>

<div style="padding:20px 0 0"><div class="wrap panel status-in">
<span class="sticker st-lime">持续检索 · 每天 08:00</span>
<span><b>{stats.get('new',0)}</b>本期新出现</span>
<span><b>{stats.get('continuous',0)}</b>连续在榜</span>
<span><b>{stats.get('rising',0)}</b>热度上升</span>
<span class="status-n">跨期 URL 去重，重复内容轻微降权 · 已追踪近 {len(issue.get('past_issues',[]))} 期</span>
</div></div>

{_guide_section(issue, categories)}

<section id="headlines"><div class="wrap">
<div class="sec-head"><div><span class="eyebrow">Headline analysis</span>
<h2>本期头条</h2><p>按监测数据写成快报：一眼看清热点是什么、哪支视频在带节奏、播放与爆发数据如何；点封面即可看片。</p></div>
<span style="font-size:12px;color:var(--sub);max-width:420px;text-align:right">{e(issue['brief'])}</span></div>
<div class="headlines">{''.join(_headline(h, i+1) for i, h in enumerate(headlines))}</div>
</div></section>

{_timeline_preview(issue, timeline_data)}

{_monitor_section(issue)}

{_viral_section(issue)}

<section id="topics"><div class="wrap">
<div class="sec-head"><div><span class="eyebrow">Video topics</span>
<h2>视频题材</h2><p>把可播放的视频按题材聚成小专题，点任意封面直接播放；数据均来自当期真实抓取。</p></div></div>
<div class="topic-grid">{''.join(_topic_card(t) for t in video_topics)}</div>
</div></section>

<section id="index"><div class="wrap">
<div class="sec-head"><div><span class="eyebrow">Clean index</span>
<h2>分类索引</h2><p>按视频内容选题材、再用关键词缩小范围；其他来源线索折叠在下方。{desc}</p></div>
<input class="search" id="search" type="search" placeholder="搜索视频标题、作者或关键词…"></div>
<div class="controls"><div class="tabs" id="tabs">{tabs}</div>
<span style="font-size:11px;color:var(--sub)">标记：<span class="tflag new">NEW</span>本期新出现
<span class="tflag keep">连续</span>在榜</span></div>
<div class="qchips" id="qchips"><span class="q-label">AI 视频关键词</span>
{''.join(f'<button class="qchip" data-q="{e(q)}" type="button">{e(q)}</button>' for q in config.VIDEO_CHIPS)}
</div>
<div class="card-grid" id="cardList">{cards}</div>
<div class="more-row"><button class="btn btn-outline" id="moreBtn" type="button">显示更多</button></div>
{signal_fold}
</div></section>

{_past_section(issue)}

{_notes_section()}

{_appendix_section(issue)}

<section id="about" style="padding-top:10px"><div class="wrap panel about-in">
<div><span class="eyebrow">Sources &amp; method</span>
<h2 style="margin:8px 0 0;font-size:20px">可核验的持续检索</h2>
<p>每天 08:00（北京时间）轮询公开接口；跨期按 URL 去重并追踪连续在榜、播放增量与增长率。热点榜只收可播放的 AI 热点视频，必须同时满足：标题/摘要/频道名有 AI 证据、发布时间可核验且 ≤ 14 天、播放 ≥ 5,000、以及爆发四条之一（增速 ≥ 300/h、倍数 ≥ 5×、跨期增长 ≥ 5%、跨期增量 ≥ 5,000）；再按「体量 25 + 增速 30 + 倍数 25 + 增长 10 + 持续 10」的热点指数排序。没有可比播放数的 X / Instagram / TikTok / Facebook 转引与非视频条目只列关联信号，不入榜、不编造数字。指标公式、阈值与六平台可得性见文末「口径依据」；主观观察单列「我的判断」，不参与热点指数与自动分类。</p>
</div><div class="about-stats">
<div><b>{stats.get('channels',0)}</b><span>YouTube 频道</span></div>
<div><b>{stats.get('sources',0)}</b><span>公开来源</span></div>
<div><b>24h</b><span>更新周期</span></div>
<div><b>0</b><span>密钥与费用</span></div>
</div></div></section>

<footer><div class="wrap foot-bottom">
<span>© {e(issue['date'][:4])} {e(issue['site_name'])} · {e(issue['site_by'])} · 独立项目</span>
<span>Imagery from official YouTube / Bluesky / Mastodon thumbnails · X &amp; Instagram via public citations</span>
</div><div class="wrap foot-links"><a href="#guide">阅读导览</a><a href="#topics">视频题材</a><a href="#past">往期存档</a><a href="#method">口径依据</a><a href="#about">关于</a></div></footer>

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
var tabs=document.querySelectorAll('#tabs .tab'),
 cards=document.querySelectorAll('#cardList .gcard'),
 qchips=document.querySelectorAll('#qchips .qchip'),
 searchBox=document.getElementById('search'),
 moreBtn=document.getElementById('moreBtn'),
 descs=document.querySelectorAll('.cat-desc');
var cur='{e(initial_cat)}',shown=12,STEP=12;
function applyFilter(){{
 var q=(searchBox.value||'').trim().toLowerCase(),n=0;
 cards.forEach(function(c){{
  var ok=(cur==='all'||c.dataset.cat===cur)&&(!q||(c.dataset.search||'').indexOf(q)>=0);
  var visible=ok&&n<shown;
  if(ok)n++;
  c.style.display=visible?'':'none';
 }});
 moreBtn.style.display=(n>shown)?'inline-flex':'none';
 moreBtn.textContent='显示更多（剩余 '+(n-shown)+' 条）';
 descs.forEach(function(d){{d.style.display=(d.dataset.desc===cur)?'inline':'none';}});
}}
tabs.forEach(function(b){{b.onclick=function(){{
 tabs.forEach(function(x){{x.classList.remove('on')}});b.classList.add('on');
 cur=b.dataset.cat;shown=STEP;clearChips();applyFilter();
}};}});
function clearChips(){{qchips.forEach(function(x){{x.classList.remove('on')}});}}
qchips.forEach(function(b){{b.onclick=function(){{
 var was=b.classList.contains('on');clearChips();
 if(was){{searchBox.value='';}}else{{b.classList.add('on');cur='all';shown=STEP;searchBox.value=b.dataset.q;
  tabs.forEach(function(x){{x.classList.remove('on')}});}}
 applyFilter();
}};}});
searchBox.oninput=function(){{cur='all';shown=STEP;tabs.forEach(function(x){{x.classList.remove('on')}});clearChips();applyFilter();}};
moreBtn.onclick=function(){{shown+=STEP;applyFilter();}};
function selectCat(cat){{
 var hit=null;tabs.forEach(function(x){{if(x.dataset.cat===cat)hit=x;}});
 if(hit){{tabs.forEach(function(x){{x.classList.remove('on')}});hit.classList.add('on');cur=cat;}}
 else{{cur='all';tabs.forEach(function(x){{x.classList.remove('on')}});}}
 shown=STEP;searchBox.value='';clearChips();applyFilter();
 document.getElementById('index').scrollIntoView({{behavior:'smooth'}});
}}
document.querySelectorAll('[data-cat-go]').forEach(function(b){{
 b.onclick=function(){{selectCat(b.dataset.catGo);}};
}});
document.querySelectorAll('[data-share]').forEach(function(b){{
 b.onclick=function(){{
  var url=location.href.split('#')[0]+'#'+encodeURIComponent(b.dataset.share);
  if(navigator.clipboard){{navigator.clipboard.writeText(url);}}
  var t=b.textContent;b.textContent='已复制';
  setTimeout(function(){{b.textContent=t;}},1600);
 }};
}});
var pastBtn=document.getElementById('pastBtn'),pastExtra=document.getElementById('pastExtra');
if(pastBtn&&pastExtra){{pastBtn.onclick=function(){{
 pastExtra.classList.toggle('open');
 pastBtn.textContent=pastExtra.classList.contains('open')?'收起 ↑':pastBtn.dataset.label||'收起 ↑';
}};if(!pastBtn.dataset.label)pastBtn.dataset.label=pastBtn.textContent;}}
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
var sigBody=document.getElementById('sigBody'),sigRows=Array.prototype.slice.call(document.querySelectorAll('#sigBody .sig-row')),
 baseOrder=sigRows.slice(),tvBtns=document.querySelectorAll('#fViews .tv'),
 fViewNote=document.getElementById('fViewNote'),fHit=document.getElementById('fHit'),
 fRatio=document.getElementById('fRatio'),fVel=document.getElementById('fVel'),
 fGrowth=document.getElementById('fGrowth'),fPlatform=document.getElementById('fPlatform'),
 fBreakout=document.getElementById('fBreakout'),curView='all';
function inView(r){{
 if(curView==='peak')return r.dataset.grade==='S'||parseFloat(r.dataset.velocity)>={metrics.FAST_VELOCITY};
 if(curView==='sustain')return parseInt(r.dataset.appeara,10)>=2;
 return true;
}}
function reorderRows(){{
 var ordered=baseOrder;
 if(curView==='sustain'){{
  ordered=sigRows.slice().sort(function(a,b){{
   return (parseInt(b.dataset.appeara,10)-parseInt(a.dataset.appeara,10))
    ||(parseFloat(b.dataset.delta)-parseFloat(a.dataset.delta))
    ||(parseFloat(b.dataset.hot)-parseFloat(a.dataset.hot));
  }});
 }}
 ordered.forEach(function(r){{sigBody.appendChild(r);}});
}}
function applySignalFilter(){{
 if(!sigRows.length)return;
 reorderRows();
 var minR=parseFloat(fRatio.value),minV=parseFloat(fVel.value),minG=parseFloat(fGrowth.value),
  plat=fPlatform.value,bo=fBreakout.dataset.on==='1',hit=0,total=0;
 sigRows.forEach(function(r){{
  var okView=inView(r);
  if(okView)total++;
  var ok=okView&&parseFloat(r.dataset.ratio)>=minR&&parseFloat(r.dataset.velocity)>=minV
   &&parseFloat(r.dataset.growth)>=minG&&(plat==='all'||r.dataset.platform===plat)
   &&(!bo||r.dataset.breakout==='1');
  if(ok)hit++;
  r.style.display=ok?'':'none';
 }});
 fHit.textContent='命中 '+hit+' / '+total;
 if(fViewNote)fViewNote.textContent=fViewNote.dataset[curView]||'';
}}
tvBtns.forEach(function(b){{b.onclick=function(){{
 tvBtns.forEach(function(x){{x.classList.remove('on')}});b.classList.add('on');
 curView=b.dataset.view;applySignalFilter();
}};}});
[fRatio,fVel,fGrowth,fPlatform].forEach(function(x){{x.onchange=applySignalFilter;}});
[fBreakout].forEach(function(b){{b.onclick=function(){{
 var on=b.dataset.on==='1';b.dataset.on=on?'0':'1';
 b.style.background=on?'transparent':'var(--coral)';
 b.style.color=on?'var(--ink)':'#fff';
 applySignalFilter();
}};}});
applySignalFilter();
applyFilter();
</script></body></html>"""

    SITE.mkdir(parents=True, exist_ok=True)
    out = SITE / "index.html"
    out.write_text(html_text, encoding="utf-8")
    (SITE / "data" / "latest.json").write_text(
        json.dumps(issue, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return out
