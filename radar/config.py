"""Configuration for Creative Tech Radar (lite edition)."""

SITE_NAME = "信号笔记"
SITE_NAME_EN = "Signal Notes"
SITE_TAGLINE = "一份关于海外 AI、创意工具与视觉技术的持续观察"
SITE_BY = "Shen Qi · Digital Media Art"
SITE_URL = ""  # e.g. https://shenqi.github.io/creative-tech-radar/

TIME_LABEL = "每天 08:00 自动更新（北京时间）"

# Cross-issue tracking: how many past daily issues to look back for de-duplication and streaks.
HISTORY_LOOKBACK = 14      # 14 daily issues = 14 days (matches the hotspot window)
MAX_SNAPSHOTS = 90         # keep 90 daily snapshots

# Free, public sources only. No API key required.
YOUTUBE_CHANNELS = [
    {"id": "UCbfYPyITQ-7l4upoX8nvctg", "name": "Two Minute Papers", "tag": "AI 论文"},
    {"id": "UCbY9xX3_jW5c2fjlZVBI4cg", "name": "TheAIGRID", "tag": "AI 工具"},
    {"id": "UC45T0I4p7A3dI0XvhivafZQ", "name": "Luma", "tag": "AI 视频"},
    {"id": "UCh13OyDSm-Kb8ij3yZArtFg", "name": "Higgsfield AI", "tag": "AI 视频"},
    {"id": "UC7rhrhIbiH7_APXMa9o9v7A", "name": "KREA AI", "tag": "AI 影像"},
    {"id": "UCLxJAA2xXdP7DK1QRHJnZoQ", "name": "Synthesia", "tag": "AI 数字人视频"},
    {"id": "UCldFPBqAVrok5DPUQeSMEqQ", "name": "Midjourney", "tag": "AI 视觉"},
    {"id": "UC9yH2AvG2IxvsWQkQoLqL0g", "name": "ElevenLabs", "tag": "AI 音画"},
    {"id": "UCrhOqMww3ItTHOKxtYM56cg", "name": "Stability AI", "tag": "生成模型"},
    {"id": "UCsBjURrPoezykLs9EqgamOA", "name": "Fireship", "tag": "开发速览"},
    {"id": "UCL0iAkpqV5YaIVG7xkDtS4Q", "name": "Adobe Creative Cloud", "tag": "创意软件"},
    {"id": "UCsn6cjffsvyOZCZxvGoJxGg", "name": "Corridor Digital", "tag": "影像与 VFX"},
]

HN_API = "https://hacker-news.firebaseio.com/v0"
HN_TOP_N = 30            # number of top stories to fetch details for
HN_WORKERS = 8           # parallel requests, polite concurrency

# Keyword search for AI creative video content (free public search endpoints)
VIDEO_SEARCH_QUERIES = [
    "AI video", "video generation", "text-to-video", "image-to-video",
    "generative video", "Sora", "Veo", "Runway", "Kling",
]
HN_SEARCH_QUERIES = ["AI video", "video generation", "text-to-video", "generative video"]
HN_SEARCH_DAYS = 10
HN_SEARCH_PER_QUERY = 8
GITHUB_VIDEO_QUERY = "ai video generation in:name,description created:>{date}"
GITHUB_VIDEO_PER_PAGE = 10

# Quick keyword chips shown on the page for AI creative video retrieval
VIDEO_CHIPS = ["AI video", "video", "Sora", "Veo", "Runway", "Kling", "Luma", "diffusion", "VFX", "3D"]

GITHUB_TRENDING_URL = "https://github.com/trending?since=daily"
GITHUB_MAX_ITEMS = 20

# --- Overseas social platforms (free public endpoints, no API key) ---
BLUESKY_ACCOUNTS = [
    "synthesia.bsky.social",
    "elevenlabs.bsky.social",
    "stabilityai.bsky.social",
]
BLUESKY_PER_ACCOUNT = 8

