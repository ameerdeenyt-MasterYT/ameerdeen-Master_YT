#!/usr/bin/env python3
"""studio.py - make AI shorts from settings and post them on schedule.

Reads settings.json, picks the next idea for your chosen style, asks
WaveSpeedAI to generate a vertical video, saves it to ./queue with its title
and description, then channel.py uploads and schedules it.

Commands:
  preview        Show settings, next idea and the prompt (no API call).
  generate       Make one video and put it in ./queue. --dry-run prints only.
  auto           Make videos until queue has keep_ready waiting, then upload
                 and schedule them. This is what cron runs.
  install-cron   Run "auto" every 30 minutes.
  uninstall-cron Remove that cron job.

Needs WAVESPEED_API_KEY in the environment or in ./.env.
"""

import argparse
import concurrent.futures
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import channel
import free_engine
import soccer_research

ROOT = Path(__file__).resolve().parent
SETTINGS_PATH = ROOT / "settings.json"
STUDIO_STATE_PATH = ROOT / "studio_state.json"
IDEAS_DIR = ROOT / "ideas"
QUEUE_DIR = ROOT / "queue"
LOCK_PATH = ROOT / ".studio.lock"
DAILY_ALERT_STATE_PATH = ROOT / "daily_alert_state.json"
STATE_LOCK = threading.RLock()
MAX_TITLE = 100

API_BASE = "https://api.wavespeed.ai/api/v3"

ROBLOX_IMAGE_PREFIX = "Vertical 9:16 actual Roblox gameplay screenshot"
HUMAN_IMAGE_PREFIX = "Vertical 9:16 photorealistic live-action photo"
ROBLOX_IMAGE_STYLE = (
    "Raw Roblox game screenshot look, classic blocky Roblox avatars with classic yellow heads and simple smiley faces, "
    "colorful classic Roblox clothing, bright blue sky, low-poly Roblox town street with simple brick buildings and green trees, "
    "flat bright Roblox lighting, saturated colors, slightly goofy in-game scene, not cinematic, not realistic, not a movie poster"
)
HUMAN_IMAGE_STYLE = (
    "Photorealistic live-action, real human people with realistic faces and bodies, natural skin, "
    "cinematic lighting, high detail, no Roblox, no blocky body, no cartoon, no anime"
)

STYLES = {
    "roblox_in_this_town": {
        "label": "In this town (Roblox comedy)",
        "category_id": "20",
        "motion_art": "roblox",
        "image_prefix": ROBLOX_IMAGE_PREFIX,
        "voice": "en-US-AndrewMultilingualNeural",
        "edge_rate": "+18%",
        "edge_pitch": "+0Hz",
        "music": "playful",
        "captions": {"size": 44, "chars": 18, "words": 2, "lower": True, "highlight": False},
        "prompt": (
            "Vertical 9:16 raw Roblox gameplay-style comedy short in the viral 'In this town' format. "
            "First-person narrator tells an absurd town rule like 'everybody is bald, except me'. "
            "Classic yellow-head blocky Roblox avatars act out funny gags in a bright Roblox town, "
            "the narrator is treated like royalty, a silly villain arrives with a ray, and the narrator wins with a funny secret. "
            "Bright sky, simple brick buildings, goofy props, actual Roblox screenshot look. No text overlays, no watermarks."
        ),
        "title": "In this town: {short} 😱 #roblox",
        "title_variants": [
            "In this town: {short} 😱 #roblox #shorts",
            "POV: in this town, {short} 😱 #roblox #shorts",
            "You won't believe this town rule: {short} 😱 #roblox #shorts",
        ],
        "description": "In this town, {idea}\n\nMore funny Roblox 'In this town' stories every day! Follow for part 2 🎮\n#roblox #intown #robloxstories #shorts",
        "tags": ["roblox", "in this town", "roblox comedy", "roblox shorts", "roblox stories", "shorts"],
        "image_style": ROBLOX_IMAGE_STYLE,
        "story": [
            {"image": "wide shot of a quiet Roblox town at night, every house dark, fog on the empty street, moody blue lighting, Roblox 3D animation, cinematic",
             "line": "In this town, {idea}"},
            {"image": "Roblox teenager Jake with dark hair in a black hoodie sitting on his bed in a dark bedroom, looking at a glowing clock, moonlight through the window, Roblox 3D animation",
             "line": "But Jake wanted to know why. So one night, he decided to find out for himself."},
            {"image": "Roblox teenager Jake in a black hoodie quietly opening the front door of his house and stepping outside into the dark street, Roblox 3D animation, cinematic lighting",
             "line": "He quietly opened the front door and stepped outside. Just one quick look, he told himself."},
            {"image": "a mysterious dark silhouette figure standing at the end of a foggy Roblox street under a street lamp, Jake in a black hoodie watching from a distance, spooky cinematic, Roblox 3D animation",
             "line": "Then he saw it. A dark figure stood at the end of the street... and slowly said: Jake? Is that you?"},
            {"image": "Roblox teenager Jake in a black hoodie running back inside his house and locking the front door, scared expression, dark hallway, Roblox 3D animation",
             "line": "Jake ran back inside and locked the door. Something was following him."},
            {"image": "a glowing smartphone on a bed in a dark Roblox bedroom with a message notification from Mom, Jake in a black hoodie looking at it, cinematic",
             "line": "Then his phone lit up with a message from Mom: I am upstairs. Do not open the door."},
            {"image": "Roblox teenager Jake in a black hoodie at the bottom of the stairs in a dark house, looking up at the dark staircase, shadows, Roblox 3D animation, spooky",
             "line": "Jake slowly looked toward the staircase. Then... who was standing outside?"},
        ],
    },
    "soccer": {
        "label": "Football debate (real humans)",
        "category_id": "17",
        "motion_art": "human",
        "image_prefix": HUMAN_IMAGE_PREFIX,
        "voice": "en-GB-RyanNeural",
        "edge_rate": "+16%",
        "edge_pitch": "+0Hz",
        "prompt": (
            "Vertical 9:16 realistic AI football debate short in a meme style. Topic: {idea}. "
            "Real human football stars argue in a press room, then play in a packed stadium at night. "
            "Photorealistic live-action, real humans only, no Roblox, no cartoon, excited narrator. "
            "No text overlays, no watermarks."
        ),
        "title": "{Idea} 😱⚽ #soccer #football #shorts",
        "title_variants": [
            "{Idea} 😱⚽ #soccer #football #shorts",
            "{Idea}! ⚽🔥 #soccer #shorts",
            "{Idea} — what a game! ⚽🔥 #soccer #shorts",
            "{Idea} 👀⚽ Who called it? #soccer #shorts",
            "{Idea} 🤯⚽ #soccer #football #shorts",
            "{Idea} in one clip! 🎬⚽ #soccer #shorts",
        ],
        "description": "{idea}\n\nAI football debate shorts every day! Follow @Master_YT so you miss nothing ⚽🔥\n#soccer #football #championsleague #shorts",
        "tags": ["soccer", "football", "football debate", "soccer shorts", "shorts"],
        "image_style": HUMAN_IMAGE_STYLE,
        "story": [
            {"image": "wide shot of a huge modern football stadium at night, packed crowd, bright floodlights, green pitch, real human fans in the stands, photorealistic live-action sports photo",
             "line": "{Idea} Everyone has an opinion."},
            {"image": "Leo, a real human football star, 26 years old, short dark hair, wearing a red jersey, standing in the stadium tunnel before a big match, confident smile, realistic human, photorealistic",
             "line": "Meet Leo. Red jersey. He scores in every big match. He says the answer is easy: him."},
            {"image": "Marco, a real human football star, 29 years old, short blond hair, wearing a blue jersey, arms crossed in the mixed zone of a stadium, realistic human, photorealistic",
             "line": "Then there is Marco. Blue jersey. He says Leo is not even close."},
            {"image": "Leo in the red jersey and Marco in the blue jersey facing each other in a bright press room, microphones on the table, both talking and pointing at each other, realistic humans, photorealistic",
             "line": "Before the Champions League final, they met in the press room. Microphones on. Cameras rolling."},
            {"image": "Marco in the blue jersey pointing at a big screen with football match statistics in a press room, Leo in the red jersey laughing, realistic humans, photorealistic",
             "line": "Marco showed the numbers. Leo just laughed and showed his trophy shelf."},
            {"image": "a real human football coach in a dark suit standing between Leo in the red jersey and Marco in the blue jersey in a press room, holding up a golden football trophy, realistic humans, photorealistic",
             "line": "Then the coach walked in with the trophy and said one thing: settle it on the pitch."},
            {"image": "Leo in the red jersey and Marco in the blue jersey kicking the ball on the pitch during a Champions League style night match in a packed stadium, floodlights, celebration, realistic humans, photorealistic",
             "line": "So on Saturday, only one of them can be right. Who is your pick? Tell us in the comments and follow @Master_YT!"},
        ],
    },
    "trending": {
        "label": "Daily trending topic (real humans)",
        "category_id": "25",
        "motion_art": "human",
        "image_prefix": HUMAN_IMAGE_PREFIX,
        "voice": "en-US-AndrewMultilingualNeural",
        "edge_rate": "+4%",
        "edge_pitch": "+0Hz",
        "captions": {"size": 48, "chars": 42},
        "prompt": (
            "Vertical 9:16 realistic news explainer short about today's trending topic. Topic: {idea}. "
            "A real human news reporter in a TV studio and on the street, real people reading news on phones. "
            "Photorealistic live-action, real humans only, neutral simple facts, no Roblox, no cartoon. "
            "No text overlays, no watermarks."
        ),
        "title": "{short}",
        "title_variants": [
            "{short}",
        ],
        "description": "{idea}\n\nToday's top story, explained simply. Follow for daily trending news! 📰\n#trending #news #shorts",
        "tags": ["trending", "news", "today news", "explained", "shorts"],
        "image_style": HUMAN_IMAGE_STYLE,
        "story": [
            {"image": "Maya, a 33-year-old real human female news reporter with dark hair, wearing a yellow blazer, standing in a modern TV news studio with big screens behind her, realistic human, photorealistic",
             "line": "Everyone is talking about this today: {idea}"},
            {"image": "Maya, a real human female news reporter with dark hair in a yellow blazer, holding a microphone and reporting live on a busy city street, real human people walking past looking at their phones, photorealistic",
             "line": "It is one of the top stories on Google News today, and people everywhere are sharing it."},
            {"image": "a real human man and woman sitting on a couch in a living room watching a news report on a TV, realistic humans, photorealistic",
             "line": "Some people love the news. Others are not so sure."},
            {"image": "close-up of real human hands holding a smartphone showing a news feed, blurred city street behind, realistic human, photorealistic",
             "line": "On social media, the debate is already big."},
            {"image": "Maya, a real human female news reporter with dark hair in a yellow blazer, standing in a busy TV newsroom with other real human reporters working at desks with monitors, photorealistic",
             "line": "Reporters are still checking the facts, so more details may come soon."},
            {"image": "a crowd of real human people talking on a city street in the daytime, one man holding a newspaper, realistic humans, photorealistic",
             "line": "One thing is clear: everyone will be watching what happens next."},
            {"image": "Maya, a real human female news reporter with dark hair in a yellow blazer, smiling at the camera in the TV news studio, realistic human, photorealistic",
             "line": "What do you think about this story? Tell us in the comments, and follow for more daily news."},
        ],
    },
}


STYLES["pc_rig_notes"] = {
    "label": "PC Rig Notes ranking card",
    "category_id": "28",
    "prompt": "Rig Notes GPU ranking card short.",
    "title": "Best GPUs 2026 #shorts",
    "description": "GPU ranking card by Rig Notes.\n#gpu #pcgaming #shorts",
    "tags": ["GPU", "PC gaming", "shorts"],
}

STYLES["pc_reelmaker_edit"] = {
    "label": "Reel Maker PC edit",
    "category_id": "28",
    "prompt": "Reel Maker PC edit short with phonk.",
    "title": "Top 10 PC Tips Edit #shorts",
    "description": "PC edit short made on Reel Maker.\n#pc #pcgaming #shorts",
    "tags": ["PC", "PC gaming", "PC edit", "phonk", "shorts"],
}

# Channel rule: 40 PC videos (24 Reel Maker PC edits + 16 Rig Notes cards)
# and 35 soccer videos per day. Trending topics and In this town are off.
ALLOWED_STYLES = ("pc_rig_notes", "pc_reelmaker_edit", "soccer")


import studio_content

for _style_name, _patch in studio_content.STYLE_PATCH.items():
    if _style_name in STYLES:
        STYLES[_style_name].update(_patch)


class TransientError(channel.ChannelError):
    """Temporary problem (rate limit, server error, network). Safe to poll again."""


# --------------------------------------------------------------------------
# Settings, state, ideas
# --------------------------------------------------------------------------

def load_env():
    """Read KEY=VALUE lines from ./.env into os.environ (without overrides)."""
    path = ROOT / ".env"
    if not path.exists():
        return
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export "):]
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def get_api_key():
    load_env()
    key = os.environ.get("WAVESPEED_API_KEY", "").strip()
    if not key:
        raise channel.ChannelError(
            "Missing WAVESPEED_API_KEY. Get an API key at https://wavespeed.ai/accesskey "
            "and put this line in .env next to settings.json:\n  WAVESPEED_API_KEY=your-key"
        )
    return key


def enforce_safe_free_settings(free_cfg):
    """Use only approved providers and hosts, even if settings ask for others."""
    raw_images = free_cfg.get("image_providers") or list(free_engine.SAFE_IMAGE_PROVIDERS)
    if isinstance(raw_images, str):
        raw_images = [p.strip() for p in raw_images.split(",") if p.strip()]
    images = []
    for name in raw_images:
        if name in free_engine.SAFE_IMAGE_PROVIDERS and name not in images:
            images.append(name)
    free_cfg["image_providers"] = images or list(free_engine.SAFE_IMAGE_PROVIDERS)
    raw_videos = free_cfg.get("video_providers") or list(free_engine.SAFE_VIDEO_PROVIDERS)
    if isinstance(raw_videos, str):
        raw_videos = [p.strip() for p in raw_videos.split(",") if p.strip()]
    videos = []
    for name in raw_videos:
        if name in free_engine.SAFE_VIDEO_PROVIDERS and name not in videos:
            videos.append(name)
    free_cfg["video_providers"] = videos or list(free_engine.SAFE_VIDEO_PROVIDERS)
    # These need unknown public file hosts or community demo sites, so turn them off.
    free_cfg["public_video"] = False
    free_cfg["public_video_spaces"] = []
    free_cfg["use_magichour_video"] = False
    free_cfg["use_zhipu_video"] = False
    return free_cfg


def load_settings():
    if not SETTINGS_PATH.exists():
        raise channel.ChannelError(f"Missing {SETTINGS_PATH.name}.")
    try:
        cfg = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise channel.ChannelError(f"settings.json is not valid JSON: {e}")

    cfg.setdefault("enabled", True)
    cfg.setdefault("engine", "free")
    cfg.setdefault("style", "soccer")
    cfg.setdefault("model", "alibaba/wan-3.0/text-to-video")
    cfg.setdefault("model_options", {})
    cfg.setdefault("keep_ready", 1)
    cfg.setdefault("auto_window_hours", 5)
    cfg.setdefault("batch_horizon_hours", 34)
    cfg.setdefault("batch_max_videos", 9)
    cfg.setdefault("batch_workers", 2)
    cfg.setdefault("repo_size_limit_mb", 1000)
    cfg.setdefault("made_for_kids", False)
    cfg.setdefault("playlist_id", "")
    cfg.setdefault("custom_style", {})
    cfg.setdefault("slot_styles", {})
    free_defaults = {
        "voice": "Daniel",
        "rate": 180,
        "use_ai_script": True,
        "image_gap_seconds": 46,
        "image_width": 720,
        "image_height": 1280,
        "video_width": 1080,
        "video_height": 1920,
        "fps": 30,
        "animate": True,
        "coded_motion": True,
        "pose_variants": 3,
        "reserve_agnes_for_motion": True,
        "montage_pose_scenes": 4,
        "montage_long_extra": True,
        "montage_max_groups": 3,
        "agnes_montage_wait_seconds": 640,
        "montage_total_wait_seconds": 1320,
        "agnes_image_cooldown_seconds": 600,
        "agnes_video_cooldown_seconds": 180,
        "scene_pause_seconds": 0.08,
        "scene_tail_seconds": 0.3,
        "trim_voice_silence": True,
        "hook_caption": True,
        "hook_caption_seconds": 2.0,
        "thumbnail_quality": False,
        "require_all_scenes_motion": False,
        "min_real_video_clips": 0,
        "public_video": False,
        "public_video_timeout_seconds": 240,
        "clip_retry_pause_seconds": 5,
        "animation_workers": 1,
        "animation_max_scenes": 1,
        "animation_max_failures": 2,
        "video_min_seconds": 25,
        "video_max_seconds": 35,
        "public_site_check": False,
        "public_site_probe_seconds": 10,
        "public_video_spaces": [],
        "image_providers": ["agnes", "pollinations", "aihorde"],
        "use_agnes_image": True,
        "agnes_image_model": "agnes-image-2.5-flash",
        "agnes_video_model": "agnes-video-2.5-flash",
        "use_agnes_video": True,
        "use_zhipu_video": False,
        "zhipu_video_model": "cogvideox-flash",
        "use_magichour_video": False,
        "magichour_video_model": "ltx-2.5",
        "video_providers": ["agnes"],
        "video_poll_seconds": 3,
        "video_timeout_seconds": 900,
        "video_create_timeout_seconds": 900,
        "video_create_gap_seconds": 62,
    }
    user_free = cfg.get("free") or {}
    if not isinstance(user_free, dict):
        raise channel.ChannelError("settings.json: free must be an object.")
    free_cfg = dict(free_defaults)
    free_cfg.update(user_free)
    cfg["free"] = enforce_safe_free_settings(free_cfg)

    if cfg["engine"] not in ("free", "wavespeed"):
        raise channel.ChannelError(
            f"settings.json: unknown engine '{cfg['engine']}'. Use 'free' or 'wavespeed'."
        )
    if cfg["style"] not in ALLOWED_STYLES:
        raise channel.ChannelError(
            f"settings.json: style '{cfg['style']}' is off. Only these styles are allowed: "
            f"{', '.join(ALLOWED_STYLES)}"
        )
    if not isinstance(cfg["slot_styles"], dict):
        raise channel.ChannelError("settings.json: slot_styles must be an object like {\"06:00\": \"soccer\"}.")
    for slot_time, slot_style in cfg["slot_styles"].items():
        if slot_style not in ALLOWED_STYLES:
            raise channel.ChannelError(
                f"settings.json: slot_styles {slot_time} has style '{slot_style}'. "
                f"Only these styles are allowed: {', '.join(ALLOWED_STYLES)}"
            )
    if not isinstance(cfg["model_options"], dict):
        raise channel.ChannelError("settings.json: model_options must be an object like {\"duration\": 8}.")
    if not isinstance(cfg["custom_style"], dict):
        raise channel.ChannelError("settings.json: custom_style must be an object.")
    if int(cfg["keep_ready"]) < 0:
        raise channel.ChannelError("settings.json: keep_ready must be 0 or more.")
    if int(cfg["repo_size_limit_mb"]) < 1:
        raise channel.ChannelError("settings.json: repo_size_limit_mb must be 1 or more.")
    return cfg


