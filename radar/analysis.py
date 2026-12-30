"""Rule-based editorial analysis for headline signals.

Every factual claim in the "为什么" line is derived from real issue fields
(score, source count, channel count, new/continuous flags). The other three
lines are reusable editorial playbooks attached to a signal cluster, not
invented metrics or model-generated claims.
"""

from __future__ import annotations

from collections import Counter

# Ordered signal clusters. A headline is a cluster of real items, not a single post.
CLUSTERS = [
    {
        "id": "video-models",
        "title": "视频生成模型集中上新，出现新的可测组合",
        "sub": "值得马上测",
        "category": "AI 创意视频",
        "chip": "新起 · AI 视频生成",
        "words": [
            "sora", "veo", "runway", "kling", "luma", "pika", "hailuo",
            "seedance", "image-to-video", "text-to-video", "video generation",
            "ai video", "generative video", "video model", "higgsfield",
            "synthesia", "avatar", "lip sync",
        ],
        "lead_words": ["sora", "veo", "runway", "kling", "luma", "video", "image-to-video", "text-to-video", "generation", "higgsfield"],
        "how": "先按同一句提示词分别试不同模型，固定运镜与时长，只比较画面稳定性和指令服从度。",
        "next": "挑两条稳定性最好的结果，做一段 5–8 秒的连续镜头测试，记录失败帧。",
        "care": "官方演示通常经过挑选，真实生成仍要留出多次重试与后期修补的时间。",
    },
    {
        "id": "open-workflow",
        "title": "开源视频工作流持续活跃，本地化链路更完整",
        "sub": "有法子，可以学一下",
        "category": "AI 创意视频",
        "chip": "观察 · 开源工作流",
        "words": [
            "comfyui", "swarmui", "diffusion", "controlnet", "lora", "flux",
            "wan", "hunyuan", "stable diffusion", "huggingface", "workflow",
            "node", "open source", "open-source", "local", "self-host",
        ],
        "lead_words": ["comfyui", "swarmui", "diffusion", "workflow", "open", "local", "flux", "lora"],
        "how": "优先看带节点图或仓库说明的条目，先复现最小流程，再逐步替换成自己的素材。",
        "next": "把常做的两步（如抠像 + 补帧）固化成模板，比较本地与云端的时间成本。",
        "care": "开源项目版本迭代快，显存与依赖容易踩坑，动手前先核对发布时间与硬件要求。",
    },
    {
        "id": "creative-film",
        "title": "AI 影像与创意短片形成可参照的视觉样本",
        "sub": "适合做分镜与风格参考",
        "category": "AI 创意视频",
        "chip": "观察 · 影像与 VFX",
        "words": [
            "vfx", "visual effects", "cinematic", "ai film", "short film",
            "animation", "anime", "motion", "blender", "unreal", "ue5",
            "houdini", "shader", "rendering", "3d", "storyboard", "corridor",
        ],
        "lead_words": ["film", "cinematic", "animation", "vfx", "3d", "motion", "corridor", "blender"],
        "how": "把画面拆成构图、光线、运动三层，分别记录可借鉴的做法，而不是整段照搬。",
        "next": "选一支代表视频做一页分镜拆解，再用自己的素材复刻其中一个镜头。",
        "care": "风格参考与成片搬运边界不同，公开渠道发布前要确认素材授权与平台规则。",
    },
    {
        "id": "design-tools",
        "title": "创意软件与流程工具出现新的效率切入点",
        "sub": "可以顺手纳入工作流",
        "category": "设计工具与创作流程",
        "chip": "观察 · 设计工具",
        "words": [
            "figma", "adobe", "photoshop", "illustrator", "after effects",
            "premiere", "vector", "typography", "design system", "ui design",
            "sketch to", "canva", "framer", "editorial", "brand", "design",
        ],
        "lead_words": ["illustrator", "photoshop", "vector", "figma", "design", "sketch", "adobe"],
        "how": "先对照自己现有流程找最耗时的单一环节，只引入能替掉这一步的新工具。",
        "next": "用同一张旧素材做前后对照，确认省下的时间是否抵得上学习成本。",
        "care": "工具演示往往只展示理想素材，实际项目里还要考虑兼容性与导出格式。",
    },
    {
        "id": "social-pulse",
        "title": "海外社媒对 AI 影像的讨论转向具体用法",
        "sub": "适合观察真实反馈",
        "category": "海外社媒",
        "chip": "观察 · 海外社媒",
        "words": [
            "bluesky", "mastodon", "producthunt", "showcase", "demo",
            "tutorial", "release", "launch", "prompt", "tips",
        ],
        "sources": {"bluesky", "mastodon", "producthunt", "huggingface"},
        "lead_words": ["demo", "showcase", "release", "launch", "video", "ai"],
        "how": "按来源分开看官方发布与创作者反馈，优先收集带实拍图或操作细节的帖子。",
        "next": "整理三条高频吐槽点，作为自己做工具评测时的固定检查项。",
        "care": "社媒短帖样本小、情绪强，不能替代多来源交叉验证；X / Instagram 为公开转引。",
    },
]