MASTODON_INSTANCE = "https://mastodon.social"
MASTODON_TAGS = ["AIvideo", "generativeAI", "CreativeCoding", "techart"]
MASTODON_PER_TAG = 10

PRODUCTHUNT_FEED = "https://www.producthunt.com/feed"
PRODUCTHUNT_MAX = 12

HUGGINGFACE_QUERIES = ["video generation", "text-to-video", "image to video"]
HUGGINGFACE_PER_QUERY = 6

# X / Instagram / TikTok / Facebook have no usable key-free post stream.
# Google News RSS surfaces publicly reported citations of posts on these platforms;
# labelled "转引" everywhere. Original-platform view counts are NOT available.
SOCIAL_MENTION_QUERIES = [
    ("x_mention", "X（转引）",
     'site:x.com OR site:twitter.com ("AI video" OR "Sora" OR "Runway" OR "Veo" OR "Kling" OR "AI generated video")'),
    ("instagram_mention", "Instagram（转引）",
     'site:instagram.com ("AI video" OR "AI reel" OR "Higgsfield" OR "Kling" OR "Runway" OR "Sora")'),
    ("tiktok_mention", "TikTok（转引）",
     'site:tiktok.com ("AI video" OR "AI generated" OR "Sora" OR "Kling" OR "AI filter" OR "AI trend")'),
    ("facebook_mention", "Facebook（转引）",
     'site:facebook.com ("AI video" OR "AI generated video" OR "Reels AI" OR "Sora" OR "Kling")'),
]
SOCIAL_MENTION_MAX = 12
# Google News site: matches are loose ("Sora" is also a person's / pet's name).
# Require a strong AI-video phrase and reject obvious off-topic contexts.
SOCIAL_STRONG_AI = [
    "ai video", "ai-generated", "ai generated", "ai reel", "ai filter",
    "ai trend", "openai sora", "sora ai", "sora 2", "sora app", "sora video",
    "sora generated", "veo", "kling", "runway", "higgsfield", "krea",
    "pika", "midjourney", "deepfake", "generative video", "text-to-video",
    "ai animation", "ai film", "vfx", "comfyui", "diffusion", "synthesia",
]
SOCIAL_NOISE_WORDS = [
    "f-16", "fighter jet", "table tennis", "ittf", "world rankings",
    "matsushima", "restaurant", "soulja boy", "vibe coding", "video game",
    "colliding", "aftermath", "kingdom hearts", "gta vi", "wtt", "table tennis",
    "hi pals", "bunny", "haunted mansion", "highest score",
]

# --- Hot creative-video / meme monitoring (free public endpoints) ---
# YouTube search with a time filter returns real view counts and relative upload age.
YT_SEARCH_SP_WEEK = "EgQIAxAB"    # past week
YT_SEARCH_SP_MONTH = "EgQIBBAB"   # past month
YT_SEARCH_PER_QUERY = 20
CHANNEL_CACHE_FILE = "channel_cache.json"
CHANNEL_SUBS_MAX = 80             # max channel pages fetched per issue (cached)