def load_studio_state():
    if not STUDIO_STATE_PATH.exists():
        return {"used": {}, "generated": []}
    try:
        st = json.loads(STUDIO_STATE_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise channel.ChannelError(f"studio_state.json is damaged: {e}")
    st.setdefault("used", {})
    st.setdefault("generated", [])
    return st


def save_studio_state(st):
    with STATE_LOCK:
        tmp = STUDIO_STATE_PATH.with_name(
            STUDIO_STATE_PATH.name + f".{os.getpid()}.{threading.get_ident()}.tmp"
        )
        tmp.write_text(json.dumps(st, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, STUDIO_STATE_PATH)


def style_for(cfg, style_name=None):
    name = style_name or cfg["style"]
    style = dict(STYLES[name])
    custom = cfg.get("custom_style") or {}
    for key in ("prompt", "title", "description", "tags", "category_id",
                "image_style", "narration", "script_prompt", "scenes", "story", "stories",
                "story_builder", "music_volume", "music_twist_volume"):
        if key in custom:
            style[key] = custom[key]
    if name == "roblox_in_this_town":
        # "In this town" is always Roblox: blocky Roblox avatars in a Roblox
        # town, never real humans or live-action footage.
        style["motion_art"] = "roblox"
        low = " ".join(str(style.get(k) or "") for k in ("image_prefix", "image_style", "no_roblox")).lower()
        if ("no roblox" in low or "photorealistic" in low or "real human" in low
                or "live-action" in low):
            patch = studio_content.STYLE_PATCH.get("roblox_in_this_town") or {}
            for key in ("image_prefix", "image_style", "scene_suffix", "no_roblox"):
                if key in patch:
                    style[key] = patch[key]
    return style


def ideas_path(cfg, style_name):
    custom = cfg.get("ideas_file")
    if custom:
        p = Path(custom)
        return p if p.is_absolute() else (ROOT / p)
    return IDEAS_DIR / f"{style_name}.txt"


def load_ideas(cfg, style_name):
    path = ideas_path(cfg, style_name)
    if not path.exists():
        raise channel.ChannelError(
            f"Missing idea file {path}. Add ideas to it, one per line."
        )
    ideas = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            ideas.append(line)
    if not ideas:
        raise channel.ChannelError(f"Idea file {path} is empty. Add one idea per line.")
    return ideas


def custom_ideas_path(style_name):
    return IDEAS_DIR / f"custom_{style_name}.txt"


def load_custom_ideas(style_name):
    """Prompts the user typed into ideas/custom_<style>.txt, one per line."""
    path = custom_ideas_path(style_name)
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            out.append(line)
    return out


def custom_prompts_left(style_name):
    used_map = load_studio_state().get("used_custom") or {}
    used = set(used_map.get(style_name, [])) if isinstance(used_map, dict) else set()
    return [idea for idea in load_custom_ideas(style_name)
            if idea not in used and not free_engine.contains_sexual_content(idea)
            and not free_engine.contains_ad_content(idea)]


TRENDING_RSS = (
    "https://news.google.com/rss/headlines/section/topic/ENTERTAINMENT?hl=en-US&gl=US&ceid=US:en",
    "https://news.google.com/rss/headlines/section/topic/SPORTS?hl=en-US&gl=US&ceid=US:en",
    "https://news.google.com/rss/headlines/section/topic/TECHNOLOGY?hl=en-US&gl=US&ceid=US:en",
    "https://news.google.com/rss?hl=en-US&gl=US&ceid=US:en",
    "https://news.google.com/rss/headlines/section/topic/WORLD?hl=en-US&gl=US&ceid=US:en",
    "https://news.google.com/rss/headlines/section/topic/NATION?hl=en-US&gl=US&ceid=US:en",
    "https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=en-US&gl=US&ceid=US:en",
    "https://news.google.com/rss/headlines/section/topic/SCIENCE?hl=en-US&gl=US&ceid=US:en",
)
TRENDING_CACHE_PATH = ROOT / "trending_cache.json"
TRENDING_AUTO_PATH = IDEAS_DIR / "auto_trending.txt"


UNSAFE_TOPIC_WORDS = (
    "murder", "shooting", "shoot", "shot ", "killed", "kills", "killing", "killer", "dead", "dies", "died",
    "death", "rape", "assault", "attack", "stabbing", "abuse", "suicide", "war ",
    "missile", "bomb", "crash", "hostage", "kidnap", "terror", "massacre",
    "nudity", "nude", "naked", "sex", "sexual", "sexy", "porn", "nsfw", "erotic",
    "lingerie", "bikini", "topless", "onlyfans", "stripper", "seduce", "sensual",
    "intimate", "sentenced", "sentencing", "prison", "jail", "arrest", "homicide",
)


def _is_unsafe_text(text):
    """True for sex, nudity or violent crime topics. Such videos are never made."""
    if free_engine.contains_unsafe_content(text):
        return True
    low = str(text or "").lower()
    return any(w in low for w in UNSAFE_TOPIC_WORDS)


# Trending news is limited to normal, safe topics only (tech, games, movies,
# music, sports, science, business). Weird, scary, sexual or political topics
# are blocked before a video can be made.
TRENDING_CLEAN_WORDS = (
    "ai", "openai", "chatgpt", "gemini", "chatbot", "apple", "iphone", "ipad", "ios", "mac",
    "macbook", "android", "samsung", "google", "microsoft", "windows", "pc", "pcs", "laptop",
    "laptops", "computer", "computers", "gpu", "nvidia", "amd", "intel", "chip", "chips", "robot",
    "robots", "app", "apps", "software", "update", "updates", "browser", "chrome", "wifi", "internet",
    "tech", "technology", "game", "games", "gaming", "playstation", "xbox", "nintendo", "steam",
    "minecraft", "fortnite", "roblox", "movie", "movies", "film", "films", "box office", "trailer",
    "trailers", "netflix", "disney", "marvel", "avengers", "actor", "actors", "actress", "actresses",
    "singer", "singers", "album", "albums", "song", "songs", "concert", "concerts", "music", "band",
    "bands", "tour", "tv", "series", "show", "shows", "season", "episode", "episodes", "streaming",
    "oscar", "oscars", "grammy", "grammys", "anime", "book", "books", "author", "snl", "box",
    "football", "soccer", "nfl", "nba", "mlb", "nhl", "basketball", "baseball", "tennis", "golf",
    "cricket", "boxing", "ufc", "f1", "formula 1", "olympic", "olympics", "premier league",
    "champions league", "la liga", "world cup", "match", "matches", "team", "teams", "player",
    "players", "coach", "score", "scores", "playoff", "playoffs", "transfer", "league", "stadium",
    "nasa", "space", "spacex", "planet", "planets", "moon", "mars", "telescope", "rocket", "rockets",
    "satellite", "satellites", "science", "scientist", "scientists", "study", "studies", "research",
    "discovery", "fossil", "dinosaur", "dinosaurs", "animal", "animals", "ocean", "climate", "weather",
    "health", "medical", "vaccine", "brain", "stock", "stocks", "market", "markets", "economy",
    "inflation", "price", "prices", "company", "earnings", "sales", "business", "billion", "million",
    "crypto", "bitcoin", "bank", "job", "jobs", "shopping", "deal", "deals", "sale", "tesla", "car",
    "cars", "electric vehicle", "travel", "airline", "airlines", "flight", "food", "recipe", "holiday",
    "christmas", "gift", "gifts", "home", "garden", "museum", "train", "building", "city",
    "phone", "phones", "smartphone", "smartphones", "tablet", "tablets", "camera", "cameras",
    "screen", "screens", "coffee", "cooking", "chef", "chefs", "recipes", "award", "awards",
    "winner", "winners", "prize", "prizes", "festival", "festivals", "toy", "toys", "sleep",
    "bus", "buses", "bike", "bikes", "scooter", "scooters", "smartwatch", "smartwatches",
    "star", "stars", "galaxy", "nebula", "expansion", "trailer", "flights",
)
TRENDING_WEIRD_WORDS = (
    "weird", "bizarre", "creepy", "disturbing", "shocking", "horrifying", "gory", "gore", "graphic",
    "violent", "violence", "riot", "riots", "protest", "protests", "blast", "explosion", "shooting",
    "gun", "guns", "rifle", "weapon", "weapons", "military", "troops", "missile", "missiles",
    "trump", "biden", "vance", "harris", "senate", "congress", "white house", "supreme court",
    "election", "president", "minister", "government", "netanyahu", "hezbollah", "hamas", "israel",
    "gaza", "iran", "ukraine", "russia", "putin", "zelensky", "nato", "spy", "spies", "sanctions",
    "tariff", "tariffs", "politics", "political", "policy", "bill", "vote", "votes",
    "police", "crime", "criminal", "court", "trial", "judge", "judge", "lawsuit", "sued", "sues",
    "arrest", "arrested", "jail", "prison", "sentence", "sentenced", "guilty", "plea", "probe",
    "investigation", "investigating", "raid", "seized", "smuggling", "fraud", "scam", "scams", "hack",
    "hacked", "hacker", "hackers", "breach", "dead", "dies", "died", "death", "killed", "killing",
    "murder", "body", "bodies", "missing", "rescue", "injured", "hurt", "hospital", "cancer",
    "disease", "outbreak", "drug", "drugs", "overdose", "fentanyl", "cocaine", "marijuana", "weed",
    "vape", "smoking", "alcohol", "drunk", "dui", "gambling", "casino", "betting", "odds", "parlay",
    "feud", "drama", "scandal", "controversy", "beef", "slam", "slams", "attack", "attacks", "rant",
    "rants", "apology", "accused", "alleged", "allegations", "affair", "cheating", "divorce", "breakup",
    "dating", "girlfriend", "boyfriend", "wife", "husband", "pregnant", "sex", "sexual", "sexy",
    "nude", "naked", "nudity", "porn", "nsfw", "erotic", "lingerie", "bikini", "onlyfans", "stripper",
    "sect", "cult", "ghost", "haunted", "exorcism", "suicide", "self-harm", "abuse", "assault",
    "gross", "vulgar", "obscene", "lewd", "indecent", "explicit", "suggestive", "revealing",
    "seductive", "sensual", "intimate", "orgasm", "sextape", "sex tape", "hookup", "tinder",
    "grindr", "polyamorous", "polygamy", "swinger", "swingers", "orgy", "threesome", "mistress",
    "nudes", "flashing", "streaker", "wardrobe malfunction", "kink", "kinky", "fetish", "bdsm",
    "hentai", "camgirl", "escort", "prostitute", "underwear", "panties", "bra", "breasts", "boobs",
    "scary", "horror", "alien", "aliens", "ufo", "ufos", "conspiracy", "ritual", "rituals",
    "demon", "demons", "satanic", "possessed", "paranormal", "cursed", "haunting", "mysterious",
    "unrest", "clashes", "clash", "drone", "drones", "airstrike", "ceasefire", "militant",
    "militants", "insurgent", "insurgents", "coup", "embassy", "struck", "coalition", "strike",
    "ad", "ads", "advert", "adverts", "advertising", "advertisement", "advertisements",
    "sponsor", "sponsors", "sponsored", "sponsorship", "promo", "promos", "promotion",
    "promotional", "affiliate", "affiliates", "coupon", "coupons", "giveaway", "giveaways",
    "brand deal", "brand deals", "paid partnership", "product placement", "buy now", "shop now",
    "clickbait", "spam", "infomercial",
    "kid who is alone", "under the floor", "no plants", "nobody remembers", "cannot remember",
    "one drawer", "one extra person", "school trip photo", "calls my name", "without their shadows",
    "always warm",
)
_TRENDING_CLEAN_RE = re.compile(
    r"\b(?:" + "|".join(re.escape(w) for w in TRENDING_CLEAN_WORDS) + r")\b", re.I
)
_TRENDING_WEIRD_RE = re.compile(
    r"\b(?:" + "|".join(re.escape(w) for w in TRENDING_WEIRD_WORDS) + r")\b", re.I
)


def is_clean_trending_topic(text):
    """True only for normal, safe trending topics. Blocks weird, scary, sexual
    or political topics. Trending videos use only topics that pass this check.
    PC topics are blocked here too: every PC video is a Rig Notes ranking card."""
    line = " ".join(str(text or "").split())
    if not line or _is_unsafe_text(line):
        return False
    if not _TRENDING_CLEAN_RE.search(line):
        return False
    if _TRENDING_WEIRD_RE.search(line):
        return False
    if _is_pc_topic(line):
        return False
    return True


def curated_trending_topics():
    """Hand-picked clean trending topics only. Live news headlines are never used
    for videos, so no strange, sexual or scary story can become a trending video."""
    path = IDEAS_DIR / "trending.txt"
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    out = []
    for line in lines:
        text = line.strip()
        if text and not text.startswith("#") and is_clean_trending_topic(text):
            out.append(text)
    return out


def _topic_key(text):
    return "".join(ch for ch in str(text).lower() if ch.isalnum())


def soccer_fixture_key(text):
    """Key for the two clubs in a soccer story, in any order.
    Same fixture with a new title, score, score order or vs/va spelling gets
    the same key. Uses the shared channel matcher, including the fallback for
    club names that are not in the club list yet."""
    return channel.soccer_fixture_key(text)


def _is_pc_topic(text):
    """True for PC tip or PC fix topics."""
    low = str(text or "").lower()
    return bool(re.search(
        r"\b(pcs?|windows|laptops?|desktops?|keyboards?|monitors?|gpus?|graphics cards?|"
        r"wifi|wi-fi|task manager|blue screen|drivers?|updates?|"
        r"ssds?|ram|cpus?|motherboards?|bios|file explorer|overheating|fps|gaming pcs?|startup|hard drives?|"
        r"gpu benchmarks?|gpu ranking|gpu tier list)\b",
        low,
    ))


SOCCER_TREND_WORDS = (
    "soccer", "premier league", "champions league", "europa league", "conference league",
    "la liga", "serie a", "bundesliga", "ligue 1", "coppa italia", "copa del rey",
    "carabao cup", "fa cup", "world cup", "ballon d'or", "fc barcelona", "real madrid",
    "manchester united", "man utd", "manchester city", "man city", "liverpool", "arsenal",
    "chelsea", "tottenham", "spurs", "bayern munich", "paris saint-germain", "psg",
    "inter milan", "ac milan", "juventus", "napoli", "football transfer",
)


def _looks_like_soccer_topic(title):
    """True for soccer match or transfer stories, so Trending stays different from Soccer."""
    low = str(title or "").lower()
    if any(w in low for w in SOCCER_TREND_WORDS):
        return True
    try:
        return bool(_extract_soccer_topic(title))
    except Exception:
        return False


def _other_used_topic_keys(st, style_name):
    """Topic keys already used by other styles, so no style repeats another style's topic."""
    keys = set()
    for name, vals in (st.get("used") or {}).items():
        if name == style_name:
            continue
        for t in vals or []:
            k = _topic_key(t)
            if k:
                keys.add(k)
    for vals in (st.get("used_custom") or {}).values():
        for t in vals or []:
            k = _topic_key(t)
            if k:
                keys.add(k)
    return keys


def _least_recent_topic(candidates, used_list):
    """Pick the topic used longest ago, so a repeated cycle does not repeat the same topic first."""
    if not candidates:
        return None
    last = {}
    for i, item in enumerate(used_list or []):
        k = _topic_key(item)
        if k:
            last[k] = i
    return min(candidates, key=lambda c: last.get(_topic_key(c), -1))


def load_auto_trending_topics():
    """Popular topics found automatically by earlier runs."""
    if not TRENDING_AUTO_PATH.exists():
        return []
    out = []
    try:
        lines = TRENDING_AUTO_PATH.read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    for line in lines:
        line = line.strip()
        if line and not line.startswith("#"):
            out.append(line)
    return out


def save_auto_trending_topics(topics, limit=250):
    """Keep new popular topics in ideas/auto_trending.txt for video variety."""
    existing = load_auto_trending_topics()
    old_keys = {_topic_key(t) for t in existing}
    merged = []
    seen = set()
    for raw in list(topics or []) + existing:
        text = " ".join(str(raw or "").split())
        if not text:
            continue
        if len(text) < 25 or len(text) > 110:
            continue
        if not is_clean_trending_topic(text):
            continue
        if _looks_like_soccer_topic(text):
            continue
        key = _topic_key(text)
        if not key or key in seen:
            continue
        seen.add(key)
        merged.append(text)
        if len(merged) >= limit:
            break
    added = sum(1 for t in merged if _topic_key(t) not in old_keys)
    if added or not TRENDING_AUTO_PATH.exists():
        lines = [
            "# Auto-found popular topics from Google News (newest first).",
            "# These are added to trending videos automatically.",
        ]
        lines.extend(merged)
        try:
            TRENDING_AUTO_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
        except OSError:
            pass
    return added


def fetch_trending_topics(limit=40, timeout=25):
    """Fetch today's top story headlines from Google News RSS (free, no key).
    Reads several sections and mixes them, so the list has famous people,
    sports, tech and world news. Skips heavy or violent stories."""
    import xml.etree.ElementTree as ET
    feeds = []
    for url in TRENDING_RSS:
        if not free_engine.is_trusted_url(url, ("news.google.com",)):
            channel.log("Safety mode: skipped a news feed URL outside the approved host.")
            continue
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 mychannel/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = resp.read()
        except (urllib.error.URLError, OSError, TimeoutError) as e:
            channel.log(f"Trending news fetch failed: {e}")
            continue
        try:
            root = ET.fromstring(data)
        except Exception:
            continue
        titles = []
        for item in root.iter("item"):
            title = " ".join((item.findtext("title") or "").split())
            if " - " in title:
                title = title.rsplit(" - ", 1)[0].strip()
            if not is_clean_trending_topic(title):
                continue
            if _looks_like_soccer_topic(title):
                continue
            if len(title) < 25 or len(title) > 110:
                continue
            titles.append(title)
        feeds.append(titles)
    topics = []
    seen = set()
    idx = 0
    while len(topics) < limit and any(idx < len(f) for f in feeds):
        for f in feeds:
            if idx < len(f):
                title = f[idx]
                key = _topic_key(title)
                if key and key not in seen:
                    seen.add(key)
                    topics.append(title)
                    if len(topics) >= limit:
                        break
        idx += 1
    return topics


def trending_topics(cfg, used=None):
    """Today's trending topics. Fetches fresh Google News lists during the day
    and night, saves new popular topics to ideas/auto_trending.txt, and keeps
    the list fresh so trending videos have variety."""
    now = datetime.now().astimezone()
    today = now.strftime("%Y-%m-%d")
    cache = {}
    if TRENDING_CACHE_PATH.exists():
        try:
            cache = json.loads(TRENDING_CACHE_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            cache = {}
    have = cache.get("topics") if isinstance(cache, dict) else None
    if not isinstance(have, list) or cache.get("date") != today:
        have = []
    have = [str(t).strip() for t in have if str(t).strip()]
    used_keys = set(_topic_key(t) for t in (used or []))
    unused = [t for t in have if _topic_key(t) not in used_keys]
    refresh_hours = float((cfg or {}).get("trending_refresh_hours", 4) or 4)
    stale = False
    if len(have) < 8 or len(unused) < 10:
        stale = True
    fetched_at = cache.get("fetched_at") if isinstance(cache, dict) else None
    if not stale and fetched_at:
        try:
            when = datetime.fromisoformat(str(fetched_at))
            if when.tzinfo is None:
                when = when.replace(tzinfo=now.tzinfo)
            if (now - when.astimezone(now.tzinfo)).total_seconds() / 3600.0 >= refresh_hours:
                stale = True
        except ValueError:
            stale = True
    if not stale and not fetched_at:
        stale = True
    if stale:
        fresh = fetch_trending_topics(limit=40)
        if fresh:
            merged = []
            seen = set()
            for t in list(fresh) + have:
                k = _topic_key(t)
                if k and k not in seen:
                    seen.add(k)
                    merged.append(t)
            cache = {
                "date": today,
                "fetched_at": now.isoformat(timespec="seconds"),
                "topics": merged[:80],
            }
            try:
                TRENDING_CACHE_PATH.write_text(
                    json.dumps(cache, indent=2, ensure_ascii=False), encoding="utf-8"
                )
            except OSError:
                pass
            added = save_auto_trending_topics(fresh)
            channel.log(
                f"Trending news list refreshed: {len(merged[:80])} headlines ready; "
                f"{added} new topic(s) added to ideas/auto_trending.txt"
            )
    topics = cache.get("topics") if isinstance(cache, dict) else []
    return [str(t) for t in (topics or [])
            if str(t).strip() and not _looks_like_soccer_topic(t) and is_clean_trending_topic(t)]


SOCCER_NEWS_RSS = (
    "https://www.theguardian.com/football/rss",
    "https://feeds.bbci.co.uk/sport/football/rss.xml",
    "https://www.espn.com/espn/rss/soccer/news",
    "https://www.skysports.com/rss/11095",
)
SOCCER_CLUB_MAP = tuple(
    (club["name"], idx, club["aliases"])
    for idx, club in enumerate(studio_content.SOCCER_CLUBS)
)
SOCCER_SKIP_WORDS = (
    "women", "women's", "uwcl", "wcl", "lyonnes", "yohannes", "u21", "u19", "u17", "u20", "u23",
    "youth", "academy", "reserves", "girls", "friendly", "friendlies", "preview", "how to watch",
    "live stream", "live blog", "odds", "prediction", "picks", "betting", "tickets", "gossip",
    "transfer", "stadium", "owner", "appoint", "sack", "injury", "award", "grades", "rankings",
    "power rankings", "report card", "talking points", "takeaways", "what we learned", "things we learned",
    "highlights", "podcast", "interview", "quiz", "crossword", "fantasy", "world cup", "afcon", "fifa",
    "uefa", "ballon", "puskas", "golden boot", "charity", "horse racing", "leaked", "mascot", "sprinkler",
    "can beat", "could beat", "will beat", "would beat", "to beat", "mindset", "holding", "not surprised",
    "issues", "says", "said", "claims", "admits", "wants", "target", "ahead", "career goals", "reaches",
    "reaction", "ratings", "verdict", "analysis", "opinion", "column", "exclusive", "interview", "quiz",
    "tips", "best bets", "parlay", "spread", "moneyline", "favorites", "underdogs", "expert", "simulation",
    "projection", "ranking", "report card", "confirmed", "lineup", "line-up", "starting xi", "squad",
    "fitness", "suspension", "red card", "referee", "controversy", "apology", "statement", "fine",
    "charge", "investigation", "trial", "court", "police", "arrest", "jail", "prison", "death", "dies",
    "hospital", "health", "cancer", "surgery", "illness", "injured", "out for", "ruled out", "doubt",
    "doubtful", "return", "returns", "debut", "farewell", "retire", "retirement", "contract", "extension",
    "sign", "signs", "signed", "signing", "loan", "fee", "bid", "offer", "move", "moves", "exit",
    "leave", "leaves", "join", "joins", "appoint", "appointed", "sack", "sacked", "fire", "fired",
    "dismiss", "dismissed", "manager", "coach", "head coach", "boss", "owner", "takeover", "sale", "sold",
    "buy", "buys", "plan", "plans", "build", "capacity", "ticket", "tickets", "price", "prices", "tv",
    "broadcast", "streaming", "channel", "kick-off", "kickoff", "date", "fixture", "fixtures", "schedule",
    "calendar", "draw made", "qualify", "qualification", "qualified",
    "europe", "european", "relegation", "promotion", "race", "standings", "points", "goal difference",
    "form", "stats", "statistics", "record", "records", "history", "award", "awards", "prize", "trophy",
    "semis", "semi-final", "semifinal", "quarter-final", "quarterfinal", "last 16", "last 32",
    "group", "group stage", "league phase", "play-off", "playoff", "play-offs", "playoffs", "barrage",
    "replay", "extra time", "penalties", "shootout", "aggregate", "first leg", "second leg",
    "return leg", "matchday", "gameweek", "weekend", "boxing day", "festive", "christmas", "new year",
    "january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
    "november", "december", "today", "tonight", "yesterday", "tomorrow", "sunday", "monday", "tuesday",
    "wednesday", "thursday", "friday", "saturday", "latest", "breaking", "update", "updates", "claim",
    "rumour", "rumor", "deadline", "summer", "winter", "pre-season", "preseason", "tour", "tournament",
    "euro", "euros", "copa", "asian cup", "gold cup", "nations league", "olympic", "olympics", "ladies",
    "girls", "b team", "under-21", "under-19", "under-17", "under-20", "under-23", "concacaf", "conmebol",
    "afc", "caf", "ofc", "club world cup", "intercontinental", "super cup", "community shield", "shield",
    "foundation", "campaign", "initiative", "ceremony", "ballon d'or", "golden glove",
    "player of the month", "manager of the month", "team of the year", "team of the week", "takeaways",
    "things we learned", "what we learned", "match report", "as it happened", "live updates", "team news",
    "first", "last", "back",
)
SOCCER_BAD_OPPONENT_WORDS = (
    "league", "cup", "final", "semi", "title", "table", "europe", "playoff", "play-off", "award",
    "trophy", "season", "window", "stadium", "manager", "coach", "contract", "transfer", "injury", "news",
    "report", "gossip", "prediction", "odds", "stream", "tv", "tickets", "fixture", "world cup", "afcon",
    "fifa", "uefa", "women", "youth", "academy", "reserves", "grades", "rankings", "ratings", "highlights",
    "video", "watch", "preview", "live", "draw", "qualify", "relegation", "promotion", "appoint", "sack",
)
_SOCCER_NEWS_CACHE = {"key": "", "items": []}


def _extract_soccer_topic(title):
    """Turn a real football match headline into an accurate match idea.
    Returns (idea, club_index, result) or None. Only real match results pass."""
    text = " ".join(str(title).split())
    low = text.lower()
    if any(w in low for w in SOCCER_SKIP_WORDS):
        return None
    clubs = studio_content._soccer_find_clubs(text)
    if not clubs:
        return None
    team_a = clubs[0][2]
    team_b = clubs[1][2] if len(clubs) > 1 else ""
    tail = text[clubs[0][1]:]
    vm = studio_content.SOCCER_VERB_RE.search(tail)
    verb = vm.group(1).lower() if vm else ""
    score = ""
    sm = re.search(r"(?<!\d)(\d{1,2})\s*[-–—]\s*(\d{1,2})(?!\d)", text)
    if sm and int(sm.group(1)) <= 9 and int(sm.group(2)) <= 9:
        score = f"{int(sm.group(1))}-{int(sm.group(2))}"
    after_verb = tail[vm.end():].strip().lower() if vm else ""
    if not team_b:
        if not vm:
            return None
        rest = tail[vm.end():].strip(" :,-–—")
        rest = re.split(r"\s+(?:to|in|as|after|and|at|with|on|for|from|into|vs\.?|against)\s+|[,;:.–—]", rest, maxsplit=1)[0]
        rest = re.sub(r"^\d{1,2}\s*[-–—]\s*\d{1,2}\s*", "", rest)
        rest = re.sub(r"^(?:the\s+)", "", rest, flags=re.I).strip(" '\"")
        lead_bad = ("at ", "by ", "in ", "on ", "to ", "from ", "as ", "with ", "for ", "and ", "but ",
                    "or ", "is ", "it ", "the ", "a ", "an ", "vs ", "against ", "after ", "before ",
                    "over ", "under ", "into ", "out ", "off ", "up ", "down ")
        if (not rest or len(rest.split()) > 4 or re.search(r"[0-9?]", rest)
                or rest.lower().startswith(lead_bad)
                or any(w in rest.lower() for w in SOCCER_BAD_OPPONENT_WORDS)):
            return None
        team_b = rest
    if not team_b or team_b.lower() == team_a.lower():
        return None
    loss_words = ("lose", "loses", "lost", "beaten by", "fall to", "falls to", "fell to", "slip to",
                  "slips to", "slipped to", "defeated by", "stunned by", "upset by", "downed by")
    draw_words = ("draw", "draws", "drew", "held", "hold", "holds")
    winner = loser = ""
    defeat_by = verb in ("defeat", "defeats") and after_verb.startswith(("by ", "at ", "against "))
    if defeat_by or verb in loss_words or any(w in verb for w in ("lose", "beaten", "fall", "slip", "defeated", "stunned", "upset", "downed")):
        winner, loser = team_b, team_a
    elif verb in draw_words or any(w in verb for w in ("draw", "drew", "held", "hold")):
        winner = loser = ""
    elif verb:
        winner, loser = team_a, team_b
    elif score:
        a, b = map(int, score.split("-"))
        if a > b:
            winner, loser = team_a, team_b
        elif b > a:
            winner, loser = team_b, team_a
    else:
        return None
    if score:
        a, b = map(int, score.split("-"))
        if winner and loser:
            if a == b:
                score = ""
            elif winner == team_b:
                score = f"{b}-{a}"
            else:
                score = f"{a}-{b}"
        elif not winner and a != b:
            winner, loser = (team_a, team_b) if a > b else (team_b, team_a)
            score = f"{max(a, b)}-{min(a, b)}"
    comp = ""
    for name, aliases in studio_content.SOCCER_COMPETITIONS:
        if any(a in low for a in aliases):
            comp = name
            break
    if winner:
        idea = f"{winner} beat {loser}" + (f" {score}" if score else "") + (f" in the {comp}" if comp else "")
    else:
        idea = f"{team_a} draw {team_b}" + (f" {score}" if score else "") + (f" in the {comp}" if comp else "")
    result = "draw" if not winner else ("win" if winner == team_a else "loss")
    idx = next((i for i, c in enumerate(studio_content.SOCCER_CLUBS) if c["name"] == team_a), 0)
    return idea, idx, result


def fetch_soccer_topics(limit=400, timeout=30):
    """Recent finished football matches verified by FotMob (no RSS guesswork)."""
    return soccer_research.recent_match_topics(limit=limit, timeout=timeout)


def soccer_news_topics():
    now = datetime.now().astimezone()
    key = now.strftime("%Y-%m-%d-") + str(now.hour // 4)
    if _SOCCER_NEWS_CACHE.get("key") != key:
        _SOCCER_NEWS_CACHE["items"] = fetch_soccer_topics(limit=400)
        _SOCCER_NEWS_CACHE["key"] = key
    return list(_SOCCER_NEWS_CACHE["items"])


def _soccer_match_rank(idea):
    """0 = two big clubs, 1 = one big club, 2 = small clubs only."""
    try:
        parsed = studio_content.parse_soccer_match(str(idea or ""))
    except Exception:
        return 2
    kind = (parsed or {}).get("match_type")
    if kind == "big_big":
        return 0
    if kind == "big_small":
        return 1
    return 2


class NoSoccerMatch(channel.ChannelError):
    """No top-5 league or UEFA match is free for a new soccer video now."""


_REMOTE_CHANNEL_CACHE = {"at": 0.0, "fixtures": set(), "clubs": set(),
                         "scheduled": {}, "scheduled_videos": [],
                         "upload_times": {}}
REMOTE_CHANNEL_TTL_SECONDS = 20 * 60


def _pending_soccer_window_keys(scheduled=None):
    """Soccer fixtures and clubs of videos waiting in queue/. They will post
    soon, so a new soccer video must not repeat their fixture or clubs."""
    fixtures, clubs = set(), set()
    try:
        scheduled = scheduled or {}
        for path in channel.scan_queue():
            if path.name in scheduled:
                continue
            meta_path = path.with_name(path.name + ".json")
            if not meta_path.exists():
                continue
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if str(meta.get("style") or "") != "soccer":
                continue
            text = str(meta.get("idea") or meta.get("title") or "")
            if not text:
                continue
            fx = soccer_fixture_key(text)
            if fx:
                fixtures.add(fx)
            clubs.update(channel.soccer_title_club_keys(text))
    except Exception:
        pass
    return fixtures, clubs


def _remote_channel_data():
    """Return (fixtures, clubs, scheduled, scheduled_videos, upload_times)
    from the channel. `fixtures` and `clubs` are recent soccer keys;
    `scheduled` maps scheduled publish minutes to titles, including videos not
    saved in state.json (for example the fixed manual batch);
    `scheduled_videos` lists those videos with their video ids; `upload_times`
    maps every channel video id to its upload or publish time (None when the
    channel read failed). One channel scan is cached for this process."""
    now = time.time()
    if now - _REMOTE_CHANNEL_CACHE["at"] < REMOTE_CHANNEL_TTL_SECONDS:
        return (set(_REMOTE_CHANNEL_CACHE["fixtures"]),
                set(_REMOTE_CHANNEL_CACHE["clubs"]),
                dict(_REMOTE_CHANNEL_CACHE["scheduled"]),
                list(_REMOTE_CHANNEL_CACHE["scheduled_videos"]),
                dict(_REMOTE_CHANNEL_CACHE["upload_times"])
                if _REMOTE_CHANNEL_CACHE["upload_times"] is not None else None)
    fixtures, clubs, scheduled, scheduled_videos, upload_times = set(), set(), {}, [], None
    try:
        token = channel.access_token()
        scan = channel.channel_scan(token)
        fixtures = set(scan.get("fixtures") or ())
        clubs = set(scan.get("clubs") or ())
        scheduled = {k: list(v) for k, v in (scan.get("scheduled") or {}).items()}
        scheduled_videos = list(scan.get("scheduled_videos") or [])
        upload_times = dict(scan.get("upload_times") or {})
    except Exception as e:
        channel.log(f"Channel schedule check skipped: {e}")
        fixtures, clubs, scheduled, scheduled_videos, upload_times = set(), set(), {}, [], None
    _REMOTE_CHANNEL_CACHE.update({"at": now, "fixtures": fixtures,
                                  "clubs": clubs, "scheduled": scheduled,
                                  "scheduled_videos": scheduled_videos,
                                  "upload_times": upload_times})
    return (set(fixtures), set(clubs), dict(scheduled),
            list(scheduled_videos),
            dict(upload_times) if upload_times is not None else None)


def _remote_soccer_window_keys():
    """Soccer fixtures and clubs of real recent channel videos (public,
    private and scheduled). Other videos on the channel count too, so the
    upload duplicate check does not block a new soccer video later."""
    fixtures, clubs, _scheduled, _details, _uploads = _remote_channel_data()
    return fixtures, clubs


def channel_scheduled_details():
    """Videos scheduled on the channel with their ids and publish times.
    This includes videos scheduled outside the bot, for example the fixed
    manual batch, so the 24h and 48h view tracking can follow them."""
    _fixtures, _clubs, _scheduled, details, _uploads = _remote_channel_data()
    return list(details)


def channel_uploaded_times():
    """Upload or publish time of every video on the channel
    ({video_id: time}), including videos uploaded outside the bot. Returns
    None when the channel read failed, so the upload cap falls back to
    state.json."""
    _fixtures, _clubs, _scheduled, _details, upload_times = _remote_channel_data()
    return dict(upload_times) if upload_times is not None else None


def channel_scheduled_videos():
    """Scheduled publish minutes on the channel, mapped to their titles.
    This includes videos scheduled outside the bot, for example the fixed
    manual batch. Returns {UTC minute datetime: [titles]}."""
    _fixtures, _clubs, scheduled, _details, _uploads = _remote_channel_data()
    out = {}
    for minute, titles in scheduled.items():
        try:
            key = minute.astimezone(timezone.utc).replace(second=0, microsecond=0)
        except Exception:
            continue
        out.setdefault(key, []).extend(str(t) for t in titles)
    return out


def _soccer_window_keys():
    """Fixtures and clubs used by real videos in the soccer duplicate window.

    Real videos only: the saved schedule, soccer videos waiting in queue/ and
    recent channel videos. studio_state.json also holds old deleted and planned
    videos, so it is not used here."""
    try:
        scheduled = channel.load_state().get("scheduled") or {}
    except Exception:
        scheduled = {}
    used_fixtures = channel.recent_soccer_fixture_keys(scheduled, None)
    used_clubs = channel.recent_soccer_club_keys(scheduled, None)
    pending_fixtures, pending_clubs = _pending_soccer_window_keys(scheduled)
    remote_fixtures, remote_clubs = _remote_soccer_window_keys()
    used_fixtures |= pending_fixtures | remote_fixtures
    used_clubs |= pending_clubs | remote_clubs
    return used_fixtures, used_clubs


def next_idea(cfg, style_name, exclude=None, prefer=None):
    """Return (idea, new_cycle, source). Your prompts in ideas/custom_<style>.txt go
    first, one per video. For 'trending', today's top Google News headline is used
    next. For 'soccer', today's real match result is used next. Each style also
    avoids topics already used by the other styles, and old topics return only
    after all fresh topics are gone. `exclude` holds topic keys already picked
    by other videos being made at the same time."""
    excluded = set(exclude or [])
    left = [x for x in custom_prompts_left(style_name)
            if _topic_key(x) not in excluded and not free_engine.contains_sexual_content(x)
            and not free_engine.contains_ad_content(x)
            and not (style_name == "roblox_in_this_town" and _TRENDING_WEIRD_RE.search(x))
            and (style_name != "trending" or is_clean_trending_topic(x))]
    if left:
        return left[0], False, "custom"
    st = load_studio_state()
    used_list = list(st["used"].get(style_name, []))
    used_set = set(used_list)
    other_keys = _other_used_topic_keys(st, style_name) | excluded

    def cross_ok(topic):
        return _topic_key(topic) not in other_keys

    if style_name == "soccer":
        topics = soccer_news_topics()
        if not topics:
            raise NoSoccerMatch(
                "FotMob has no recent finished top-5 league or UEFA match right now."
            )
        # Never make two videos for the same two teams or the same club in the
        # recent window (channel.SOCCER_FIXTURE_WINDOW_DAYS, 5 days). An older
        # fixture or club can return after the window. The window uses real
        # videos only: the saved schedule, videos waiting in queue/ and recent
        # videos on the channel. studio_state.json also holds old deleted and
        # planned videos, so it must not block new soccer picks.
        used_fixtures, used_clubs = _soccer_window_keys()

        def club_ok(idea):
            clubs = channel.soccer_title_club_keys(idea)
            return not (clubs & used_clubs) and not (clubs & excluded)

        def fixture_ok(idea):
            fx = soccer_fixture_key(idea)
            return (not fx or fx not in used_fixtures) and club_ok(idea)

        def batch_ok(idea):
            fx = soccer_fixture_key(idea)
            return (not fx or fx not in excluded) and club_ok(idea)

        fresh = [idea for idea, _club, _result in topics
                 if idea not in used_set and cross_ok(idea) and fixture_ok(idea)]
        cands = [idea for idea, _club, _result in topics
                 if cross_ok(idea) and fixture_ok(idea)]
        # When every recent fixture already has a video inside the window, cycle
        # through the least recently used matches so soccer videos keep posting.
        # A club inside the 5-day window is still blocked.
        cycle = [idea for idea, _club, _result in topics
                 if cross_ok(idea) and batch_ok(idea)]
        if not cands:
            cands = cycle

        def with_preference(items):
            # Evening slots ask for big-club matches first. Other slots ask for
            # small-league matches first. Both fall back to what is left.
            if prefer == "big":
                out = [x for x in items if _soccer_match_rank(x) < 2]
                out.sort(key=_soccer_match_rank)
                return out or items
            if prefer == "small":
                out = [x for x in items if _soccer_match_rank(x) == 2]
                return out or items
            return items

        fresh = with_preference(fresh)
        cands = with_preference(cands)
        if fresh:
            return fresh[0], False, "soccer_news"
        if not cands:
            raise NoSoccerMatch("No unused top-5 league or UEFA match is free right now.")
        pick = _least_recent_topic(cands, used_list) or cands[0]
        return pick, True, "soccer_news"

    if style_name == "trending":
        combined = [t for t in curated_trending_topics() if _topic_key(t) not in excluded]
        fresh = [t for t in combined if t not in used_set and cross_ok(t)]
        if fresh:
            return fresh[0], False, "trending"
        cands = [t for t in combined if cross_ok(t)]
        if not cands:
            raise channel.ChannelError("No unused clean trending topics are left for this batch.")
        pick = _least_recent_topic(cands, used_list) or cands[0]
        return pick, True, "trending"

    ideas = [x for x in load_ideas(cfg, style_name)
             if not free_engine.contains_sexual_content(x) and not free_engine.contains_ad_content(x)
             and not (style_name == "roblox_in_this_town" and _TRENDING_WEIRD_RE.search(x))]
    fresh = [idea for idea in ideas if idea not in used_set and cross_ok(idea)]
    if fresh:
        return fresh[0], False, "auto"
    cands = [idea for idea in ideas if cross_ok(idea)]
    if not cands:
        raise channel.ChannelError(f"No unused {style_name} ideas are left for this batch.")
    pick = _least_recent_topic(cands, used_list) or cands[0]
    return pick, True, "auto"


def short_title(idea):
    return idea.strip().rstrip(".")


def _trim_title_part(text, budget):
    """Keep the full title and hashtags; shorten only the idea part at a word break."""
    text = " ".join(str(text or "").split())
    if budget <= 0:
        return ""
    if len(text) <= budget:
        return text
    cut = text[: max(1, budget - 1)]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(" .,!?:;-") + "…"


def build_post(cfg, style, idea, variant=0):
    short = short_title(idea)
    idea_upper = idea[:1].upper() + idea[1:]
    try:
        prompt = style["prompt"].format(idea=idea, short=short, Idea=idea_upper)
        templates = style.get("title_variants") or [style["title"]]
        if isinstance(templates, str):
            templates = [templates]
        templates = [str(t) for t in templates if str(t).strip()] or [style["title"]]
        seed = sum(ord(ch) for ch in str(idea)) + abs(int(variant or 0))
        template = templates[seed % len(templates)]
        vals = {"idea": idea, "short": short, "Idea": idea_upper}
        title = template.format(**vals)
        if len(title) > MAX_TITLE:
            used = [k for k in ("idea", "short", "Idea") if "{" + k + "}" in template]
            fixed = template
            for k in used:
                fixed = fixed.replace("{" + k + "}", "")
            budget = MAX_TITLE - len(fixed)
            if used and budget > 0:
                per = budget // len(used)
                vals = dict(vals)
                for k in used:
                    vals[k] = _trim_title_part(vals[k], per)
                title = template.format(**vals)
        description = style["description"].format(idea=idea, short=short, Idea=idea_upper)
    except (KeyError, ValueError, IndexError) as e:
        raise channel.ChannelError(f"settings.json custom_style has a bad placeholder: {e}")
    title = title.replace("<", "").replace(">", "").strip()
    title = re.sub(r"…[!?.,;:]+\s*", "… ", title).strip()
    if len(title) > MAX_TITLE:
        title = title[: MAX_TITLE - 1].rstrip() + "…"
    tags = style.get("tags", [])
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(",") if t.strip()]
    return prompt, title, description, [str(t) for t in tags]


# --------------------------------------------------------------------------
# WaveSpeedAI API
# --------------------------------------------------------------------------

def _extract_msg(text):
    try:
        data = json.loads(text)
        if isinstance(data, dict):
            err = data.get("error") or data.get("message") or data
            if isinstance(err, dict):
                return err.get("message") or json.dumps(err)
            return str(err)
    except Exception:
        pass
    return text or "unknown error"


def _ws_call(req):
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            body = resp.read().decode("utf-8", "replace")
            return json.loads(body)
    except urllib.error.HTTPError as e:
        text = e.read().decode("utf-8", "replace")
        msg = _extract_msg(text)
        cls = TransientError if e.code in (429, 500, 502, 503, 504) else channel.ChannelError
        raise cls(f"WaveSpeedAI error (HTTP {e.code}): {msg}")
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise TransientError(f"Network error: {e}")
    except json.JSONDecodeError:
        raise channel.ChannelError("WaveSpeedAI returned an unexpected response.")


def _auth_headers(api_key, json_body=True):
    headers = {"Authorization": f"Bearer {api_key}"}
    if json_body:
        headers["Content-Type"] = "application/json"
    return headers


def submit_task(api_key, model, payload):
    url = f"{API_BASE}/{model}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=_auth_headers(api_key),
        method="POST",
    )
    try:
        resp = _ws_call(req)
    except TransientError as e:
        raise channel.ChannelError(
            f"{e}. The task may already exist. Check wavespeed.ai history before running again."
        )
    task = resp.get("data") if isinstance(resp, dict) and "data" in resp else resp
    if not isinstance(task, dict) or not task.get("id"):
        raise channel.ChannelError("WaveSpeedAI did not return a task id.")
    return task["id"]


def wait_task(api_key, task_id, timeout=1500):
    """Poll until done and return the output URL."""
    url = f"{API_BASE}/predictions/{urllib.parse.quote(task_id)}/result"
    deadline = time.time() + timeout
    delay = 2
    while True:
        if time.time() > deadline:
            raise channel.ChannelError(
                f"Timed out waiting for task {task_id}. Check wavespeed.ai history."
            )
        try:
            resp = _ws_call(urllib.request.Request(url, headers=_auth_headers(api_key, False)))
            task = resp.get("data") if isinstance(resp, dict) and "data" in resp else resp
            status = task.get("status")
            if status == "completed":
                outputs = task.get("outputs") or []
                if not outputs:
                    raise channel.ChannelError(f"Task {task_id} completed but returned no video.")
                out = outputs[0]
                if isinstance(out, dict):
                    out = out.get("url") or out.get("video") or out.get("video_url")
                if not out:
                    raise channel.ChannelError(f"Task {task_id} returned no video URL.")
                return out
            if status in ("failed", "cancelled", "timeout", "deleted"):
                raise channel.ChannelError(
                    f"Generation {status}: {task.get('error') or 'no details'}"
                )
        except TransientError:
            pass  # temporary: keep polling
        time.sleep(delay)
        delay = min(delay + 2, 8)


def download_file(url, dest):
    url = free_engine.require_trusted_url(url, "generated video")
    part = dest.with_name(dest.name + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": "mychannel/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=300) as resp, open(part, "wb") as f:
            shutil.copyfileobj(resp, f, 1024 * 1024)
    except (urllib.error.URLError, OSError, TimeoutError) as e:
        try:
            part.unlink()
        except OSError:
            pass
        raise channel.ChannelError(f"Could not download the generated video: {e}")
    os.replace(part, dest)


# --------------------------------------------------------------------------
# Generate
# --------------------------------------------------------------------------

def queue_file_name(style_name):
    base = f"{style_name}-{datetime.now().strftime('%Y%m%d-%H%M%S-%f')}"
    name = base
    n = 2
    while (QUEUE_DIR / f"{name}.mp4").exists():
        name = f"{base}-{n}"
        n += 1
    return f"{name}.mp4"


SOCCER_LEAGUE_KEYS = (
    (1, ("real madrid", "mbappe", "bellingham")),
    (0, ("manchester city", "man city", "haaland", "foden")),
    (2, ("inter", "lautaro", "barella")),
    (3, ("bayern", "kane", "musiala")),
    (4, ("psg", "paris", "dembele", "barcola")),
)


def _soccer_is_win(idea):
    low = f" {str(idea).lower()} "
    return not any(w in low for w in (
        " lose ", " loses ", " lost ", " beaten by ", " fall to ", " falls to ",
        " slip to ", " slips to ", " held ", " draw ", " draws ",
    ))


def _story_variant(cfg, style_name, slot, idea):
    """Pick a story template. Every slot of a style in the day gets its own
    template position, and the order rotates from day to day."""
    if style_name == "roblox_in_this_town":
        day = slot.timetuple().tm_yday if slot is not None else 0
        hour = slot.hour if slot is not None else 0
        return (sum(ord(c) for c in str(idea)) + day + hour) % 30
    slot_styles = cfg.get("slot_styles") or {}
    same = sorted(t for t, s in slot_styles.items() if s == style_name)
    if slot is not None:
        key = slot.strftime("%H:%M")
        day = slot.timetuple().tm_yday
        if key in same:
            return same.index(key) + day
        return slot.hour + day
    return sum(ord(c) for c in idea)


def _soccer_skit_title(research, variant=0):
    """Soccer title with the checked teams and score.

    Skit variants (the first 11 formats) lead with a funny football skit hook
    like a viral football comedy short. Recap variants (the last 3 formats:
    goals, tactics, verdict) use match recap wording. Returns '' when the
    facts are not enough, so the caller keeps the normal title.
    """
    if not isinstance(research, dict):
        return ""
    home = str(research.get("home_club") or "").strip()
    away = str(research.get("away_club") or "").strip()
    hs, as_ = research.get("home_score"), research.get("away_score")
    if not (home and away and isinstance(hs, int) and isinstance(as_, int)):
        return ""
    comp = str(research.get("competition") or "").strip()
    draw = hs == as_
    if draw:
        line = f"{home} {hs}-{as_} {away}"
        variants = (
            f"POV: {line} and both locker rooms lose it 😂⚽ #soccer #shorts",
            f"{line} but the coaches cannot stop arguing 😂⚽ #soccer #shorts",
            f"Wait for the pizza box! {line} 😂🍕⚽ #soccer #shorts",
            f"Who deserved it? {line} 🤔⚽ #soccer #shorts",
            f"Locker room chaos! {line} 😂⚽ #soccer #shorts",
            f"Press room chaos! {line} 😂🎤⚽ #soccer #shorts",
            f"VAR room chaos! {line} 😂📺⚽ #soccer #shorts",
            f"The fan chat went CRAZY! {line} 😂⚽ #soccer #shorts",
            f"Who takes it home? {line} 🏆🤔⚽ #soccer #shorts",
        )
    else:
        if as_ > hs:
            winner, loser = away, home
        else:
            winner, loser = home, away
        score = f"{max(hs, as_)}-{min(hs, as_)}"
        line = f"{winner} {score} {loser}"
        variants = (
            f"POV: {line} and the locker room goes CRAZY 😂⚽ #soccer #shorts",
            f"{line} but the coach lost the tactics board 😂⚽ #soccer #shorts",
            f"The {winner} coach after beating {loser} 😂⚽ #soccer #shorts",
            f"Nobody expected {line}! 😱⚽ #soccer #shorts",
            f"Locker room chaos! {line} 😂⚽ #soccer #shorts",
            f"Press room chaos! {line} 😂🎤⚽ #soccer #shorts",
            f"VAR room chaos! {line} 😂📺⚽ #soccer #shorts",
            f"Wait for the pizza party! {line} 😂🍕⚽ #soccer #shorts",
            f"Who takes it home? {line} 🏆🤔⚽ #soccer #shorts",
        )
    v = abs(int(variant or 0))
    skits = len(studio_content.SOCCER_SKIT_HOOKS)
    recaps = len(studio_content.SOCCER_RECAP_HOOKS)
    kind = (v % (skits + recaps)) - skits if recaps else -1
    if kind == 0:
        variants = (
            f"Match recap! {line} ⚽📋 #soccer #shorts",
            f"Full-time recap! {line} ⚽📋 #soccer #shorts",
            f"{line} — match recap! ⚽🔥 #soccer #shorts",
        )
    elif kind == 1:
        variants = (
            f"Tactics recap! {line} ⚽🧠 #soccer #shorts",
            f"{line} — tactics recap! ⚽📋 #soccer #shorts",
            f"How this game was won! {line} ⚽🧠 #soccer #shorts",
        )
    elif kind == 2:
        variants = (
            f"Match verdict! {line} ⚽🗣 #soccer #shorts",
            f"{line} — fan verdict! ⚽🗣 #soccer #shorts",
            f"Recap and verdict! {line} ⚽📋 #soccer #shorts",
        )
    elif comp:
        variants = variants + (
            f"{comp} chaos! {line} 😂⚽ #soccer #shorts",
        )
    title = variants[v % len(variants)]
    if len(title) > 100:
        title = f"Match recap! {line} ⚽📋 #soccer #shorts" if kind >= 0 else f"Soccer skit chaos! {line} 😂⚽ #soccer #shorts"
    return title if len(title) <= 100 else ""


def _log_soccer_research(research):
    if not isinstance(research, dict):
        return
    channel.log(
        f"FotMob verified {research.get('idea')} "
        f"(match {research.get('match_id')}, {research.get('date')}, "
        f"source: {research.get('url')})"
    )
    for field in ("goal_sentence", "pom_sentence", "stats_sentence"):
        if research.get(field):
            channel.log(f"FotMob research: {research[field]}")
    ctx = research.get("context") or {}
    if ctx.get("summary"):
        channel.log(f"Match cross-check: {ctx['summary']}")


def generate_one(cfg, style_name=None, dry_run=False, images_dir=None, slot=None,
                 idea_override=None, source_override=None):
    """Generate one video, save it to queue with metadata, update state.

    images_dir: optional folder with scene1.jpg ... sceneN.jpg pictures to use
    instead of the free web picture service (free engine only).
    slot: optional datetime this video is planned for (used by channel.py to
    upload it to the right posting slot).
    idea_override/source_override: topic already picked by the batch planner,
    so parallel videos never repeat the same topic.
    """
    apply_low_views_quality_tuning(cfg)
    name = style_name or cfg["style"]
    if name not in ALLOWED_STYLES:
        raise channel.ChannelError(
            f"Style '{name}' is off. Only PC Rig Notes cards and soccer videos are allowed."
        )
    if name == "pc_rig_notes":
        if dry_run:
            print("Style: pc_rig_notes (PC Rig Notes ranking card)")
            print("Idea:  GPU ranking card from Tom's Hardware 2026 numbers")
            return None
        import rig_notes
        path = rig_notes.queue_for_slot(slot=slot)
        slot_text = slot.isoformat(timespec="seconds") if slot else ""
        channel.log(f"Made PC Rig Notes video for slot {slot_text or 'next free'}: {path.name}")
        return path
    style = style_for(cfg, name)
    if idea_override is not None:
        idea = str(idea_override)
        source = source_override or "auto"
        new_cycle = False
    else:
        idea, new_cycle, source = next_idea(cfg, name)
    research = None
    if name == "soccer":
        research = soccer_research.research_idea(idea)
        if not research:
            raise channel.ChannelError(
                f"FotMob could not verify a recent finished match for '{idea}'. "
                "No soccer video was made."
            )
        idea = research.get("idea") or idea
        style = dict(style)
        style["research"] = research
        _log_soccer_research(research)
    if free_engine.contains_sexual_content(idea):
        raise channel.ChannelError("Blocked unsafe topic: sexual or nudity content is not allowed.")
    if free_engine.contains_ad_content(idea):
        raise channel.ChannelError("Blocked ad topic: advertisements and sponsored content are not allowed.")
    if name == "roblox_in_this_town" and _TRENDING_WEIRD_RE.search(idea):
        raise channel.ChannelError("Blocked weird Roblox topic: only normal, clean topics are allowed.")
    if name == "trending" and not is_clean_trending_topic(idea):
        raise channel.ChannelError("Blocked weird trending topic: only clean topics are allowed.")
    # Different posting slots pick different story templates, hooks and title styles.
    story_variant = _story_variant(cfg, name, slot, idea)
    prompt, title, description, tags = build_post(cfg, style, idea, variant=story_variant)
    if name == "soccer" and research:
        star_title = _soccer_skit_title(research, story_variant)
        if star_title:
            title = star_title
    if free_engine.contains_sexual_content(title) or free_engine.contains_sexual_content(description):
        raise channel.ChannelError("Blocked unsafe post: sexual or nudity content is not allowed.")
    if free_engine.contains_ad_content(title) or free_engine.contains_ad_content(description):
        raise channel.ChannelError("Blocked ad post: advertisements and sponsored content are not allowed.")

    payload = {"prompt": prompt}
    payload.update(cfg["model_options"])
    engine = cfg["engine"]

    if dry_run:
        print(f"Style: {name} ({style['label']})")
        print(f"Engine: {engine}")
        if engine == "free":
            print("       (free AI pictures + Mac voice + ffmpeg, no API key)")
        else:
            print(f"Model: {cfg['model']}")
        source_label = {
            "custom": "your prompt",
            "trending": "today trending topic",
            "soccer_news": "FotMob verified match",
        }.get(source, "built-in")
        print(f"Idea:  {idea}  ({source_label}" + (", new cycle" if new_cycle else "") + ")")
        if research:
            print(f"FotMob: {research.get('idea')}  ({research.get('url')})")
            if research.get("goal_sentence"):
                print(f"Goals:  {research['goal_sentence']}")
            if research.get("pom_sentence"):
                print(f"POTM:   {research['pom_sentence']}")
            if research.get("stats_sentence"):
                print(f"Stats:  {research['stats_sentence']}")
            ctx = research.get("context") or {}
            if ctx.get("summary"):
                print(f"Check:  {ctx['summary']}")
        print(f"Title: {title}")
        if engine == "free":
            lines, note = free_engine.planned_script(cfg, style, idea)
            print(f"Voice: {cfg['free']['voice']}   Scenes: {len(lines)} pictures")
            print(f"Narration ({note}):\n  " + " ".join(lines))
        else:
            print("Prompt:\n  " + prompt)
            print("Request body:\n  " + json.dumps(payload, ensure_ascii=False))
        return None

    QUEUE_DIR.mkdir(exist_ok=True)
    fname = queue_file_name(name)
    dest = QUEUE_DIR / fname

    if engine == "free":
        if images_dir and dry_run:
            print(f"Pictures: {images_dir}")
        channel.log(f"Making free {name} video: {idea}")
        info = free_engine.create_video(cfg, name, style, idea, dest, images_dir=images_dir,
                                        story_variant=story_variant)
        task_id = ""
        channel.log(f"Rendered {fname} ({info['scenes']} scenes, {info['duration']}s, "
                    f"{info.get('animated', 0)} animated clip(s), "
                    f"{info.get('moving_scenes', 0)} moving scene(s))")
    else:
        api_key = get_api_key()
        channel.log(f"Generating {name} video with {cfg['model']}: {idea}")
        task_id = submit_task(api_key, cfg["model"], payload)
        channel.log(f"Task {task_id} submitted. Waiting for the video...")
        video_url = wait_task(api_key, task_id)
        download_file(video_url, dest)

    meta = {
        "title": title,
        "description": description,
        "tags": tags,
        "category_id": str(style.get("category_id", "22")),
        "made_for_kids": bool(cfg["made_for_kids"]),
        "idea": idea,
        "style": name,
        "slot": slot.isoformat(timespec="seconds") if slot else "",
        "follow_handle": "@Master_YT",
        "motion_version": 3,
        "quality_mode": bool(cfg.get("quality_mode") or cfg.get("free", {}).get("quality_mode")),
    }
    if research:
        meta["research"] = research
    if engine == "free" and info.get("thumbnail"):
        meta["thumbnail"] = info["thumbnail"]
    if cfg.get("playlist_id"):
        meta["playlist_id"] = cfg["playlist_id"]
    dest.with_name(dest.name + ".json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    with STATE_LOCK:
        st = load_studio_state()
        if source == "custom":
            uc = st.get("used_custom")
            if not isinstance(uc, dict):
                uc = {}
            used_custom = uc.setdefault(name, [])
            if idea in used_custom:
                used_custom.remove(idea)
            used_custom.append(idea)
            st["used_custom"] = uc
        else:
            used = st["used"].setdefault(name, [])
            if idea in used:
                used.remove(idea)
            used.append(idea)
            del used[:-500]
            if name == "soccer":
                now_day = datetime.now().astimezone().date()
                old_day = now_day - timedelta(days=60)
                fx = soccer_fixture_key(idea)
                if fx:
                    fixtures = st.get("soccer_fixtures")
                    if not isinstance(fixtures, dict):
                        fixtures = {}
                    fixtures[fx] = now_day.isoformat()
                    for key in list(fixtures):
                        try:
                            if datetime.fromisoformat(str(fixtures[key])).date() < old_day:
                                del fixtures[key]
                        except ValueError:
                            del fixtures[key]
                    st["soccer_fixtures"] = fixtures
                clubs_used = st.get("soccer_clubs")
                if not isinstance(clubs_used, dict):
                    clubs_used = {}
                for club_key in channel.soccer_title_club_keys(idea):
                    clubs_used[club_key] = now_day.isoformat()
                for key in list(clubs_used):
                    try:
                        if datetime.fromisoformat(str(clubs_used[key])).date() < old_day:
                            del clubs_used[key]
                    except ValueError:
                        del clubs_used[key]
                st["soccer_clubs"] = clubs_used
        st["generated"].append({
            "file": fname,
            "style": name,
            "idea": idea,
            "model": cfg["model"],
            "task_id": task_id,
            "created_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        })
        save_studio_state(st)
    channel.log(f"Saved {fname} ({title})")
    return dest


def pending_count():
    state = channel.load_state()
    return len([p for p in channel.scan_queue() if p.name not in state["scheduled"]])


def uploads_last_24h():
    """Count all uploads on the channel in the last 24 hours: bot uploads in
    state.json plus every other channel upload (for example the manual batch).
    Falls back to state.json only when the channel read fails."""
    try:
        return channel.uploads_last_24h(channel_uploads=channel_uploaded_times())
    except channel.ChannelError:
        return 0


def capture_daily_analytics(force=False):
    """Save one analytics snapshot per day for the latest 100 videos."""
    if not force and not channel.analytics_due_today():
        return None
    snapshot = channel.save_analytics_snapshot(channel.fetch_youtube_analytics())
    channel.log(
        f"Daily analytics saved for {snapshot['date']}: "
        f"{snapshot.get('videos_posted_today', 0)} video(s) posted today; "
        f"latest 100 videos have {snapshot['latest_100_views']} views "
        f"(average {snapshot['latest_100_avg_views']}), "
        f"{snapshot['latest_100_public']} public, {snapshot['latest_100_scheduled']} scheduled."
    )
    return snapshot


def apply_low_views_quality_tuning(cfg):
    """When latest 100 views are low or lower than the day before, make the
    next videos higher quality: real scene motion, stronger thumbnails and
    longer, larger hooks. This runs automatically on every generation."""
    if cfg.get("_quality_tuning_checked"):
        return bool(cfg.get("quality_mode"))
    cfg["_quality_tuning_checked"] = True
    free_cfg = cfg.get("free")
    if not isinstance(free_cfg, dict):
        return False
    snapshots = [
        s for s in channel.load_analytics_history().get("snapshots", [])
        if isinstance(s, dict)
    ]
    if not snapshots:
        return False
    latest = snapshots[-1]
    try:
        avg = float(latest.get("latest_100_avg_views") or 0)
    except (TypeError, ValueError):
        avg = 0.0
    prev_avg = None
    latest_date = str(latest.get("date") or "")[:10]
    try:
        latest_day = datetime.strptime(latest_date, "%Y-%m-%d").date()
        want_day = latest_day - timedelta(days=1)
        for snap in reversed(snapshots[:-1]):
            if str(snap.get("date") or "")[:10] == want_day.isoformat():
                try:
                    prev_avg = float(snap.get("latest_100_avg_views") or 0)
                except (TypeError, ValueError):
                    prev_avg = None
                break
    except ValueError:
        prev_avg = None
    try:
        target = float(cfg.get("views_target_avg", 30) or 30)
    except (TypeError, ValueError):
        target = 30.0
    low = avg < target
    dropped = prev_avg is not None and avg < prev_avg
    if not (low or dropped):
        return False

    def _int(key, default):
        try:
            return int(free_cfg.get(key, default) or default)
        except (TypeError, ValueError):
            return default

    def _num(key, default):
        try:
            return float(free_cfg.get(key, default) or default)
        except (TypeError, ValueError):
            return float(default)

    cfg["quality_mode"] = True
    free_cfg["quality_mode"] = True
    free_cfg["motion_quality"] = True
    free_cfg["require_all_scenes_motion"] = True
    free_cfg["thumbnail_quality"] = True
    free_cfg["hook_caption"] = True
    # Use up to 3 real video clips per video; pose cycles cover the other scenes.
    free_cfg["animation_max_scenes"] = max(2, min(3, _int("animation_max_scenes", 3)))
    free_cfg["animation_max_failures"] = max(4, _int("animation_max_failures", 2))
    free_cfg["animation_workers"] = min(4, max(3, _int("animation_workers", 2)))
    # Keep the rare Agnes image slot for character motion: one 2x2 montage
    # edit gives real action poses to 4 scenes at once.
    free_cfg["reserve_agnes_for_motion"] = True
    free_cfg["montage_pose_scenes"] = 4
    free_cfg["montage_long_extra"] = True
    free_cfg["montage_max_groups"] = max(3, _int("montage_max_groups", 3))
    # Cap the wait for the shared Agnes motion slot. The old floors (640 s per
    # montage and 1320 s per video) made a batch run for hours.
    free_cfg["agnes_montage_wait_seconds"] = min(240.0, max(60.0, _num("agnes_montage_wait_seconds", 180)))
    free_cfg["montage_total_wait_seconds"] = min(600.0, max(120.0, _num("montage_total_wait_seconds", 300)))
    free_cfg["pose_variants"] = 2
    free_cfg["min_real_video_clips"] = 0
    try:
        hook_secs = float(free_cfg.get("hook_caption_seconds", 2.0) or 2.0)
    except (TypeError, ValueError):
        hook_secs = 2.0
    free_cfg["hook_caption_seconds"] = max(3.0, hook_secs)
    channel.log(
        f"Analytics quality boost: latest 100 avg views {avg:.1f} "
        f"(target {target:.0f}, previous day "
        f"{prev_avg if prev_avg is not None else 'none'}). "
        "Next videos require real motion, a stronger thumbnail and a longer hook."
    )
    return True


def tuned_slot_styles(cfg):
    """When latest 100 views are low, use more of the best style and a
    slightly longer hook caption for the next videos. All styles stay in use."""
    apply_low_views_quality_tuning(cfg)
    slot_styles = dict(cfg.get("slot_styles") or {})
    if not slot_styles:
        return slot_styles
    snapshots = [
        s for s in channel.load_analytics_history().get("snapshots", [])
        if isinstance(s, dict)
    ]
    if not snapshots:
        return slot_styles
    latest = snapshots[-1]
    try:
        avg = float(latest.get("latest_100_avg_views") or 0)
    except (TypeError, ValueError):
        avg = 0.0
    latest_date = str(latest.get("date") or "")[:10]
    prev_day = None
    try:
        latest_day = datetime.strptime(latest_date, "%Y-%m-%d").date()
        want_day = latest_day - timedelta(days=1)
        for snap in reversed(snapshots[:-1]):
            if str(snap.get("date") or "")[:10] == want_day.isoformat():
                prev_day = snap
                break
    except ValueError:
        prev_day = None
    prev_avg = None
    if prev_day:
        try:
            prev_avg = float(prev_day.get("latest_100_avg_views") or 0)
        except (TypeError, ValueError):
            prev_avg = None
    try:
        target = float(cfg.get("views_target_avg", 30) or 30)
    except (TypeError, ValueError):
        target = 30.0
    low = avg < target
    if not low:
        return slot_styles
    free_cfg = cfg.get("free")
    if isinstance(free_cfg, dict) and bool(free_cfg.get("hook_caption", True)):
        try:
            secs = float(free_cfg.get("hook_caption_seconds", 2.0) or 2.0)
        except (TypeError, ValueError):
            secs = 2.0
        if secs < 2.5:
            free_cfg["hook_caption_seconds"] = 2.5
            channel.log("Analytics tuning: hook caption extended to 2.5 seconds for the next videos.")
    if prev_avg is None or avg >= prev_avg:
        return slot_styles
    by_style = latest.get("latest_100_by_style")
    if not isinstance(by_style, dict) or not by_style:
        return slot_styles
    counts = {}
    for style_name in slot_styles.values():
        counts[style_name] = counts.get(style_name, 0) + 1
    min_n = max(1, int(cfg.get("analytics_min_style_videos", 7) or 7))
    best = ""
    best_avg = -1.0
    for style_name, stats in by_style.items():
        if style_name not in counts or not isinstance(stats, dict):
            continue
        try:
            n = int(stats.get("count") or 0)
            value = float(stats.get("avg_views") or 0)
        except (TypeError, ValueError):
            continue
        if n < min_n:
            continue
        if value > best_avg:
            best_avg = value
            best = style_name
    if not best:
        return slot_styles
    total = len(slot_styles)
    floor = max(5, int(total * 0.15))
    new_counts = dict(counts)
    desired = min(int(total * 0.5), new_counts.get(best, 0) + max(5, int(total * 0.1)))
    while new_counts.get(best, 0) < desired:
        pool = [s for s in counts if s != best and new_counts.get(s, 0) > floor]
        if not pool:
            break

        def other_score(name):
            stats = by_style.get(name) if isinstance(by_style.get(name), dict) else {}
            try:
                value = float(stats.get("avg_views") or 0)
            except (TypeError, ValueError):
                value = 0.0
            return (value, new_counts.get(name, 0))

        victim = min(pool, key=other_score)
        new_counts[victim] -= 1
        new_counts[best] += 1
    if new_counts == counts:
        return slot_styles
    styles = list(new_counts)
    placed = {s: 0 for s in styles}
    new_map = {}
    for i, t in enumerate(sorted(slot_styles)):
        pick = max(
            styles,
            key=lambda s: ((i + 1) * new_counts[s] / total - placed[s], new_counts[s]),
        )
        placed[pick] += 1
        new_map[t] = pick
    channel.log(
        f"Analytics tuning: latest 100 avg views {avg:.1f}. "
        f"Next style mix {new_counts} (best: {best})."
    )
    return new_map


def online_check(timeout=8):
    """True when this computer can reach the internet."""
    try:
        req = urllib.request.Request(
            "https://www.google.com/generate_204", headers={"User-Agent": "mychannel/1.0"}
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return 200 <= resp.status < 400
    except Exception:
        return False


def _spread_indices(count, picks):
    """Evenly spread `picks` positions through a list of length `count`."""
    if picks <= 0 or count <= 0:
        return []
    if picks >= count:
        return list(range(count))
    if picks == 1:
        return [0]
    out = []
    used = set()
    for i in range(picks):
        idx = round(i * (count - 1) / (picks - 1))
        while idx in used and idx + 1 < count:
            idx += 1
        while idx in used and idx > 0:
            idx -= 1
        used.add(idx)
        out.append(idx)
    return sorted(out)


def _balanced_slot_pick(cfg, pool, max_videos):
    """Pick free slots evenly by style, so a batch keeps all styles in play."""
    slot_styles = cfg.get("slot_styles") or {}
    if not isinstance(slot_styles, dict) or not slot_styles:
        chosen = [pool[i] for i in _spread_indices(len(pool), max_videos)]
        for s in pool:
            if len(chosen) >= max_videos:
                break
            if s not in chosen:
                chosen.append(s)
        return sorted(chosen)[:max_videos]
    groups = {}
    for s in pool:
        name = slot_styles.get(s.strftime("%H:%M"))
        if name:
            groups.setdefault(name, []).append(s)
    if len(groups) <= 1:
        chosen = [pool[i] for i in _spread_indices(len(pool), max_videos)]
        for s in pool:
            if len(chosen) >= max_videos:
                break
            if s not in chosen:
                chosen.append(s)
        return sorted(chosen)[:max_videos]
    names = sorted(groups)
    total = len(pool)
    raw = {n: max_videos * len(groups[n]) / total for n in names}
    counts = {n: min(len(groups[n]), int(raw[n])) for n in names}
    if max_videos >= len(names):
        for n in names:
            if counts[n] == 0 and groups[n]:
                counts[n] = 1
    while sum(counts.values()) > max_videos:
        n = max((x for x in names if counts[x] > 0), key=lambda x: (counts[x] - raw[x], counts[x]))
        counts[n] -= 1
    while sum(counts.values()) < max_videos:
        room = [n for n in names if counts[n] < len(groups[n])]
        if not room:
            break
        n = max(room, key=lambda x: (raw[x] - counts[x], len(groups[x]) - counts[x]))
        counts[n] += 1
    chosen = []
    for n in names:
        for idx in _spread_indices(len(groups[n]), counts[n]):
            chosen.append(groups[n][idx])
    if len(chosen) < max_videos:
        for s in pool:
            if len(chosen) >= max_videos:
                break
            if s not in chosen:
                chosen.append(s)
    return sorted(chosen)[:max_videos]


def planned_free_slots(cfg, ch_cfg, horizon, max_videos, now=None):
    """Free posting slots within `horizon` hours that are not taken and not
    already claimed by videos waiting in the queue."""
    now = now or datetime.now().astimezone()
    state = channel.load_state()
    merged = {"scheduled": dict(state["scheduled"])}
    try:
        for p in channel.scan_queue():
            if p.name in state["scheduled"]:
                continue
            meta_path = p.with_name(p.name + ".json")
            if not meta_path.exists():
                continue
            try:
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if meta.get("slot"):
                merged["scheduled"]["__pending__" + p.name] = {"publish_at": meta["slot"]}
    except channel.ChannelError:
        pass
    # Reserve minutes that already have a video scheduled on the channel,
    # even when that video is not in state.json (for example the fixed batch).
    try:
        for minute in channel_scheduled_videos():
            merged["scheduled"]["__channel__" + minute.isoformat()] = {
                "publish_at": minute.isoformat()
            }
    except Exception:
        pass
    slots_per_day = max(1, len(ch_cfg.get("post_times") or []))
    lookahead = int(slots_per_day * (horizon / 24.0) * 1.5) + max_videos * 2
    free = channel.plan_slots(ch_cfg, merged, max(60, lookahead), now=now)
    free = [s for s in free if (s - now).total_seconds() / 3600.0 <= horizon]
    slots_for_styles = cfg.get("slot_styles") or {}
    if slots_for_styles:
        free = [s for s in free if s.strftime("%H:%M") in slots_for_styles]
    if not free:
        return []
    # Every configured slot is already in a best hour from the analytics, so
    # use all free slots of the requested style and spread uploads out.
    pool = free
    if len(pool) <= max_videos:
        return pool[:max_videos]
    if max_videos == 1:
        return [pool[0]]
    return _balanced_slot_pick(cfg, pool, max_videos)


# --------------------------------------------------------------------------
# Commands
# --------------------------------------------------------------------------

def cmd_preview():
    cfg = load_settings()
    apply_low_views_quality_tuning(cfg)
    slot_styles = cfg.get("slot_styles") or {}
    name = cfg["style"]
    next_slot_str = ""
    if slot_styles:
        try:
            nxt = channel.plan_slots(channel.load_config(), channel.load_state(), 1)[0]
            next_slot_str = nxt.isoformat(timespec="seconds")
            name = slot_styles.get(nxt.strftime("%H:%M")) or name
        except channel.ChannelError:
            pass
    if name in ("pc_rig_notes", "pc_reelmaker_edit"):
        print(f"Status:     {'enabled' if cfg['enabled'] else 'paused (enabled=false)'}")
        print(f"Style:      {name} ({STYLES[name]['label']})")
        idea_text = ("GPU ranking card from Tom's Hardware 2026 numbers"
                     if name == "pc_rig_notes" else "PC edit made on Reel Maker with phonk")
        print(f"Idea:       {idea_text}")
        return
    style = style_for(cfg, name)
    idea, new_cycle, source = next_idea(cfg, name)
    if name == "soccer":
        research = soccer_research.research_idea(idea)
        if not research:
            raise channel.ChannelError(
                f"FotMob could not verify a recent finished match for '{idea}'. "
                "No soccer video can be made until the result is checked."
            )
        idea = research.get("idea") or idea
        style = dict(style)
        style["research"] = research
        print(f"FotMob:     {idea} ({research.get('url')})")
        if research.get("goal_sentence"):
            print(f"Goals:      {research['goal_sentence']}")
        ctx = research.get("context") or {}
        if ctx.get("summary"):
            print(f"Check:      {ctx['summary']}")
    prompt, title, description, tags = build_post(cfg, style, idea)
    if name == "soccer" and isinstance(locals().get("research"), dict):
        star_title = _soccer_skit_title(research)
        if star_title:
            title = star_title
    print(f"Status:     {'enabled' if cfg['enabled'] else 'paused (enabled=false)'}")
    print(f"Style:      {name} ({style['label']})")
    if slot_styles:
        print(f"Slots:      " + ", ".join(f"{k}={v}" for k, v in sorted(slot_styles.items())))
        if next_slot_str:
            print(f"Next slot:  {next_slot_str}")
    print(f"Engine:     {cfg['engine']}")
    if cfg["engine"] == "free":
        print(f"Free mode:  voice={cfg['free']['voice']} rate={cfg['free']['rate']} "
              f"AI script={'on' if cfg['free']['use_ai_script'] else 'off'} "
              f"picture gap={cfg['free']['image_gap_seconds']}s")
        motion = ("moving clips (Agnes AI, free)" if free_engine.agnes_api_key()
                  else "still pictures with zoom (add AGNES_API_KEY to .env to make characters move)")
        print(f"Motion:     {motion}")
    else:
        print(f"Model:      {cfg['model']}")
        print(f"Options:    {json.dumps(cfg['model_options'])}")
    print(f"Keep ready: {cfg['keep_ready']} video(s) waiting in queue")
    print(f"Waiting:    {pending_count()} video(s)")
    print(f"Your prompts waiting: {len(custom_prompts_left(name))} (ideas/custom_{name}.txt)")
    label = {"custom": "your prompt", "trending": "today's trending topic"}.get(source, "built-in")
    print(f"\nNext idea:  {idea}  ({label}{', new cycle' if new_cycle else ''})")
    print(f"Title:      {title}")
    print(f"Tags:       {', '.join(tags)}")
    print(f"\nPrompt:\n{prompt}")
    print(f"\nDescription:\n{description}")


def cmd_generate(count, dry_run, style_name=None, images_dir=None):
    cfg = load_settings()
    made = 0
    for _ in range(count):
        result = generate_one(cfg, style_name=style_name, dry_run=dry_run, images_dir=images_dir)
        made += 1
        if dry_run:
            print()
    if not dry_run:
        print(f"Generated {made} video(s) into {QUEUE_DIR}.")


def acquire_lock():
    """Stop two cron runs from generating at the same time."""
    for _ in range(2):
        try:
            fd = os.open(str(LOCK_PATH), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            return True
        except FileExistsError:
            try:
                age = time.time() - LOCK_PATH.stat().st_mtime
                pid_text = LOCK_PATH.read_text(encoding="utf-8").strip()
                pid = int(pid_text) if pid_text.isdigit() else 0
            except (OSError, ValueError):
                continue
            stale = age > 21600  # old lock from a crashed run (6 hours)
            if pid > 0 and not stale:
                try:
                    os.kill(pid, 0)  # is that process still alive?
                except ProcessLookupError:
                    stale = True
                except PermissionError:
                    pass
            if stale:
                try:
                    LOCK_PATH.unlink()
                except OSError:
                    pass
                continue
            return False
    return False


def release_lock():
    try:
        LOCK_PATH.unlink()
    except OSError:
        pass


def cmd_auto():
    """Safety net that runs every 30 minutes. When the internet is back it
    uploads waiting videos and makes videos for near-term free slots, so the
    schedule heals itself after the Mac was off or offline."""
    cfg = load_settings()
    if not cfg["enabled"]:
        print("Automation is paused (enabled is false in settings.json).")
        return 0
    if not online_check():
        print("No internet right now. Will try again at the next run.")
        return 0
    if not acquire_lock():
        print("Another studio run is still working. Skipping this run.")
        return 0
    failed = False
    try:
        ch_cfg = channel.load_config()
        if pending_count() > 0:
            try:
                channel.cmd_run()
            except channel.ChannelError as e:
                print(f"Error: upload failed: {e}", file=sys.stderr)
                channel.log(f"Auto upload failed: {e}")
                failed = True
        slot_styles = cfg.get("slot_styles") or {}
        horizon = float(cfg.get("auto_horizon_hours", 72))
        per_run = max(1, int(cfg.get("auto_videos_per_run", 2)))
        todo = planned_free_slots(cfg, ch_cfg, horizon, per_run)
        if not todo:
            print("Nothing to do now: uploads are done and the next %.0fh of slots are full." % horizon)
            return 1 if failed else 0
        for s in todo:
            if not online_check():
                print("Internet went away. Stopping this run.")
                break
            style_name = slot_styles.get(s.strftime("%H:%M")) or cfg["style"]
            if style_name not in STYLES:
                raise channel.ChannelError(f"Unknown style '{style_name}' for slot {s.strftime('%H:%M')}.")
            try:
                generate_one(cfg, style_name=style_name, slot=s)
            except channel.ChannelError as e:
                print(f"Error: generation failed for {style_name}: {e}", file=sys.stderr)
                channel.log(f"Auto generation failed for {style_name}: {e}")
                failed = True
                continue
            try:
                channel.cmd_run()
            except channel.ChannelError as e:
                print(f"Error: upload failed: {e}", file=sys.stderr)
                channel.log(f"Auto upload failed: {e}")
                failed = True
                break
    finally:
        release_lock()
    return 1 if failed else 0


def repo_size_bytes():
    """Approximate size of the repository working files (queue, state, code).
    Temporary install folders and .git (old history) are skipped, so space is
    freed when an uploaded video is removed from queue/."""
    skip = {".git", ".vendor", ".cloud-attachments", ".freebuff", "node_modules", "__pycache__"}
    total = 0
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in skip]
        for fname in filenames:
            try:
                total += os.path.getsize(os.path.join(dirpath, fname))
            except OSError:
                pass
    return total


def next_video_size_estimate():
    """Guess the size of the next video from the videos already in queue."""
    sizes = []
    try:
        for p in channel.scan_queue():
            try:
                sizes.append(p.stat().st_size)
            except OSError:
                pass
    except channel.ChannelError:
        pass
    if sizes:
        return sum(sizes) // len(sizes)
    return 12 * 1024 * 1024


_PC_DAY_STYLES = ("pc_reelmaker_edit", "pc_rig_notes")


def _pc_style_from_name(fname):
    name = str(fname or "").lower()
    if name.startswith("pc_reel"):
        return "pc_reelmaker_edit"
    if name.startswith("pc_rig"):
        return "pc_rig_notes"
    return ""


def _pc_day_counts(ch_cfg, day):
    """Count PC videos already planned for `day` (local date): saved schedule
    plus videos waiting in the queue."""
    tz = channel.get_tz(ch_cfg)
    counts = {s: 0 for s in _PC_DAY_STYLES}
    try:
        state = channel.load_state()
    except channel.ChannelError:
        state = {"scheduled": {}}
    scheduled = state.get("scheduled") or {}
    seen = set()
    for name, entry in scheduled.items():
        if not isinstance(entry, dict):
            continue
        try:
            when = datetime.fromisoformat(str(entry.get("publish_at") or ""))
        except ValueError:
            continue
        if when.tzinfo is None:
            when = when.replace(tzinfo=tz)
        when = when.astimezone(tz)
        seen.add((when.astimezone(timezone.utc).replace(second=0, microsecond=0),
                  channel.title_key(entry.get("title"))))
        style = _pc_style_from_name(name)
        if not style:
            continue
        if when.date() == day:
            counts[style] += 1
    # PC videos scheduled on the channel outside this bot count too.
    for minute, titles in channel_scheduled_videos().items():
        for title in titles:
            key = (minute, channel.title_key(title))
            if key in seen:
                continue
            seen.add(key)
            if minute.astimezone(tz).date() != day:
                continue
            style = channel._analytics_style("", title)
            if style in counts:
                counts[style] += 1
    try:
        pending = channel.scan_queue()
    except channel.ChannelError:
        pending = []
    for p in pending:
        if p.name in scheduled:
            continue
        meta_path = p.with_name(p.name + ".json")
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        style = str(meta.get("style") or "") or _pc_style_from_name(p.name)
        if style not in counts:
            continue
        try:
            when = datetime.fromisoformat(str(meta.get("slot") or ""))
        except ValueError:
            continue
        if when.tzinfo is None:
            when = when.replace(tzinfo=tz)
        if when.astimezone(tz).date() == day:
            counts[style] += 1
    return counts


def _pc_day_targets(cfg):
    rules = cfg.get("daily_rules") if isinstance(cfg.get("daily_rules"), dict) else {}

    def _num(key, default):
        try:
            return max(0, int(rules.get(key, default)))
        except (TypeError, ValueError):
            return default

    return {
        "pc_reelmaker_edit": _num("pc_reelmaker_edits_per_day", 24),
        "pc_rig_notes": _num("pc_rig_notes_per_day", 16),
    }


def _daily_targets(cfg):
    targets = dict(_pc_day_targets(cfg))
    rules = cfg.get("daily_rules") if isinstance(cfg.get("daily_rules"), dict) else {}
    try:
        targets["soccer"] = max(0, int(rules.get("soccer_per_day", 35)))
    except (TypeError, ValueError):
        targets["soccer"] = 35
    return targets


_DAILY_TARGET_LABELS = (
    ("pc_reelmaker_edit", "PC edits"),
    ("pc_rig_notes", "Rig Notes"),
    ("soccer", "soccer"),
)


def _today_style_counts(cfg, now=None):
    """Return (day, targets, posted_counts, scheduled_counts, other_counts)
    for today.

    posted_counts use uploaded and scheduled videos whose publish time has
    passed. scheduled_counts hold uploaded videos still due later today. Queue
    videos never count. Videos scheduled on the channel but missing from
    state.json (for example the fixed manual batch) count too, classified by
    title. other_counts holds posted and scheduled videos of no target type."""
    try:
        ch_cfg = channel.load_config()
        tz = channel.get_tz(ch_cfg)
    except channel.ChannelError:
        tz = datetime.now().astimezone().tzinfo
    now = now.astimezone(tz) if now is not None else datetime.now(tz)
    day = now.date()
    targets = _daily_targets(cfg)
    counts = {style: 0 for style, _label in _DAILY_TARGET_LABELS}
    scheduled_counts = {style: 0 for style, _label in _DAILY_TARGET_LABELS}
    other_counts = {"posted": 0, "scheduled": 0}
    try:
        state = channel.load_state()
    except channel.ChannelError:
        state = {"scheduled": {}}
    seen = set()
    for fname, entry in (state.get("scheduled") or {}).items():
        if not isinstance(entry, dict):
            continue
        title = entry.get("title")
        try:
            when = datetime.fromisoformat(str(entry.get("publish_at") or ""))
        except ValueError:
            continue
        if when.tzinfo is None:
            when = when.replace(tzinfo=tz)
        when = when.astimezone(tz)
        seen.add((when.astimezone(timezone.utc).replace(second=0, microsecond=0),
                  channel.title_key(title)))
        style = channel._analytics_style(fname, title)
        if style not in counts:
            continue
        if when.date() != day:
            continue
        if when <= now:
            counts[style] += 1
        else:
            scheduled_counts[style] += 1
    # Videos scheduled on the channel outside this bot count in today's mix.
    for minute, titles in channel_scheduled_videos().items():
        for title in titles:
            key = (minute, channel.title_key(title))
            if key in seen:
                continue
            seen.add(key)
            when = minute.astimezone(tz)
            if when.date() != day:
                continue
            style = channel._analytics_style("", title)
            posted = when <= now
            if style in counts:
                if posted:
                    counts[style] += 1
                else:
                    scheduled_counts[style] += 1
            else:
                other_counts["posted" if posted else "scheduled"] += 1
    return day, targets, counts, scheduled_counts, other_counts


def daily_target_check(cfg=None, now=None):
    """Log today's posted and scheduled PC edits, Rig Notes and soccer videos
    against the daily targets (24/16/35). Posted counts use only uploaded and
    scheduled videos whose publish time has passed; scheduled counts show
    uploaded videos still due later today. Queue videos never count. Flag a
    large gap when a type is short by at least 20% of its target and by at
    least 5 videos."""
    cfg = cfg or load_settings()
    day, targets, counts, scheduled_counts, other_counts = _today_style_counts(cfg, now)
    gaps = {style: max(0, targets[style] - counts[style]) for style in counts}
    flagged = []
    for style, label in _DAILY_TARGET_LABELS:
        target = targets[style]
        if target <= 0:
            continue
        min_gap = max(5, (target * 20 + 99) // 100)
        if gaps[style] >= min_gap:
            flagged.append((style, label))
    parts = ", ".join(
        f"{label} {counts[style]}/{targets[style]}"
        for style, label in _DAILY_TARGET_LABELS
    )
    scheduled_parts = ", ".join(
        f"{label} {scheduled_counts[style]}"
        for style, label in _DAILY_TARGET_LABELS
    )
    line = (f"Daily target check for {day.isoformat()}: posted today: {parts}. "
            f"Scheduled today: {scheduled_parts}.")
    if other_counts["posted"] or other_counts["scheduled"]:
        line += (f" Other videos today: {other_counts['posted']} posted, "
                 f"{other_counts['scheduled']} scheduled.")
    if flagged:
        short = ", ".join(f"{label} short by {gaps[style]}" for style, label in flagged)
        line += f" LARGE GAP: {short}."
    else:
        line += " No large gaps."
    channel.log(line)
    print(line)
    return {
        "day": day.isoformat(),
        "counts": counts,
        "posted_today": dict(counts),
        "scheduled_today": dict(scheduled_counts),
        "scheduled_counts": dict(scheduled_counts),
        "other_today": dict(other_counts),
        "targets": targets,
        "gaps": gaps,
        "flagged": [style for style, _label in flagged],
    }


def queue_status_counts():
    """Count waiting videos in queue/ (not uploaded yet) by type."""
    counts = {"pc_reelmaker_edit": 0, "pc_rig_notes": 0, "soccer": 0, "other": 0}
    try:
        scheduled = channel.load_state().get("scheduled") or {}
    except Exception:
        scheduled = {}
    try:
        for path in channel.scan_queue():
            if path.name in scheduled:
                continue
            style = ""
            try:
                meta = json.loads(path.with_name(path.name + ".json").read_text(encoding="utf-8"))
                style = str(meta.get("style") or "")
            except Exception:
                style = ""
            counts[style if style in counts else "other"] += 1
    except Exception:
        pass
    return counts


def soccer_pool_status():
    """Count allowed recent soccer matches and how many are free right now.

    free = not used by the bot before, not used by another style, and no club
    or fixture inside the 5-day duplicate window (real videos only)."""
    topics = soccer_news_topics()
    total = len(topics)
    try:
        st = load_studio_state()
        used_set = set(st["used"].get("soccer", []))
        other_keys = _other_used_topic_keys(st, "soccer")
    except Exception:
        used_set, other_keys = set(), set()
    used_fixtures, used_clubs = _soccer_window_keys()
    free = 0
    for idea, _club, _result in topics:
        if idea in used_set or _topic_key(idea) in other_keys:
            continue
        if channel.soccer_title_club_keys(idea) & used_clubs:
            continue
        fx = soccer_fixture_key(idea)
        if fx and fx in used_fixtures:
            continue
        free += 1
    return {"total": total, "free": free}


def log_run_status(cfg=None, target_info=None):
    """Log a short status block for this run: queue size by type, uploads in
    the last 24 hours, free allowed soccer matches, and today's posted counts.
    Log a warning when the free soccer pool is low for the day's soccer slots."""
    cfg = cfg or load_settings()
    q = queue_status_counts()
    total_q = sum(q.values())
    try:
        done_recent = channel.uploads_last_24h(channel_uploads=channel_uploaded_times())
    except channel.ChannelError:
        done_recent = 0
    goal = channel.daily_upload_goal(cfg)
    pool = soccer_pool_status()
    if isinstance(target_info, dict) and "counts" in target_info:
        day = target_info.get("day")
        counts = target_info.get("counts") or {}
        targets = target_info.get("targets") or _daily_targets(cfg)
        scheduled_counts = target_info.get("scheduled_counts") or target_info.get("scheduled_today") or {}
        other_counts = target_info.get("other_today") or {"posted": 0, "scheduled": 0}
    else:
        day, targets, counts, scheduled_counts, other_counts = _today_style_counts(cfg)
    channel.log(
        f"Run status: queue {total_q} waiting (PC edits {q['pc_reelmaker_edit']}, "
        f"Rig Notes {q['pc_rig_notes']}, soccer {q['soccer']}, other {q['other']})."
    )
    channel.log(
        f"Run status: uploads last 24h {done_recent}/{goal}. "
        f"Soccer pool: {pool['total']} allowed match(es), {pool['free']} free."
    )
    channel.log(
        f"Run status: posted today ({day}): "
        f"PC edits {counts.get('pc_reelmaker_edit', 0)}/{targets.get('pc_reelmaker_edit', 0)}, "
        f"Rig Notes {counts.get('pc_rig_notes', 0)}/{targets.get('pc_rig_notes', 0)}, "
        f"soccer {counts.get('soccer', 0)}/{targets.get('soccer', 0)}."
    )
    if other_counts.get("posted") or other_counts.get("scheduled"):
        channel.log(
            f"Run status: other videos today ({day}): "
            f"{other_counts.get('posted', 0)} posted, "
            f"{other_counts.get('scheduled', 0)} scheduled."
        )
    target_soccer = int(targets.get("soccer", 0) or 0)
    have_today = int(counts.get("soccer", 0) or 0) + int(scheduled_counts.get("soccer", 0) or 0)
    left = max(0, target_soccer - have_today)
    if left > 0 and pool["free"] < left:
        channel.log(
            f"Soccer pool low: {pool['free']} free top-5 league or UEFA match(es) "
            f"for {left} soccer video(s) still needed today."
        )


def _load_daily_alert_state():
    try:
        data = json.loads(DAILY_ALERT_STATE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _save_daily_alert_state(state):
    tmp = DAILY_ALERT_STATE_PATH.with_name(DAILY_ALERT_STATE_PATH.name + ".tmp")
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, DAILY_ALERT_STATE_PATH)


def daily_alert_conditions(cfg=None, now=None):
    """Check the three alert rules for one Pacific day:
    - daily target fails (checked after 22:00 local, when all slots are done)
    - the free top-5 league / UEFA soccer pool is empty
    - uploads in the last 24 hours reach the rolling upload cap
    Returns one combined dict so the daily email stays short."""
    cfg = cfg or load_settings()
    day, targets, counts, scheduled_counts, _other = _today_style_counts(cfg, now)
    tz = channel.analytics_tz()
    local_now = now.astimezone(tz) if now is not None else datetime.now(tz)
    reasons = []
    if local_now.hour >= 22:
        short = []
        for style, label in _DAILY_TARGET_LABELS:
            target = int(targets.get(style, 0) or 0)
            have = int(counts.get(style, 0) or 0) + int(scheduled_counts.get(style, 0) or 0)
            if target > 0 and have < target:
                short.append(f"{label} {have}/{target}")
        if short:
            reasons.append(("daily_target", "Daily target failed: " + ", ".join(short) + "."))
    pool = soccer_pool_status()
    if int(pool.get("free", 0) or 0) <= 0:
        reasons.append((
            "soccer_pool_empty",
            f"Free soccer pool is empty: 0 free of {pool.get('total', 0)} allowed match(es).",
        ))
    goal = channel.daily_upload_goal(cfg)
    done = uploads_last_24h()
    if goal > 0 and done >= goal:
        reasons.append((
            "upload_cap",
            f"Upload cap hit: {done}/{goal} uploads in the last 24 hours.",
        ))
    return {
        "day": day.isoformat(),
        "conditions": [key for key, _reason in reasons],
        "reasons": reasons,
        "local_time": local_now.isoformat(timespec="seconds"),
        "targets": dict(targets),
        "posted": dict(counts),
        "scheduled": dict(scheduled_counts),
        "pool": dict(pool),
        "uploads_24h": done,
        "upload_goal": goal,
    }


def format_daily_alert(info):
    """Return (subject, short body) for the daily alert email."""
    names = {
        "daily_target": "daily target",
        "soccer_pool_empty": "soccer pool empty",
        "upload_cap": "upload cap",
    }
    conditions = list(info.get("conditions") or [])
    subject = f"Master_YT alert {info.get('day')}: " + ", ".join(
        names.get(key, key) for key in conditions
    )
    lines = [f"Master_YT daily alert for {info.get('day')} (Pacific)", ""]
    for _key, reason in info.get("reasons") or []:
        lines.append("- " + str(reason))
    lines += ["", "Open run.log in the repository for details."]
    return subject, "\n".join(lines)


def send_daily_alert_email(subject, body):
    """Send one alert email through SMTP. Secrets come from environment:
    ALERT_SMTP_USER and ALERT_SMTP_PASS (required), ALERT_EMAIL_TO (optional,
    defaults to the sender), ALERT_SMTP_HOST (default smtp.gmail.com) and
    ALERT_SMTP_PORT (default 465, SSL; other ports use STARTTLS when offered)."""
    from email.message import EmailMessage
    import smtplib

    user = os.environ.get("ALERT_SMTP_USER", "").strip()
    password = os.environ.get("ALERT_SMTP_PASS", "").strip()
    if not user or not password:
        return False, "not configured"
    host = os.environ.get("ALERT_SMTP_HOST", "").strip() or "smtp.gmail.com"
    port_text = os.environ.get("ALERT_SMTP_PORT", "").strip() or "465"
    try:
        port = int(port_text)
    except ValueError:
        port = 465
    to_addr = os.environ.get("ALERT_EMAIL_TO", "").strip() or user
    from_addr = os.environ.get("ALERT_EMAIL_FROM", "").strip() or user
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["To"] = to_addr
    msg.set_content(body)
    if port == 465:
        with smtplib.SMTP_SSL(host, port, timeout=30) as smtp:
            smtp.login(user, password)
            smtp.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=30) as smtp:
            smtp.ehlo()
            if smtp.has_extn("starttls"):
                smtp.starttls()
                smtp.ehlo()
            smtp.login(user, password)
            smtp.send_message(msg)
    return True, "email"


def maybe_send_daily_alert(cfg=None, now=None):
    """Send at most one short alert email per Pacific day when a target
    fails, the free soccer pool is empty, or the upload cap is hit. A send
    error never fails the batch."""
    cfg = cfg or load_settings()
    info = daily_alert_conditions(cfg, now=now)
    day = str(info.get("day") or "")
    if not info.get("conditions"):
        return {"sent": False, "skipped": "no condition", "day": day}
    state = _load_daily_alert_state()
    if str(state.get("last_sent_date") or "") == day:
        return {"sent": False, "skipped": "already sent today", "day": day,
                "conditions": info["conditions"]}
    subject, body = format_daily_alert(info)
    configured = bool(
        os.environ.get("ALERT_SMTP_USER", "").strip()
        and os.environ.get("ALERT_SMTP_PASS", "").strip()
    )
    if not configured:
        if str(state.get("last_skip_date") or "") != day:
            channel.log(
                "Daily alert not sent: set ALERT_SMTP_USER and ALERT_SMTP_PASS. "
                + " ".join(str(reason) for _key, reason in info.get("reasons") or [])
            )
            state["last_skip_date"] = day
            state["last_skip_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            _save_daily_alert_state(state)
        return {"sent": False, "skipped": "not configured", "day": day,
                "conditions": info["conditions"]}
    try:
        ok, delivery = send_daily_alert_email(subject, body)
    except Exception as e:
        channel.log(f"Daily alert failed: {e}")
        return {"sent": False, "skipped": "send failed", "day": day,
                "conditions": info["conditions"], "error": str(e)}
    if not ok:
        return {"sent": False, "skipped": delivery or "not configured", "day": day,
                "conditions": info["conditions"]}
    state.update({
        "last_sent_date": day,
        "last_sent_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "last_conditions": info["conditions"],
        "last_delivery": delivery,
    })
    _save_daily_alert_state(state)
    channel.log(
        f"Daily alert sent by {delivery} for {day}: "
        + ", ".join(info["conditions"])
        + "."
    )
    return {"sent": True, "delivery": delivery, "day": day,
            "conditions": info["conditions"]}


def pc_cards_plan(cfg, ch_cfg, hours=None, limit=40, now=None):
    """Plan PC videos for the free PC slots so both Reel Maker edits and Rig
    Notes reach their daily targets. Styles are mixed in the plan, so a run
    that hits its time limit still makes both. Returns [(slot, style), ...]."""
    tz = channel.get_tz(ch_cfg)
    now = now.astimezone(tz) if now is not None else datetime.now(tz)
    slot_styles = cfg.get("slot_styles") or {}
    pc_slots = {t: s for t, s in slot_styles.items() if s in _PC_DAY_STYLES}
    if not pc_slots:
        return []
    if hours is None:
        end = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(seconds=1)
        hours = max(0.01, (end - now).total_seconds() / 3600.0)
    pc_cfg = dict(cfg)
    pc_cfg["slot_styles"] = pc_slots
    # Ask for every free PC slot, so styles can be balanced before the limit.
    free = planned_free_slots(pc_cfg, ch_cfg, float(hours),
                              max(len(pc_slots), int(limit)), now=now)
    targets = _pc_day_targets(cfg)
    day_start = {}
    need_by_day = {}
    assigned = []
    for slot in sorted(free):
        day = slot.astimezone(tz).date()
        if day not in need_by_day:
            counts = _pc_day_counts(ch_cfg, day)
            start = {s: max(0, targets[s] - counts.get(s, 0)) for s in _PC_DAY_STYLES}
            day_start[day] = start
            need_by_day[day] = dict(start)
        need = need_by_day[day]
        preferred = slot_styles.get(slot.strftime("%H:%M"))
        if preferred in _PC_DAY_STYLES and need.get(preferred, 0) > 0:
            pick = preferred
        else:
            options = [s for s in _PC_DAY_STYLES if need.get(s, 0) > 0]
            if not options:
                continue
            pick = max(options, key=lambda s: (need[s], s == preferred))
        need[pick] -= 1
        assigned.append([slot, pick])
    # If every free slot went to one style but the other style still needs
    # videos today (for example only Rig Notes slots were left), move one
    # slot to the other style so both styles get made.
    for day, start in day_start.items():
        if sum(1 for s in _PC_DAY_STYLES if start[s] > 0) < 2:
            continue
        idxs = [i for i, a in enumerate(assigned) if a[0].astimezone(tz).date() == day]
        if len(idxs) < 2:
            continue
        got = {assigned[i][1] for i in idxs}
        missing = [s for s in _PC_DAY_STYLES if start[s] > 0 and s not in got]
        if not missing:
            continue
        counts_plan = {}
        for i in idxs:
            counts_plan[assigned[i][1]] = counts_plan.get(assigned[i][1], 0) + 1
        donor = max(counts_plan, key=lambda s: counts_plan[s])
        donor_idx = max(i for i in idxs if assigned[i][1] == donor)
        assigned[donor_idx][1] = missing[0]
    # Mix the styles so an early stop still makes both.
    queues = {s: [a for a in assigned if a[1] == s] for s in _PC_DAY_STYLES}
    ordered = []
    while any(queues.values()):
        for s in _PC_DAY_STYLES:
            if queues[s]:
                ordered.append(tuple(queues[s].pop(0)))
    if limit is not None:
        ordered = ordered[:max(1, int(limit))]
    return ordered


def cmd_pc_cards(hours=None, limit=40):
    """Make all free PC videos for today in one batch with one shared Chrome:
    24 Reel Maker PC edits and 16 Rig Notes cards. When today's PC slots are
    already planned, Chrome is not opened at all."""
    cfg = load_settings()
    if not cfg["enabled"]:
        print("Automation is paused (enabled is false in settings.json).")
        return 0
    ch_cfg = channel.load_config()
    slot_styles = cfg.get("slot_styles") or {}
    pc_slots = {t: s for t, s in slot_styles.items()
                if s in ("pc_rig_notes", "pc_reelmaker_edit")}
    if not pc_slots:
        print("No PC slots today.")
        return 0
    # Drop queued PC cards made before the hook upgrade, so new cards have the hook.
    for pending_path in channel.scan_queue():
        meta_path = pending_path.with_name(pending_path.name + ".json")
        try:
            pending_meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if (str(pending_meta.get("style") or "") == "pc_rig_notes"
                and int(pending_meta.get("motion_version", 0) or 0) < 7):
            channel.log(f"Removing old-design Rig Notes queued video: {pending_path.name}")
            channel.remove_from_queue(pending_path)
    tz = channel.get_tz(ch_cfg)
    now = datetime.now(tz)
    todo = pc_cards_plan(cfg, ch_cfg, hours=hours, limit=int(limit), now=now)
    if not todo:
        print("PC videos for today are already planned. Chrome not opened.")
        return 0
    msg = f"PC videos: making {len(todo)} video(s) with one shared Chrome."
    print(msg)
    channel.log(msg)
    import rig_notes
    made = 0
    failed = False
    repo_limit = int(cfg.get("repo_size_limit_mb", 1000)) * 1000 * 1000
    try:
        pc_budget_min = float(cfg.get("pc_cards_time_budget_minutes", 50) or 0)
    except (TypeError, ValueError):
        pc_budget_min = 50.0
    pc_deadline = time.time() + pc_budget_min * 60 if pc_budget_min > 0 else 0.0
    try:
        for s, slot_style in todo:
            if pc_deadline and time.time() >= pc_deadline:
                msg = (f"PC cards time budget reached ({pc_budget_min:.0f} min): made "
                       f"{made} video(s). Stopping cleanly; the next run continues.")
                print(msg)
                channel.log(msg)
                break
            if repo_size_bytes() + next_video_size_estimate() > repo_limit:
                msg = (f"Queue is about to reach the {repo_limit // 1000000} MB limit "
                       f"({repo_size_bytes() // 1000000} MB now). Stop making PC videos.")
                print(msg)
                channel.log(msg)
                break
            try:
                if slot_style == "pc_reelmaker_edit":
                    import reel_maker_edits
                    path = reel_maker_edits.queue_for_slot(slot=s)
                else:
                    path = rig_notes.queue_for_slot(slot=s)
                made += 1
                print(f"  {s.isoformat(timespec='seconds')}  {slot_style}  {path.name}")
            except Exception as e:
                print(f"Error: PC video failed for {s.isoformat(timespec='seconds')}: {e}", file=sys.stderr)
                channel.log(f"PC video failed for {s.isoformat(timespec='seconds')}: {e}")
                failed = True
    finally:
        try:
            import reel_maker
            starts = reel_maker.browser_start_count()
            reel_maker.close_browser()
            line = f"Headless Chrome opened {starts} time(s) in this run."
            print(line, flush=True)
            channel.log(line)
        except Exception:
            pass
    print(f"PC videos finished: {made} video(s).")
    return 1 if (failed and made == 0) else 0


def cmd_batch(dry_run=False, hours=None):
    """Daily batch: upload waiting videos one by one (stop cleanly at YouTube's
    limit). If uploads are blocked, keep building a waiting queue up to
    repo_size_limit_mb (3.5 GB queue) so videos are ready when the upload limit
    resets. Set max_waiting_when_blocked to 0 to use the size limit alone.
    New videos stay in queue/ until YouTube accepts them."""
    cfg = load_settings()
    if not cfg["enabled"]:
        print("Automation is paused (enabled is false in settings.json).")
        return 0
    ch_cfg = channel.load_config()
    # Keep the fixed rule mix (24 Reel Maker PC edits + 16 Rig Notes cards + 35 soccer)
    # but still boost quality when views are low.
    try:
        apply_low_views_quality_tuning(cfg)
    except Exception as e:
        channel.log(f"Analytics quality tuning skipped: {e}")
    slot_styles = cfg.get("slot_styles") or {}
    cfg["slot_styles"] = slot_styles
    # PC cards are made once a day in one batch with one shared Chrome
    # (studio.py pc-cards). This batch makes only soccer videos, so it
    # does not open Chrome on every 30-minute run.
    soccer_cfg = dict(cfg)
    soccer_cfg["slot_styles"] = {t: s for t, s in slot_styles.items() if s == "soccer"}
    horizon = float(hours or cfg.get("batch_horizon_hours", 82))
    max_videos = max(1, int(cfg.get("batch_max_videos", 9)))
    repo_limit = int(cfg.get("repo_size_limit_mb", 1000)) * 1000 * 1000
    daily_goal = channel.daily_upload_goal(cfg)
    started_at = time.time()
    try:
        budget_min = float(cfg.get("batch_time_budget_minutes", 45) or 45)
    except (TypeError, ValueError):
        budget_min = 45.0
    deadline = started_at + budget_min * 60 if budget_min > 0 else 0.0

    def plan(plan_horizon):
        return planned_free_slots(soccer_cfg, ch_cfg, plan_horizon, max_videos)

    if dry_run:
        todo = plan(horizon)
        print(f"Daily batch plan ({len(todo)} video(s)):")
        for s in todo:
            name = slot_styles.get(s.strftime("%H:%M")) or cfg["style"]
            print(f"  {s.isoformat(timespec='seconds')}  {name}")
        if not todo:
            print("  (no free slot in the next %.0fh)" % horizon)
        return 0

    if not acquire_lock():
        print("Another studio run is still working. Skipping this run.")
        return 0
    try:
        capture_daily_analytics()
    except Exception as e:
        channel.log(f"Daily analytics skipped: {e}")
    try:
        age_info = channel.update_age_view_tracking(
            scheduled_videos=channel_scheduled_details()
        )
        channel.log(
            f"Age views: {age_info['tracked']} video(s) tracked, "
            f"{age_info['sampled_24h']} new 24h sample(s), "
            f"{age_info['sampled_48h']} new 48h sample(s)."
        )
    except Exception as e:
        channel.log(f"Age view tracking skipped: {e}")
    rule_targets = _daily_targets(cfg)
    channel.log(f"Rule: {sum(rule_targets.values())} videos ({rule_targets['pc_reelmaker_edit']} Reel Maker PC edits + {rule_targets['pc_rig_notes']} Rig Notes cards) and {rule_targets['soccer']} soccer videos per day. No trending topics. No In this town. PC videos use one shared Chrome in the daily pc-cards batch; this batch makes soccer only.")
    target_check = None
    try:
        target_check = daily_target_check(cfg)
    except Exception as e:
        channel.log(f"Daily target check skipped: {e}")
    if cfg.get("engine", "free") == "free":
        channel.log("Safety mode: approved image, voice and Agnes video providers only; unsafe public sites and hosts are blocked.")
    failed = False
    upload_blocked = False
    budget_reached = False
    try:
        # Drop waiting videos made before the constant-motion upgrade.
        for pending_path in channel.scan_queue():
            meta_path = pending_path.with_name(pending_path.name + ".json")
            try:
                pending_meta = json.loads(meta_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            _pname = pending_path.name
            _pstyle = str(pending_meta.get("style") or "")
            if _pstyle not in ALLOWED_STYLES or (
                    _pname.startswith("pc_") and _pstyle not in ("pc_rig_notes", "pc_reelmaker_edit")):
                channel.log(f"Removing off-rule queued video: {_pname} (style {_pstyle or 'unknown'})")
                channel.remove_from_queue(pending_path)
                continue
            if _pstyle == "pc_rig_notes" and int(pending_meta.get("motion_version", 0) or 0) < 7:
                channel.log(f"Removing old-design Rig Notes queued video: {_pname}")
                channel.remove_from_queue(pending_path)
                continue
            if str(pending_meta.get("follow_handle") or "") != "@Master_YT":
                channel.log(f"Removing queued video without follow @Master_YT: {_pname}")
                channel.remove_from_queue(pending_path)
                continue
            if _pstyle == "pc_rig_notes" and int(pending_meta.get("phonk_version", 0) or 0) < 2:
                channel.log(f"Removing queued PC video with old phonk: {_pname}")
                channel.remove_from_queue(pending_path)
                continue
            _pt = str(pending_meta.get("title") or "")
            _pi = str(pending_meta.get("idea") or "")
            _pd = str(pending_meta.get("description") or "")
            _ps = str(pending_meta.get("style") or "")
            _bad = (free_engine.contains_sexual_content(_pt)
                    or free_engine.contains_sexual_content(_pi)
                    or free_engine.contains_sexual_content(_pd)
                    or free_engine.contains_ad_content(_pt)
                    or free_engine.contains_ad_content(_pi)
                    or free_engine.contains_ad_content(_pd))
            if _ps == "trending":
                _allowed_trend = set(curated_trending_topics()) | set(load_custom_ideas("trending"))
                if (_pi not in _allowed_trend
                        or free_engine.contains_unsafe_content(_pt)
                        or free_engine.contains_unsafe_content(_pi)
                        or free_engine.contains_unsafe_content(_pd)
                        or not is_clean_trending_topic(_pi)):
                    _bad = True
            if _ps == "roblox_in_this_town" and (
                    _TRENDING_WEIRD_RE.search(_pi) or _TRENDING_WEIRD_RE.search(_pt)):
                _bad = True
            if _bad:
                channel.log(f"Removing blocked unsafe queued video: {pending_path.name}")
                channel.remove_from_queue(pending_path)
                continue
            if int(pending_meta.get("motion_version", 0) or 0) < 3:
                channel.log(f"Removing old queued video without constant motion: {pending_path.name}")
                channel.remove_from_queue(pending_path)
        try:
            result = channel.cmd_run()  # upload waiting videos one at a time
            if result == "limit":
                upload_blocked = True
                print("YouTube upload limit reached. Waiting videos stay in queue/.")
            elif result == "goal":
                print(f"24-hour upload cap reached ({daily_goal}/{daily_goal} in the last 24 hours). Waiting videos stay in queue/.")
        except channel.ChannelError as e:
            print(f"Warning: upload failed: {e}", file=sys.stderr)
            channel.log(f"Batch upload failed: {e}")
            upload_blocked = True
            failed = True

        done_recent = uploads_last_24h()
        slow_queue = upload_blocked or done_recent >= daily_goal
        if slow_queue:
            max_videos = max(1, int(cfg.get("queue_build_videos_per_run", 4) or 4))
            workers = max(1, min(3, int(cfg.get("queue_build_workers", 1) or 1)))
            reason = "Upload limit reached" if upload_blocked else "24-hour upload cap met"
            msg = (f"{reason} ({done_recent}/{daily_goal} uploads in the last 24 hours). "
                   f"Slow queue build: up to {max_videos} video(s) per run.")
            print(msg)
            channel.log(msg)
        else:
            workers = max(1, min(3, int(cfg.get("batch_workers", 2) or 2)))

        try:
            log_run_status(cfg, target_check)
        except Exception as e:
            channel.log(f"Run status skipped: {e}")
        try:
            alert_result = maybe_send_daily_alert(cfg)
            if alert_result.get("sent"):
                print(f"Daily alert sent by {alert_result.get('delivery')}.")
        except Exception as e:
            channel.log(f"Daily alert skipped: {e}")

        if upload_blocked:
            waiting_cap = int(cfg.get("max_waiting_when_blocked", 2) or 0)
            waiting = pending_count()
            size_now = repo_size_bytes()
            over_count = waiting_cap > 0 and waiting >= waiting_cap
            over_size = size_now + next_video_size_estimate() > repo_limit
            if over_count or over_size:
                msg = (f"YouTube upload limit reached. Queue is full "
                       f"({waiting} waiting video(s), {size_now // 1000000} MB of "
                       f"{repo_limit // 1000000} MB); skipping new generation.")
                print(msg)
                channel.log(msg)
                return 1 if failed else 0
        plan_horizon = horizon
        todo = plan(plan_horizon)
        if not todo:
            print("Nothing to make: every slot in the next %.0fh is already full." % horizon)
            return 1 if failed else 0
        print(f"Daily batch: making {len(todo)} video(s):")
        for s in todo:
            name = slot_styles.get(s.strftime("%H:%M")) or cfg["style"]
            print(f"  {s.isoformat(timespec='seconds')}  {name}")
        # Pick each topic once here, before workers start. This keeps two
        # videos in the same batch from choosing the same idea or title.
        # Big-club soccer matches get the evening slots first. Small-league
        # matches fill the other slots. Jobs stay in slot-time order.
        jobs = []
        reserved = set()
        tz = channel.get_tz(ch_cfg)
        prime_start = int(cfg.get("soccer_prime_start_hour", 17) or 17)
        prime_end = int(cfg.get("soccer_prime_end_hour", 24) or 24)

        def _is_prime(slot):
            hour = slot.astimezone(tz).hour
            return prime_start <= hour < prime_end

        pick_order = sorted(todo, key=lambda s: (0 if _is_prime(s) else 1, s))
        pick_skipped = set()
        for s in pick_order:
            style_name = slot_styles.get(s.strftime("%H:%M")) or cfg["style"]
            if style_name not in ALLOWED_STYLES:
                raise channel.ChannelError(f"Style '{style_name}' is off for slot {s.strftime('%H:%M')}. Only PC Rig Notes and soccer are allowed.")
            if style_name == "pc_rig_notes":
                jobs.append((s, style_name, "", "rig_notes"))
                continue
            if style_name in pick_skipped:
                continue
            prefer = "big" if _is_prime(s) else "small"
            try:
                idea, _new_cycle, source = next_idea(cfg, style_name, exclude=reserved, prefer=prefer)
            except NoSoccerMatch as e:
                # A quiet day in the top 5 leagues or UEFA cups is normal, not
                # an error. Soccer waits for the next real match in those cups.
                pick_skipped.add(style_name)
                channel.log(f"Soccer skipped: {e} Soccer posts again when a top-5 league or UEFA match is free.")
                continue
            except channel.ChannelError as e:
                print(f"Error: could not pick a topic for {style_name}: {e}", file=sys.stderr)
                channel.log(f"Batch topic pick failed for {style_name}: {e}")
                failed = True
                continue
            key = _topic_key(idea)
            if key:
                reserved.add(key)
            if style_name == "soccer":
                fx = soccer_fixture_key(idea)
                if fx:
                    reserved.add(fx)
                for club_key in channel.soccer_title_club_keys(idea):
                    if club_key:
                        reserved.add(club_key)
            jobs.append((s, style_name, idea, source))
        jobs.sort(key=lambda job: job[0])
        channel.log(f"Batch: {len(jobs)} video(s) planned, making {workers} at the same time.")

        def _generate_job(job):
            s, style_name, idea, source = job
            if style_name == "pc_rig_notes":
                return generate_one(cfg, style_name=style_name, slot=s)
            return generate_one(cfg, style_name=style_name, slot=s,
                                idea_override=idea, source_override=source)

        def _upload_one():
            nonlocal upload_blocked, failed
            if upload_blocked:
                return
            try:
                result = channel.cmd_run(limit=1)  # uses the one safe upload lock
                if result == "limit":
                    upload_blocked = True
                    print("YouTube upload limit reached. New video stays in queue/.")
                    channel.log("YouTube upload limit reached. New video stays in queue/.")
            except channel.ChannelError as e:
                print(f"Warning: upload failed: {e}", file=sys.stderr)
                channel.log(f"Batch upload failed: {e}")
                upload_blocked = True
                failed = True

        if jobs:
            stop_making = False
            with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
                active = {}
                next_job = [0]

                def fill_workers():
                    nonlocal stop_making, budget_reached
                    if deadline and time.time() >= deadline:
                        msg = (f"Batch time budget reached ({budget_min:.0f} min). Stopping new "
                               f"videos cleanly so the next run can upload.")
                        print(msg)
                        channel.log(msg)
                        stop_making = True
                        budget_reached = True
                        return
                    if not slow_queue and upload_blocked:
                        stop_making = True
                        return
                    while not stop_making and next_job[0] < len(jobs) and len(active) < workers:
                        job = jobs[next_job[0]]
                        s, style_name, idea, source = job
                        size_now = repo_size_bytes()
                        if size_now + next_video_size_estimate() * (len(active) + 1) > repo_limit:
                            msg = (f"Queue is about to reach the {repo_limit // 1000000} MB limit "
                                   f"({size_now // 1000000} MB now). Stop making new videos. "
                                   "Upload waiting videos to free space.")
                            print(msg)
                            channel.log(msg)
                            stop_making = True
                            break
                        fut = pool.submit(_generate_job, job)
                        active[fut] = job
                        next_job[0] += 1

                fill_workers()
                while active:
                    done, _pending = concurrent.futures.wait(
                        active.keys(), return_when=concurrent.futures.FIRST_COMPLETED
                    )
                    for fut in done:
                        s, style_name, idea, source = active.pop(fut)
                        try:
                            fut.result()
                        except Exception as e:
                            print(f"Error: generation failed for {style_name}: {e}", file=sys.stderr)
                            channel.log(f"Batch generation failed for {style_name}: {e}")
                            failed = True
                            fill_workers()
                            continue
                        _upload_one()
                        if not stop_making and next_job[0] < len(jobs):
                            fill_workers()
                    if not stop_making and next_job[0] < len(jobs):
                        fill_workers()
            if deadline and time.time() >= deadline:
                budget_reached = True
            channel.log(
                f"Batch finished: started {next_job[0]} of {len(jobs)} planned video(s) in "
                f"{(time.time() - started_at) / 60:.1f} min."
            )
            if budget_reached:
                msg = (f"Batch stopped cleanly at the time budget ({budget_min:.0f} min). "
                       "The next run continues.")
                print(msg)
                channel.log(msg)
    finally:
        try:
            import reel_maker
            _starts = reel_maker.browser_start_count()
            reel_maker.close_browser()
            if _starts:
                print(f"Headless Chrome opened {_starts} time(s) in this run.", flush=True)
                channel.log(f"Headless Chrome opened {_starts} time(s) in this run.")
        except Exception:
            pass
        release_lock()
    if budget_reached:
        return 0
    return 1 if failed else 0


def _install_cron():
    if not shutil.which("crontab"):
        raise channel.ChannelError("The 'crontab' command was not found on this computer.")
    lines = [l for l in channel._crontab_lines() if channel.CRON_MARKER not in l]
    root = shlex.quote(str(ROOT))
    py = shlex.quote(sys.executable)
    batch_job = (f"0 12 * * * cd {root} && {py} studio.py batch "
                 f">> {root}/cron.log 2>&1  {channel.CRON_MARKER}")
    auto_job = (f"*/30 * * * * cd {root} && {py} studio.py auto "
                f">> {root}/cron.log 2>&1  {channel.CRON_MARKER}")
    lines.append(batch_job)
    lines.append(auto_job)
    channel._write_crontab(lines)
    print("Cron jobs installed:")
    print("  - every day at 12:00: 'studio.py batch' makes the next 3 videos (one per series) and schedules them")
    print("  - every 30 minutes: 'studio.py auto' is a safety net and uploads waiting videos")
    print("The computer must be on and awake at 12:00 and when a video must be uploaded.")


def _uninstall_cron():
    lines = channel._crontab_lines()
    kept = [l for l in lines if channel.CRON_MARKER not in l]
    if len(kept) == len(lines):
        print("No mychannel cron job found.")
        return
    channel._write_crontab(kept)
    print("mychannel cron job removed.")


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="studio.py",
        description="Make AI shorts from settings.json and post them on schedule.",
    )
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("preview", help="Show settings, next idea and prompt (no API call).")
    p_gen = sub.add_parser("generate", help="Make video(s) and put them in ./queue.")
    p_gen.add_argument("--count", type=int, default=1, help="How many videos to make (default 1).")
    p_gen.add_argument("--dry-run", action="store_true", help="Show the prompt, do not call the API.")
    p_gen.add_argument("--style", choices=list(STYLES), help="Override the style in settings.json.")
    p_gen.add_argument("--images", help="Folder with scene1.jpg ... sceneN.jpg pictures to use instead of the free web picture service.")
    p_pc = sub.add_parser("pc-cards", help="Make today's PC Rig Notes cards in one batch with one shared Chrome.")
    p_pc.add_argument("--hours", type=float, help="How far ahead to fill PC slots (default rest of today).")
    p_pc.add_argument("--limit", type=int, default=60, help="Maximum PC cards to make in this run (default 60).")
    sub.add_parser("auto", help="Top up the queue, upload and schedule (for cron).")
    p_batch = sub.add_parser("batch", help="Make the next 3 videos (one per series) and schedule them (for cron at 12:00).")
    p_batch.add_argument("--dry-run", action="store_true", help="Show which slots and styles would be made.")
    p_batch.add_argument("--hours", type=float, help="How far ahead to fill slots (default batch_horizon_hours).")
    sub.add_parser("install-cron", help="Run 'batch' daily at 12:00 and 'auto' every 30 minutes.")
    sub.add_parser("uninstall-cron", help="Remove the cron job.")

    args = parser.parse_args(argv)
    if not args.cmd:
        parser.print_help()
        return 0
    try:
        if args.cmd == "preview":
            cmd_preview()
        elif args.cmd == "generate":
            if args.count < 1:
                raise channel.ChannelError("--count must be 1 or more.")
            cmd_generate(args.count, args.dry_run, style_name=args.style, images_dir=args.images)
        elif args.cmd == "pc-cards":
            return cmd_pc_cards(hours=args.hours, limit=args.limit)
        elif args.cmd == "auto":
            return cmd_auto()
        elif args.cmd == "batch":
            return cmd_batch(dry_run=args.dry_run, hours=args.hours)
        elif args.cmd == "install-cron":
            _install_cron()
        elif args.cmd == "uninstall-cron":
            _uninstall_cron()
    except channel.ChannelError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