def _hits(text: str, words: list[str]) -> int:
    low = text.lower()
    return sum(1 for w in words if w in low)


def build_headlines(issue: dict, limit: int = 4) -> list[dict]:
    """Select up to `limit` headline signals from the current issue."""
    items = issue.get("items", [])
    topics = {t["topic"]: t for t in issue.get("topics", [])}
    candidates = []
    for c in CLUSTERS:
        words = c["words"]
        allowed = c.get("sources")
        group = []
        for it in items:
            if allowed and it["source"] not in allowed:
                continue
            text = " ".join([
                it.get("title", ""), it.get("summary", ""),
                it.get("channel", ""), it.get("topic", ""),
            ])
            if _hits(text, words) >= 1:
                group.append(it)
        if not group:
            continue
        visuals = [x for x in group if x.get("embed") and x.get("thumbnail")]
        pictured = visuals + [x for x in group if x.get("thumbnail") and x not in visuals]
        group.sort(key=lambda x: x["score"], reverse=True)
        sources = sorted({x["source_label"] for x in group})
        channels = sorted({x["channel"] for x in visuals if x.get("channel")})
        new_cnt = sum(1 for x in group if x.get("is_new"))
        cont = sum(1 for x in group if x.get("continuous"))
        top_score = group[0]["score"]
        signal_strength = (
            len(visuals) * 3.0 + len(pictured) * 1.5 + len(sources) * 2.0
            + len(channels) * 1.5 + top_score * 0.25 + min(new_cnt, 30) * 0.3
        )
        why_bits = [f"{len(sources)} 个来源、{len(group)} 条相关信号"]
        if visuals:
            ch = "、".join(channels[:2]) + (" 等" if len(channels) > 2 else "")
            why_bits.append(f"{len(visuals)} 条可播放视频来自 {ch}" if channels else f"{len(visuals)} 条可直接播放")
        elif pictured:
            why_bits.append(f"{len(pictured)} 条带公开配图")
        if new_cnt >= 3:
            why_bits.append(f"{new_cnt} 条本期新出现")
        elif cont >= 3:
            why_bits.append(f"{cont} 条连续在榜")
        why_bits.append(f"最高分 {top_score:.0f}")
        topic = topics.get(group[0].get("topic", ""), {})
        if topic.get("tag") in ("升温", "新起"):
            why_bits.append(f"方向标为「{topic['tag']}」")
        why = "，".join(why_bits[:3]) + "；" + "，".join(why_bits[3:]) + "。" if len(why_bits) > 3 else "，".join(why_bits) + "。"
        candidates.append({
            "id": c["id"], "title": c["title"], "sub": c["sub"],
            "chip": c["chip"], "category": c["category"],
            "why": why,
            "how": c["how"], "next": c["next"], "care": c["care"],
            "lead_words": c.get("lead_words", []),
            "group": group, "pictured": pictured, "visuals": visuals,
            "strength": round(signal_strength, 1), "count": len(group),
        })

    # Strongest signals first; among ties prefer clusters that can show a real image.
    candidates.sort(key=lambda h: (h["strength"], bool(h["pictured"])), reverse=True)
    picked = candidates[:limit]
    used_urls: set[str] = set()
    out = []
    for idx, h in enumerate(picked):
        pool = [x for x in h["pictured"] if x["url"] not in used_urls] or h["group"]
        lw = h["lead_words"]
        lead = max(
            pool,
            key=lambda x: (
                bool(x.get("thumbnail")),
                _hits(x.get("title", "").lower(), lw),
                bool(x.get("embed")),
                x["score"],
            ),
        )
        used_urls.add(lead["url"])
        thumbs = [
            x for x in h["pictured"]
            if x["url"] not in used_urls and x["url"] != lead["url"]
        ][:4]
        used_urls.update(x["url"] for x in thumbs)
        grade = "S" if idx == 0 or (idx == 1 and h["strength"] >= picked[0]["strength"] * 0.8) else "A"
        out.append({
            "id": h["id"], "grade": grade, "title": h["title"], "sub": h["sub"],
            "chip": h["chip"], "category": h["category"],
            "why": h["why"], "how": h["how"], "next": h["next"], "care": h["care"],
            "lead": lead, "thumbs": thumbs,
            "strength": h["strength"], "count": h["count"],
        })
    return out