HOT_MEME_CLUSTERS = [
    {
        "id": "pharaoh",
        "name": "法老替疼 / 古埃及寓言",
        "short": "法老",
        "queries": ["pharaoh AI", "替法老疼的人"],
        "keywords": ["pharaoh", "法老", "替法老疼", "pharaoh's pain", "felt pharaoh"],
        "angle": "古埃及壁画视觉 + 痛觉转移设定 + 惨叫被听成配乐的音画错位",
    },
    {
        "id": "thanos",
        "name": "灭霸 / 复联二创",
        "short": "灭霸",
        "queries": ["AI Thanos", "Thanos meme"],
        "keywords": ["thanos", "avengers", "infinity", "灭霸", "响指", "复联"],
        "angle": "经典台词与响指桥段重配，用 AI 换脸/换场景制造反差",
    },
    {
        "id": "harrypotter",
        "name": "哈利波特 / 角色二创",
        "short": "哈利波特",
        "queries": ["AI Harry Potter", "Harry Potter AI parody"],
        "keywords": ["harry potter", "malfoy", "hogwarts", "draco", "哈利波特", "马尔福", "霍格沃茨"],
        "angle": "角色关系改写与平行剧情，AI 生成演员化镜头",
    },
    {
        "id": "aimeme",
        "name": "AI 热梗 / 恶搞短片",
        "short": "AI 热梗",
        "queries": ["AI meme", "AI parody"],
        "keywords": ["meme", "parody", "spoof", "funny", "梗", "二创", "恶搞", "remix"],
        "angle": "热点句式填空 + 卡点节奏 + 一眼可懂的反转",
    },
    {
        "id": "inthistown",
        "name": "扎啤小镇 / In This Town",
        "short": "扎啤小镇",
        "queries": ["in this town AI", "inthistown AI", "in this world roblox AI"],
        "keywords": ["in this town", "inthistown", "inthisworld", "in this world",
                     "扎啤小镇", "在这个小镇上", "huss huss", "larpniverse"],
        "angle": "一句荒诞小镇规则开场 → 人物遭遇 → 升级 → 反转；Roblox 方块人画风，AI 可批量续写",
    },
    {
        "id": "umbrella",
        "name": "雨伞绅士 / 非凡之爱",
        "short": "雨伞绅士",
        "queries": ["No Ordinary Love AI", "antrofrog AI", "雨伞绅士 AI"],
        "keywords": ["no ordinary love", "antrofrog", "雨伞绅士", "非凡之爱",
                     "umbrella gentleman", "george and gina"],
        "angle": "雨中撑伞的浪漫名场面被替换成各种 CP，AI 渲染二创模板",
    },
]

# Named creative templates shared by the video-content classifier and monitoring.
# origin / home_platform are descriptive only; counts are always computed from real items.
CREATIVE_TEMPLATES = [
    {
        "id": "inthistown", "name": "扎啤小镇 / In This Town", "short": "扎啤小镇",
        "origin": "海外 #inthistown / #inthisworld 方块人规则怪谈短剧，2026.11 起全球刷屏",
        "home_platform": "TikTok / YouTube Shorts",
        "keywords": ["in this town", "inthistown", "inthisworld", "in this world",
                     "扎啤小镇", "在这个小镇上", "huss huss", "larpniverse"],
    },
    {
        "id": "pharaoh", "name": "法老替疼 / 古埃及寓言", "short": "替法老疼",
        "origin": "古埃及壁画视觉 + 痛觉转移设定的 AI 寓言短剧",
        "home_platform": "YouTube / B站",
        "keywords": ["pharaoh", "法老", "替法老疼", "pharaoh's pain"],
    },
    {
        "id": "umbrella", "name": "雨伞绅士 / 非凡之爱", "short": "雨伞绅士",
        "origin": "antrofrog《No Ordinary Love》雨中撑伞名场面，被替换成各式 CP 二创",
        "home_platform": "X / B站",
        "keywords": ["no ordinary love", "antrofrog", "雨伞绅士", "非凡之爱",
                     "umbrella gentleman", "george and gina"],
    },
]

# Breakout heuristic: short-window view/follower ratio + absolute floor.
BREAKOUT_WINDOW_DAYS = 14
BREAKOUT_MIN_RATIO = 5.0
BREAKOUT_MIN_VIEWS = 20000
BREAKOUT_SMALL_FOLLOWERS = 100000

# B站 popular feed (auxiliary signal for Chinese-origin memes)
BILI_POPULAR_URL = "https://api.bilibili.com/x/web-interface/popular?ps=30&pn=1"
BILI_FOLLOWER_URL = "https://api.bilibili.com/x/relation/stat?vmid={mid}"
BILI_RELEVANT_WORDS = [
    "ai", "aigc", "可灵", "即梦", "海螺", "sora", "kling", "runway", "veo",
    "生成式", "人工智能", "ai动画", "ai二创", "ai短片", "ai视频", "ai恶搞",
    "ai制作", "ai全民制作人",
]

# Hot-search relevance guard: YouTube keyword search returns loose matches,
# especially for Chinese queries, so require an explicit creative/meme signal.
HOT_CREATE_WORDS = [
    "ai", "a.i.", "meme", "parody", "spoof", "animation", "animated",
    "short film", "fan film", "remix", "edit", "video", "cinematic",
    "二创", "恶搞", "梗", "动画", "寓言", "混剪", "配音", "手书", "翻拍",
]
HOT_NOISE_WORDS = [
    "新聞", "新闻", "心肌梗塞", "猝逝", "急救", "醫警告", "送醫", "政權", "經濟",
    "習近平", "總統", "彩票", "賭場", "teaser", "trailer reaction", "podcast",
    "explain the news", "stock market", "crypto", "taiwan", "votes", "politics",
]

REQUEST_TIMEOUT = 15
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36 (compatible; CreativeTechRadar/1.0)"

# Topic buckets. Ordered by priority; first matching bucket wins.
# Each entry: (label, slug, keywords weighted by specificity)
TOPICS = [
    ("AI 创意视频", "ai-video", [
        "ai video", "video generation", "generative video", "text-to-video",
        "image-to-video", "video model", "ai film", "ai short film", "ai cinema",
        "ai animation", "ai music video", "ai commercial", "ai avatar", "lip sync",
        "storyboard", "motion graphics", "video editing", "video generator",
        "diffusion", "sora", "veo", "runway", "luma", "kling", "pika", "hailuo",
        "seedance", "wan 2", "higgsfield", "krea", "comfyui", "controlnet",
        "lora", "flux", "midjourney", "stable diffusion", "image generation",
        "text-to-image", "vfx", "visual effects", "blender", "unreal", "ue5",
        "houdini", "shader", "rendering", "neural rendering", "gaussian splatting",
        "3d generation", "world model", "cinematic", "deepfake", "animation",
        "motion", "synthesia", "elevenlabs", "dubbing", "video", "render", "3d",
    ]),
    ("设计工具与创作流程", "design-tools", [
        "figma", "adobe", "photoshop", "illustrator", "after effects",
        "premiere", "design system", "ui design", "ux", "typography",
        "creative workflow", "asset", "canva", "framer", "sketch",
        "vector", "portfolio", "design", "font", "editorial", "brand",
        "creative", "sketch to", "impeccable",
    ]),
    ("AI 模型与智能体", "ai-models", [
        "llm", "agent", "model", "openai", "anthropic", "claude", "gemini",
        "gpt", "deepseek", "deepmind", "astra", "transformer", "fine-tune",
        "inference", "multimodal", "open source model", "reasoning", "rag",
        "mcp", "prompt", "chatgpt", "copilot", "neural", "benchmark",
        "skill", "skills", "voxcpm", "speech", "voice", "ocr", "mineru",
    ]),
    ("开发者工具与开源", "dev-tools", [
        "github", "open source", "open-source", "framework", "sdk", "api",
        "rust", "typescript", "python", "browser", "engine", "code",
        "terminal", "database", "self-host", "local", "performance",
        "cursor", "plugin", "plugins", "compiler", "wasm", "crawler",
        "firecrawl", "pdf", "document", "tool", "tools", "extension",
    ]),
    ("行业与社区观察", "industry", [
        "nvidia", "google", "meta", "apple", "microsoft", "startup",
        "funding", "copyright", "regulation", "ai", "artificial intelligence",
        "machine learning", "youtube", "social media", "creator", "subscription",
    ]),
]

# Broad / generic words that alone are weak signal; require higher heat to stay.
GENERIC_WORDS = {"ai", "code", "browser", "web", "github", "compiler", "tool", "tools", "video", "image", "3d", "render", "plugin", "plugins"}

# Noise filters: skip obvious off-topic / spam items before scoring.
EXCLUDE_WORDS = [
    "giveaway", "sponsor", "crypto giveaway", "casino", "betting",
    "porn", "nsfw", "adult video", "gambling",
]

# Minimum relevance score to appear in a topic card.
MIN_RELEVANCE = 12