# Mutually exclusive, easy-to-scan categories for the index section.
CATEGORIES = [
    {
        "id": "ai-video", "label": "AI 创意视频",
        "desc": "视频生成模型、AI 短片、动画与 VFX，可就地播放",
        "match": lambda x: x.get("topic") == "AI 创意视频"
        and x["source"] not in {"x_mention", "instagram_mention"},
    },
    {
        "id": "social", "label": "海外社媒",
        "desc": "Bluesky、Mastodon 原帖与 Product Hunt、Hugging Face 动态",
        "match": lambda x: x["source"] in {"bluesky", "mastodon", "producthunt", "huggingface"},
    },
    {
        "id": "dev", "label": "开源与模型",
        "desc": "GitHub Trending、Hacker News 与 AI 模型、智能体项目",
        "match": lambda x: x.get("topic") in {"开发者工具与开源", "AI 模型与智能体"}
        and x["source"] not in {"bluesky", "mastodon", "producthunt", "huggingface"},
    },
    {
        "id": "design", "label": "设计工具",
        "desc": "创意软件、界面设计与创作流程",
        "match": lambda x: x.get("topic") == "设计工具与创作流程"
        and x["source"] not in {"bluesky", "mastodon", "producthunt", "huggingface"},
    },
    {
        "id": "mentions", "label": "X · IG 转引",
        "desc": "公开媒体对 X / Instagram 帖子的报道，非原帖直连",
        "match": lambda x: x["source"] in {"x_mention", "instagram_mention"},
    },
    {
        "id": "industry", "label": "行业观察",
        "desc": "平台动态、版权与社区讨论",
        "match": lambda x: x.get("topic") == "行业与社区观察"
        and x["source"] not in {"bluesky", "mastodon", "producthunt", "huggingface"},
    },
]


def build_categories(items: list[dict]) -> list[dict]:
    """Partition items into clear, non-overlapping categories."""
    used = set()
    result = []
    for c in CATEGORIES:
        group = [x for x in items if id(x) not in used and c["match"](x)]
        used.update(id(x) for x in group)
        group.sort(key=lambda x: (bool(x.get("embed")), bool(x.get("is_new")), x["score"]), reverse=True)
        result.append({
            "id": c["id"], "label": c["label"], "desc": c["desc"],
            "count": len(group), "items": group,
        })
    # Safety net for any item missed by the partition rules.
    leftover = [x for x in items if id(x) not in used]
    if leftover:
        result[0]["items"].extend(leftover)
        result[0]["count"] += len(leftover)
    return result


# Video-topic clusters for the "视频题材" module. Built only from real, playable items.
VIDEO_TOPICS = [
    {
        "name": "AI 角色对决与跨界混剪",
        "desc": "把不同作品的角色放进同一场对决，用熟悉的人物制造悬念与反差，跨平台都有可复用的叙事模板。",
        "words": ["vs", "matchup", "crossover", "anime", "fight", "battle", "luffy", "goku", "naruto", "one piece", "thanos", "marvel", "doraemon"],
    },
    {
        "name": "电影感 AI 短片与场景",
        "desc": "用统一光线、运镜和世界观把单镜头串成短片，适合做分镜拆解与风格参考。",
        "words": ["cinematic", "film", "trailer", "story", "scene", "3d", "animation", "movie", "helicopter", "parthenon", "short"],
    },
    {
        "name": "视频模型发布与效果实测",
        "desc": "新模型与版本的第一时间对比测试，重点看指令服从度、画面稳定性与连续镜头表现。",
        "words": ["sora", "veo", "kling", "runway", "luma", "higgsfield", "seedance", "pika", "demo", "test", "model", "claude", "gpt"],
    },
    {
        "name": "创作工作流与实操教程",
        "desc": "从草图到成片的可复现流程，适合对照自己的制作链路挑一个环节改进。",
        "words": ["comfyui", "tutorial", "workflow", "how to", "masterclass", "prompt", "diffusion", "editing", "illustrator", "photoshop", "vector"],
    },
]


def build_video_topics(issue: dict, limit: int = 4) -> list[dict]:
    """Group playable videos into 2x2-illustrated topic cards using real fields."""
    pool = [x for x in issue.get("items", []) if x.get("embed") and x.get("thumbnail")]
    used: set[str] = set()
    out = []
    for t in VIDEO_TOPICS:
        words = t["words"]
        group = [
            x for x in pool
            if _hits(" ".join([x.get("title", ""), x.get("summary", ""), x.get("channel", "")]).lower(), words) >= 1
        ]
        if len(group) < 2:
            continue
        fresh = [x for x in group if x["url"] not in used]
        if len(fresh) < 2:
            continue
        fresh.sort(key=lambda x: (bool(x.get("is_new")), x["score"]), reverse=True)
        thumbs = fresh[:4]
        used.update(x["url"] for x in thumbs)
        authors = sorted({x["channel"] for x in fresh if x.get("channel")})
        new_cnt = sum(1 for x in fresh if x.get("is_new"))
        lead = max(fresh, key=lambda x: x["score"])
        out.append({
            "name": t["name"], "desc": t["desc"],
            "tag": "新起" if new_cnt >= max(2, len(fresh) * 0.6)
            else ("升温" if len(fresh) >= 20 or len(authors) >= 6 else "持续"),
            "count": len(fresh), "authors": len(authors), "new": new_cnt,
            "top_score": lead["score"], "lead": lead, "items": thumbs,
        })
    out.sort(key=lambda x: (x["count"], x["authors"], x["top_score"]), reverse=True)
    return out[:limit]

