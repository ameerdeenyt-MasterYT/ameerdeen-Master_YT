#!/usr/bin/env python3
"""Rig Notes 13-second ranking-card Shorts for every PC video.

One static designed ranking card, 1080x1920, 13 seconds, no photos, no
voiceover: text, numbers and graphic design only. The card uses a dark
blue-purple background, a big title, gold/silver/bronze podium cards for
the top 3, compact rows for ranks 4-10, text-only brand badges, tied ranks
within ~3 FPS, a slow zoom-in, rows that appear from #10 up to #1, a soft
highlight sweep on the #1 card, a faint badge glow, a nearly opaque end
overlay with a follow button, and a small follow pill at the bottom-right.

Audio is an original slowed + reverbed phonk beat made locally (no voice).
Each video rotates the data set, accent theme, title form and Phonk track.
All FPS numbers come from Tom's Hardware's GPU Benchmarks Hierarchy 2026
(native rasterization, Ultra settings, no upscaling or frame generation).
"""

from __future__ import annotations

import base64
import html
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import wave
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
QUEUE_DIR = ROOT / "queue"
STATE_FILE = ROOT / "rig_notes_state.json"
_RENDER_LOCK = threading.Lock()
if str(ROOT / ".vendor") not in sys.path:
    sys.path.insert(0, str(ROOT / ".vendor"))

try:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
except Exception:  # pragma: no cover
    FFMPEG = shutil.which("ffmpeg") or ""

CHANNEL_NAME = "Rig Notes"
CHANNEL_HANDLE = "@Master_YT"
WIDTH = 1080
HEIGHT = 1920
FPS = 30
DURATION = 13.0
HOOK_SECONDS = 3.0
PC_MOTION_VERSION = 7  # Rig Notes look + phonk beat pulse
TIE_TOLERANCE = 3.0
SOURCE_LINE = "Source: Tom's Hardware GPU Benchmarks Hierarchy 2026"
SOURCE_URL = "https://www.tomshardware.com/reviews/gpu-hierarchy,4388.html"
RES_LABEL = {"1080p": "1080p", "1440p": "1440p", "4K": "4K"}

# Tom's Hardware GPU Benchmarks Hierarchy 2026: native rasterization, Ultra
# settings, average FPS, no upscaling and no frame generation.
GPU_FPS = {
    "1080p": [
        ("RTX 5090", "NVIDIA", 203.8),
        ("RTX 4090", "NVIDIA", 183.6),
        ("RTX 5080", "NVIDIA", 166.9),
        ("RX 7900 XTX", "AMD", 161.5),
        ("RTX 4080 Super", "NVIDIA", 158.9),
        ("RX 9070 XT", "AMD", 156.6),
        ("RTX 5070 Ti", "NVIDIA", 155.4),
        ("RX 7900 XT", "AMD", 145.4),
        ("RTX 4070 Ti Super", "NVIDIA", 141.2),
        ("RX 9070", "AMD", 140.9),
        ("RTX 5070", "NVIDIA", 132.6),
        ("RTX 4070 Super", "NVIDIA", 126.7),
        ("RX 9070 GRE", "AMD", 120.6),
        ("RX 7800 XT", "AMD", 118.4),
        ("RTX 4070", "NVIDIA", 111.5),
        ("RTX 5060 Ti 16GB", "NVIDIA", 105.2),
        ("RX 7700 XT", "AMD", 102.9),
        ("RTX 5060 Ti 8GB", "NVIDIA", 100.4),
        ("RX 9060 XT 16GB", "AMD", 98.3),
        ("RX 9060 XT 8GB", "AMD", 93.2),
        ("RTX 5060", "NVIDIA", 88.5),
        ("RX 7600", "AMD", 69.9),
    ],
    "1440p": [
        ("RTX 5090", "NVIDIA", 167.3),
        ("RTX 4090", "NVIDIA", 143.4),
        ("RTX 5080", "NVIDIA", 128.3),
        ("RX 7900 XTX", "AMD", 122.3),
        ("RTX 4080 Super", "NVIDIA", 118.6),
        ("RTX 5070 Ti", "NVIDIA", 116.8),
        ("RX 9070 XT", "AMD", 116.5),
        ("RX 7900 XT", "AMD", 108.0),
        ("RTX 4070 Ti Super", "NVIDIA", 104.0),
        ("RX 9070", "AMD", 104.0),
        ("RTX 5070", "NVIDIA", 96.4),
        ("RTX 4070 Super", "NVIDIA", 91.2),
        ("RX 9070 GRE", "AMD", 86.6),
        ("RX 7800 XT", "AMD", 84.7),
        ("RTX 4070", "NVIDIA", 77.8),
        ("RTX 5060 Ti 16GB", "NVIDIA", 73.4),
        ("RX 7700 XT", "AMD", 72.7),
        ("RTX 5060 Ti 8GB", "NVIDIA", 68.6),
        ("RX 9060 XT 16GB", "AMD", 67.3),
        ("RX 9060 XT 8GB", "AMD", 62.5),
        ("RTX 5060", "NVIDIA", 59.8),
        ("RX 7600", "AMD", 45.4),
    ],
    "4K": [
        ("RTX 5090", "NVIDIA", 110.8),
        ("RTX 4090", "NVIDIA", 89.1),
        ("RTX 5080", "NVIDIA", 77.4),
        ("RX 7900 XTX", "AMD", 70.6),
        ("RTX 4080 Super", "NVIDIA", 69.4),
        ("RTX 5070 Ti", "NVIDIA", 68.6),
        ("RX 9070 XT", "AMD", 65.8),
        ("RX 7900 XT", "AMD", 59.8),
        ("RTX 4070 Ti Super", "NVIDIA", 58.5),
        ("RX 9070", "AMD", 57.7),
        ("RTX 5070", "NVIDIA", 54.3),
        ("RTX 4070 Super", "NVIDIA", 49.2),
        ("RX 9070 GRE", "AMD", 46.3),
        ("RX 7800 XT", "AMD", 45.1),
        ("RTX 4070", "NVIDIA", 41.3),
        ("RTX 5060 Ti 16GB", "NVIDIA", 40.2),
        ("RX 7700 XT", "AMD", 38.0),
        ("RTX 5060 Ti 8GB", "NVIDIA", 28.1),
        ("RX 9060 XT 16GB", "AMD", 35.2),
        ("RX 9060 XT 8GB", "AMD", 29.7),
        ("RTX 5060", "NVIDIA", 21.8),
        ("RX 7600", "AMD", 18.4),
    ],
}

# Subtle blue-purple background themes. Same near-black base every time.
THEMES = [
    {
        "accent": "#8b9cff", "accent2": "#a78bfa",
        "glow1": "rgba(64,96,255,0.22)", "glow2": "rgba(124,58,237,0.20)",
        "btnA": "#4f46e5", "btnB": "#7c3aed",
    },
    {
        "accent": "#7dd3fc", "accent2": "#818cf8",
        "glow1": "rgba(34,120,255,0.20)", "glow2": "rgba(99,102,241,0.22)",
        "btnA": "#2563eb", "btnB": "#6d28d9",
    },
    {
        "accent": "#a5b4fc", "accent2": "#c084fc",
        "glow1": "rgba(79,70,229,0.22)", "glow2": "rgba(168,85,247,0.18)",
        "btnA": "#4338ca", "btnB": "#9333ea",
    },
]


def log(message: str) -> None:
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    print(f"[rig_notes {stamp}] {message}", flush=True)


def tied_rows(raw_rows: list[tuple[str, str, float]], tolerance: float = TIE_TOLERANCE) -> list[dict]:
    """Sort by FPS (high to low) and give tied ranks to cards within tolerance.

    A tie group starts at the fastest card in the group. Any card within
    `tolerance` FPS of that anchor shares the group's rank (for example T4).
    """
    ordered = sorted(raw_rows, key=lambda r: -float(r[2]))
    groups: list[list[tuple[str, str, float]]] = []
    for name, brand, fps in ordered:
        if groups and (float(groups[-1][0][2]) - float(fps)) <= tolerance:
            groups[-1].append((name, brand, fps))
        else:
            groups.append([(name, brand, fps)])
    out: list[dict] = []
    pos = 1
    for group in groups:
        label = ("T" if len(group) > 1 else "#") + str(pos)
        for name, brand, fps in group:
            out.append({
                "rank": label,
                "name": name,
                "brand": brand,
                "fps": float(fps),
                "fps_text": f"{float(fps):.1f}",
                "pos": pos,
            })
        pos += len(group)
    return out


def _titles(scope: str, res: str) -> list[str]:
    if scope == "nvidia":
        return [
            f"Best NVIDIA GPUs 2026 | {res} FPS Ranked #shorts",
            f"Top 10 NVIDIA GPUs by {res} FPS | 2026 #shorts",
            f"NVIDIA GPU Ranking: Best {res} Gaming Cards #shorts",
            f"NVIDIA GPUs Ranked: Best {res} Gaming FPS 2026 #shorts",
            f"Top NVIDIA GPUs for {res} Gaming | FPS List 2026 #shorts",
            f"Best NVIDIA Cards for {res} Gaming in 2026 #shorts",
            f"{res} GPU Ranking 2026: Top 10 NVIDIA GPUs #shorts",
            f"10 Best NVIDIA GPUs for {res} Gaming (2026 List) #shorts",
            f"Which {res} NVIDIA GPU Wins? Top 10 Ranked #shorts",
            f"2026 {res} NVIDIA GPU Tier List: Top 10 #shorts",
            f"Best {res} NVIDIA Gaming GPUs 2026 | Ranked #shorts",
            f"{res} FPS Chart: Top 10 NVIDIA GPUs in 2026 #shorts",
            f"NVIDIA {res} GPU Guide 2026 | Top 10 FPS #shorts",
            f"Top 10 NVIDIA Cards: {res} FPS Test 2026 #shorts",
            f"{res} Gaming: Top 10 NVIDIA GPUs Ranked 2026 #shorts",
            f"NVIDIA GPU List 2026 | Best {res} Gaming FPS #shorts",
            f"{res} NVIDIA FPS Ranking: Top 10 Cards #shorts",
            f"Which NVIDIA GPU Is Best for {res}? 2026 List #shorts",
            f"{res} GPU Benchmark 2026: 10 Best NVIDIA Cards #shorts",
            f"Ranked by {res} FPS: Top 10 NVIDIA GPUs in 2026 #shorts",
            f"NVIDIA GPU Buying Guide 2026: Best {res} Cards #shorts",
            f"{res} Gaming: Top 10 NVIDIA GPUs Ranked by FPS #shorts",
            f"Best NVIDIA GPU for {res} Gaming? 2026 Ranking #shorts",
            f"2026 NVIDIA GPU Tier List: Best {res} Cards Ranked #shorts",
            f"{res} FPS Test: Top 10 NVIDIA GPUs (2026) #shorts",
            f"Top 10 NVIDIA GPUs for {res} Gaming in 2026 #shorts",
            f"NVIDIA GPUs for {res}: 10 Best Cards Ranked (2026) #shorts",
            f"Best {res} NVIDIA GPU? Top 10 Ranked by FPS #shorts",
            f"{res} NVIDIA GPU Guide 2026: Top 10 Ranked #shorts",
            f"GPU Ranking 2026: 10 Best NVIDIA Cards for {res} #shorts",
            f"NVIDIA Top 10: Best {res} Gaming GPUs in 2026 #shorts",
            f"Which NVIDIA Card Wins {res}? 2026 Top 10 List #shorts",
            f"{res} FPS Ranking 2026: Best NVIDIA GPUs #shorts",
            f"10 Best NVIDIA GPUs for {res} (2026 Benchmark) #shorts",
            f"NVIDIA GPU Chart 2026: Top 10 for {res} Gaming #shorts",
            f"Best {res} Gaming GPUs 2026: NVIDIA Ranked #shorts",
        ]
    if scope == "amd":
        return [
            f"Best AMD GPUs 2026 | {res} FPS Ranked #shorts",
            f"Top 10 AMD GPUs by {res} FPS | 2026 #shorts",
            f"AMD GPU Ranking: Best {res} Gaming Cards #shorts",
            f"AMD GPUs Ranked: Best {res} Gaming FPS 2026 #shorts",
            f"Top AMD GPUs for {res} Gaming | FPS List 2026 #shorts",
            f"Best AMD Cards for {res} Gaming in 2026 #shorts",
            f"{res} GPU Ranking 2026: Top 10 AMD GPUs #shorts",
            f"10 Best AMD GPUs for {res} Gaming (2026 List) #shorts",
            f"Which {res} AMD GPU Wins? Top 10 Ranked #shorts",
            f"2026 {res} AMD GPU Tier List: Top 10 #shorts",
            f"Best {res} AMD Gaming GPUs 2026 | Ranked #shorts",
            f"{res} FPS Chart: Top 10 AMD GPUs in 2026 #shorts",
            f"AMD {res} GPU Guide 2026 | Top 10 FPS #shorts",
            f"Top 10 AMD Cards: {res} FPS Test 2026 #shorts",
            f"{res} Gaming: Top 10 AMD GPUs Ranked 2026 #shorts",
            f"AMD GPU List 2026 | Best {res} Gaming FPS #shorts",
            f"{res} AMD FPS Ranking: Top 10 Cards #shorts",
            f"Which AMD GPU Is Best for {res}? 2026 List #shorts",
            f"{res} GPU Benchmark 2026: 10 Best AMD Cards #shorts",
            f"Ranked by {res} FPS: Top 10 AMD GPUs in 2026 #shorts",
            f"AMD GPU Buying Guide 2026: Best {res} Cards #shorts",
            f"{res} Gaming: Top 10 AMD GPUs Ranked by FPS #shorts",
            f"Best AMD GPU for {res} Gaming? 2026 Ranking #shorts",
            f"2026 AMD GPU Tier List: Best {res} Cards Ranked #shorts",
            f"{res} FPS Test: Top 10 AMD GPUs (2026) #shorts",
            f"Top 10 AMD GPUs for {res} Gaming in 2026 #shorts",
            f"AMD GPUs for {res}: 10 Best Cards Ranked (2026) #shorts",
            f"Best {res} AMD GPU? Top 10 Ranked by FPS #shorts",
            f"{res} AMD GPU Guide 2026: Top 10 Ranked #shorts",
            f"GPU Ranking 2026: 10 Best AMD Cards for {res} #shorts",
            f"AMD Top 10: Best {res} Gaming GPUs in 2026 #shorts",
            f"Which AMD Card Wins {res}? 2026 Top 10 List #shorts",
            f"{res} FPS Ranking 2026: Best AMD GPUs #shorts",
            f"10 Best AMD GPUs for {res} (2026 Benchmark) #shorts",
            f"AMD GPU Chart 2026: Top 10 for {res} Gaming #shorts",
            f"Best {res} Gaming GPUs 2026: AMD Ranked #shorts",
        ]
    return [
        f"Best GPUs for Gaming 2026 | {res} FPS #shorts",
        f"Top 10 GPUs by {res} FPS | Gaming 2026 #shorts",
        f"{res} GPU Ranking: Best Gaming GPUs 2026 #shorts",
        f"GPU Tier List 2026: Best {res} Gaming Cards #shorts",
        f"Top 10 Gaming GPUs for {res} in 2026 #shorts",
        f"Best {res} Gaming GPUs Ranked | FPS 2026 #shorts",
        f"{res} GPU Ranking 2026: Top 10 Gaming GPUs #shorts",
        f"10 Best GPUs for {res} Gaming (2026 List) #shorts",
        f"Which {res} GPU Wins? Top 10 Ranked in 2026 #shorts",
        f"2026 {res} GPU Tier List: Top 10 Gaming Cards #shorts",
        f"Best {res} Gaming GPUs 2026 | Ranked by FPS #shorts",
        f"{res} FPS Chart: Top 10 GPUs in 2026 #shorts",
        f"GPU Guide 2026 | Top 10 Cards for {res} #shorts",
        f"Top 10 Gaming GPUs: {res} FPS Test 2026 #shorts",
        f"{res} Gaming GPU Ranking 2026 | Top 10 #shorts",
        f"Best GPUs for {res} Gaming | 2026 Ranking #shorts",
        f"{res} GPU FPS Ranking: Top 10 Cards 2026 #shorts",
        f"Which GPU Is Best for {res} Gaming? 2026 List #shorts",
        f"{res} GPU Benchmark 2026: 10 Best Gaming Cards #shorts",
        f"Ranked by {res} FPS: Top 10 Gaming GPUs in 2026 #shorts",
        f"GPU Buying Guide 2026: Best {res} Gaming Cards #shorts",
        f"{res} Gaming: Top 10 GPUs Ranked by FPS #shorts",
        f"Best GPU for {res} Gaming? 2026 Ranking #shorts",
        f"2026 GPU Tier List: Best {res} Gaming Cards Ranked #shorts",
        f"{res} FPS Test: Top 10 Gaming GPUs (2026) #shorts",
        f"Top 10 GPUs for {res} Gaming in 2026 #shorts",
        f"Gaming GPUs for {res}: 10 Best Cards Ranked (2026) #shorts",
        f"Best {res} Gaming GPU? Top 10 Ranked by FPS #shorts",
        f"{res} GPU Guide 2026: Top 10 Gaming Cards Ranked #shorts",
        f"GPU Ranking 2026: 10 Best Gaming Cards for {res} #shorts",
        f"Top 10 GPU List: Best {res} Gaming Cards in 2026 #shorts",
        f"Which Gaming GPU Wins {res}? 2026 Top 10 List #shorts",
        f"{res} FPS Ranking 2026: Best Gaming GPUs #shorts",
        f"10 Best Gaming GPUs for {res} (2026 Benchmark) #shorts",
        f"Graphics Card Chart 2026: Top 10 for {res} Gaming #shorts",
        f"Best {res} Gaming GPUs 2026: Top 10 Ranked #shorts",
    ]


def _cards() -> list[dict]:
    cards: list[dict] = []
    for scope in ("all", "nvidia", "amd"):
        for res in ("1080p", "1440p", "4K"):
            rows = GPU_FPS[res]
            if scope == "nvidia":
                rows = [r for r in rows if r[1] == "NVIDIA"]
            elif scope == "amd":
                rows = [r for r in rows if r[1] == "AMD"]
            rows = sorted(rows, key=lambda r: -float(r[2]))[:10]
            if len(rows) < 10:
                continue
            card_id = f"gpu_{res.lower().replace('p', '')}_{scope}"
            headline = {
                "all": "BEST GPUs FOR GAMING",
                "nvidia": "BEST NVIDIA GPUs",
                "amd": "BEST AMD GPUs",
            }[scope]
            lines = {
                "all": ("BEST GPUs", "FOR GAMING"),
                "nvidia": ("BEST NVIDIA", "GPUs FOR GAMING"),
                "amd": ("BEST AMD", "GPUs FOR GAMING"),
            }[scope]
            prefix = "gpu" if scope == "all" else scope
            cards.append({
                "id": f"{prefix}_{res}",
                "card_id": card_id,
                "scope": scope,
                "resolution": res,
                "headline": headline,
                "line1": lines[0],
                "line2": lines[1],
                "subtitle": f"{res} average FPS",
                "source": SOURCE_LINE,
                "prompt": "Which one are you running?",
                "button": f"FOLLOW {CHANNEL_HANDLE}",
                "pill": f"+ FOLLOW {CHANNEL_HANDLE}",
                "titles": _titles(scope, res),
                "raw": rows,
            })
    return cards


def _derived_cards() -> list[dict]:
    """More accurate GPU ranking cards from the same Tom's Hardware FPS data."""
    out = []
    by_res = {res: {name: float(fps) for name, _brand, fps in rows}
              for res, rows in GPU_FPS.items()}
    all_names = [name for name, _b, _f in GPU_FPS["1080p"]]
    brand_of = {name: brand for name, brand, _f in GPU_FPS["1080p"]}
    metrics = (
        ("avg3", "Overall", "1080p, 1440p and 4K average FPS",
         lambda n: (by_res["1080p"][n] + by_res["1440p"][n] + by_res["4K"][n]) / 3.0),
        ("avg1080_1440", "1080p + 1440p", "1080p and 1440p average FPS",
         lambda n: (by_res["1080p"][n] + by_res["1440p"][n]) / 2.0),
        ("avg1440_4k", "1440p + 4K", "1440p and 4K average FPS",
         lambda n: (by_res["1440p"][n] + by_res["4K"][n]) / 2.0),
    )
    for metric_id, res_label, subtitle, fn in metrics:
        for scope in ("all", "nvidia", "amd"):
            names = list(all_names)
            if scope == "nvidia":
                names = [n for n in names if brand_of[n] == "NVIDIA"]
            elif scope == "amd":
                names = [n for n in names if brand_of[n] == "AMD"]
            rows = [(n, brand_of[n], round(fn(n), 1)) for n in names]
            rows = sorted(rows, key=lambda r: -float(r[2]))[:10]
            if len(rows) < 10:
                continue
            prefix = "gpu" if scope == "all" else scope
            headline = {
                "all": "BEST GPUs FOR GAMING",
                "nvidia": "BEST NVIDIA GPUs",
                "amd": "BEST AMD GPUs",
            }[scope]
            lines = {
                "all": ("BEST GPUs", "FOR GAMING"),
                "nvidia": ("BEST NVIDIA", "GPUs FOR GAMING"),
                "amd": ("BEST AMD", "GPUs FOR GAMING"),
            }[scope]
            out.append({
                "id": f"{prefix}_{metric_id}",
                "card_id": f"{prefix}_{metric_id}",
                "scope": scope,
                "resolution": res_label,
                "headline": headline,
                "line1": lines[0],
                "line2": lines[1],
                "subtitle": subtitle,
                "source": SOURCE_LINE,
                "prompt": "Which one are you running?",
                "button": f"FOLLOW {CHANNEL_HANDLE}",
                "pill": f"+ FOLLOW {CHANNEL_HANDLE}",
                "titles": _titles(scope, res_label),
                "raw": rows,
            })
    return out


CARDS = _cards() + _derived_cards()


def hook_lines(video: dict) -> list[str]:
    """Big, short, accurate hook for the first seconds of the card."""
    res = video["resolution"]
    scope = video["scope"]
    who = {"all": "GPU", "nvidia": "NVIDIA GPU", "amd": "AMD GPU"}[scope]
    many = {"all": "GPUs", "nvidia": "NVIDIA GPUs", "amd": "AMD GPUs"}[scope]
    top = video["rows"][0]
    if res in ("1080p", "1440p", "4K"):
        first = f"WHICH {who} WINS AT {res}?"
        third = f"{top['name'].upper()} HITS {top['fps_text']} FPS"
    else:
        first = f"WHICH {who} WINS IN 2026?"
        third = f"{top['name'].upper()} HITS {top['fps_text']} AVG FPS"
    return [first, f"TOP 10 {many.upper()} RANKED", third]


def card_for_video(card: dict, day_ord: int, idx: int, title: str | None = None) -> dict:
    """Apply the per-video rotation (title, theme, music) and rank the rows."""
    titled = title or card["titles"][(day_ord + idx) % len(card["titles"])]
    ranked = tied_rows(card["raw"])
    video = {
        "id": card["id"],
        "title": titled,
        "scope": card["scope"],
        "resolution": card["resolution"],
        "headline": card["headline"],
        "line1": card["line1"],
        "line2": card["line2"],
        "subtitle": card["subtitle"],
        "source": card["source"],
        "prompt": card["prompt"],
        "button": card["button"],
        "pill": card["pill"],
        "rows": ranked,
        "theme": THEMES[(day_ord + idx) % len(THEMES)],
    }
    video["hook"] = hook_lines(video)
    return video


def build_description(card: dict, video: dict) -> str:
    res = card["resolution"]
    scope = card["scope"]
    if scope == "nvidia":
        intro = f"The 10 fastest NVIDIA GPUs for gaming in 2026, ranked by {res} average FPS."
    elif scope == "amd":
        intro = f"The 10 fastest AMD GPUs for gaming in 2026, ranked by {res} average FPS."
    else:
        intro = f"The 10 fastest GPUs for gaming in 2026, ranked by {res} average FPS."
    if res in ("Overall", "1080p + 1440p", "1440p + 4K"):
        intro = intro.replace(f"ranked by {res} average FPS", f"ranked by {res} average FPS")
        intro = intro.replace("in 2026, ranked by Overall average FPS",
                              "in 2026, ranked by average FPS across 1080p, 1440p and 4K")
        intro = intro.replace("in 2026, ranked by 1080p + 1440p average FPS",
                              "in 2026, ranked by average FPS across 1080p and 1440p")
        intro = intro.replace("in 2026, ranked by 1440p + 4K average FPS",
                              "in 2026, ranked by average FPS across 1440p and 4K")
    lines = [intro, ""]
    for r in video["rows"]:
        lines.append(f"{r['rank'].lstrip('#')}. {r['name']} ({r['brand']}) — {r['fps_text']} FPS")
    lines += [
        "",
        "Ties: cards within about 3 FPS share a tied rank. Tied ranks are within measurement noise.",
        f"Source: Tom's Hardware GPU Benchmarks Hierarchy 2026 — {res} Ultra average FPS, "
        "native rasterization (no upscaling, no frame generation). " 
        f"{SOURCE_URL}",
        "Music: original slowed + reverbed phonk beat made locally (no samples, no voice).",
        "Graphic made by me. Editing is automated with AI help.",
        f"#{'shorts'} #gpu #pcgaming #gpubenchmarks #pcbuild #RigNotes",
    ]
    return "\n".join(lines)


def build_pinned_comment(card: dict, video: dict) -> str:
    res = card["resolution"]
    scope = card["scope"]
    who = {"all": "GPUs", "nvidia": "NVIDIA GPUs", "amd": "AMD GPUs"}[scope]
    return (
        f"How this list was ranked: the top 10 {who} by {res} average FPS from Tom's Hardware's "
        "GPU Benchmarks Hierarchy 2026 (native rasterization, Ultra settings, multi-game average; "
        "no upscaling and no frame generation). Cards within about 3 FPS of each other share a tied "
        "rank because that gap is within measurement noise. "
        "Which one are you running in your PC? Comment your GPU below."
    )


def _html_escape_json(obj: dict) -> str:
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def _page_html(video: dict, meta: dict) -> str:
    data = {
        "headline": video["headline"],
        "line1": video["line1"],
        "line2": video["line2"],
        "subtitle": video["subtitle"],
        "source": video["source"],
        "prompt": video["prompt"],
        "button": video["button"],
        "pill": video["pill"],
        "rows": [{"rank": r["rank"], "name": r["name"], "brand": r["brand"], "fps": r["fps_text"],
                  "pos": r["pos"]}
                 for r in video["rows"]],
        "theme": video["theme"],
        "hook": [str(x) for x in (video.get("hook") or [])],
        "beat": float(meta.get("beat_seconds") or 0.72),
    }
    return _HTML.replace("__CARD__", _html_escape_json(data))


_HTML = r"""<!doctype html>
<html><head><meta charset="utf-8"><style>
html,body{margin:0;padding:0;background:#000;width:1080px;height:1920px;overflow:hidden}
canvas{display:block;width:1080px;height:1920px}
</style></head><body>
<canvas id="c" width="1080" height="1920"></canvas>
<script>
const C = __CARD__;
const W=1080, H=1920, DUR=13.0, HOOK_END=3.0, BEAT=Number(C.beat)||0.72;
let BEAT_PULSE=0;
const cv=document.getElementById('c'), ctx=cv.getContext('2d');
const FF='"DejaVu Sans","Liberation Sans",Arial,Helvetica,sans-serif';
function fnt(px,w){ return (w||800)+' '+px+'px '+FF; }
function clamp(v,a,b){ return Math.max(a,Math.min(b,v)); }
function ease(u){ u=clamp(u,0,1); return 1-Math.pow(1-u,3); }
function hexA(hex,a){ const h=hex.replace('#',''); return 'rgba('+parseInt(h.slice(0,2),16)+','+parseInt(h.slice(2,4),16)+','+parseInt(h.slice(4,6),16)+','+a+')'; }
function rr(x,y,w,h,r){ ctx.beginPath(); ctx.moveTo(x+r,y); ctx.lineTo(x+w-r,y); ctx.quadraticCurveTo(x+w,y,x+w,y+r); ctx.lineTo(x+w,y+h-r); ctx.quadraticCurveTo(x+w,y+h,x+w-r,y+h); ctx.lineTo(x+r,y+h); ctx.quadraticCurveTo(x,y+h,x,y+h-r); ctx.lineTo(x,y+r); ctx.quadraticCurveTo(x,y,x+r,y); ctx.closePath(); }
function fit(text,maxW,px,w){ let s=px; ctx.font=fnt(s,w); while(ctx.measureText(text).width>maxW && s>12){ s-=1; ctx.font=fnt(s,w); } return s; }
function radial(x,y,r,color){ const g=ctx.createRadialGradient(x,y,0,x,y,r); g.addColorStop(0,color); g.addColorStop(1,'rgba(0,0,0,0)'); ctx.fillStyle=g; ctx.fillRect(x-r,y-r,2*r,2*r); }
const METAL=[
 {border:'#f5c451', hi:'#ffe9a8', bg1:'#2a1f08', bg2:'#41300b', glow:'rgba(245,196,81,0.38)'},
 {border:'#cbd5e1', hi:'#f1f5f9', bg1:'#1b2130', bg2:'#2c3547', glow:'rgba(203,213,225,0.26)'},
 {border:'#e08a4a', hi:'#ffc79a', bg1:'#27180c', bg2:'#422610', glow:'rgba(224,138,74,0.30)'}
];
function brandColor(b){ b=(b||'').toLowerCase(); if(b.indexOf('nvidia')>=0) return '#7ed957'; if(b.indexOf('amd')>=0) return '#ff5c5c'; if(b.indexOf('intel')>=0) return '#5aa2ff'; return C.theme.accent; }
const RANK_TILE=[
 {a:'#ffe066', b:'#f5b400', txt:'#1a1200'},
 {a:'#f1f5f9', b:'#cbd5e1', txt:'#0f172a'},
 {a:'#fdba74', b:'#ea8a3c', txt:'#211205'}
];
const ROW_COLORS=['#ef4444','#fb7185','#ec4899','#3b82f6','#6366f1','#8b5cf6','#a855f7'];
function slantText(text, x, y, px, color, maxW){
  ctx.save(); let s=px; ctx.font=fnt(s,900);
  while(ctx.measureText(text).width*0.90>maxW && s>18){ s-=1; ctx.font=fnt(s,900); }
  ctx.translate(x,y); ctx.transform(1,0,-0.16,1,0,0); ctx.scale(0.92,1);
  ctx.fillStyle=color; ctx.textAlign='left'; ctx.textBaseline='alphabetic';
  ctx.fillText(text,0,0); ctx.restore();
}

function drawBackground(t){
  const g=ctx.createLinearGradient(0,0,W,H);
  g.addColorStop(0,'#04050b'); g.addColorStop(0.48,'#080a16'); g.addColorStop(1,'#070812');
  ctx.fillStyle=g; ctx.fillRect(-160,-160,W+320,H+320);
  radial(190, 150, 760, C.theme.glow1);
  radial(930, 1560, 820, C.theme.glow2);
  const lg=ctx.createLinearGradient(0,0,0,440);
  lg.addColorStop(0, hexA(C.theme.accent,0.07)); lg.addColorStop(1, hexA(C.theme.accent,0));
  ctx.fillStyle=lg; ctx.fillRect(-160,-160,W+320,600);
}

function drawHeader(){
  ctx.save(); ctx.textAlign='left'; ctx.textBaseline='alphabetic';
  ctx.fillStyle=hexA(C.theme.accent,0.95); ctx.font=fnt(23,800);
  ctx.fillText('RIG NOTES  \u2022  GPU BENCHMARK RANKING', 56, 76);
  slantText(C.line1, 56, 160, 86, '#ffffff', 966);
  slantText(C.line2, 56, 244, 86, C.theme.accent, 966);
  ctx.fillStyle=C.theme.accent2; ctx.beginPath(); ctx.arc(66, 280, 6, 0, Math.PI*2); ctx.fill();
  ctx.fillStyle='#c7d2e8'; ctx.font=fnt(26,800);
  ctx.fillText(String(C.subtitle).toUpperCase(), 84, 290);
  ctx.restore();
}

function drawBadge(text, leftX, topY, t, phase, h, fs){
  const col=brandColor(text);
  const bh=h||42, ff=fs||23;
  const pulse=0.5+0.5*Math.sin(2*Math.PI*0.5*t + phase);
  ctx.save(); ctx.font=fnt(ff,900); ctx.textAlign='left'; ctx.textBaseline='middle';
  const tw=ctx.measureText(text).width; const w=tw+32, r=Math.round(bh*0.28);
  ctx.shadowColor=hexA(col,0.75); ctx.shadowBlur=7+12*pulse;
  rr(leftX, topY, w, bh, r);
  const bg=ctx.createLinearGradient(leftX, topY, leftX+w, topY+bh);
  bg.addColorStop(0, hexA(col, 0.17+0.07*pulse)); bg.addColorStop(1, hexA(col, 0.07+0.04*pulse));
  ctx.fillStyle=bg; ctx.fill();
  ctx.shadowBlur=0;
  rr(leftX, topY, w, bh, r); ctx.lineWidth=2; ctx.strokeStyle=hexA(col, 0.62+0.30*pulse); ctx.stroke();
  ctx.fillStyle=col; ctx.fillText(text, leftX+16, topY+bh/2+1);
  ctx.restore();
  return w;
}

function drawPodiumCard(row, pos, x, y, w, h, metal, t, u){
  const eu=ease(u); if(eu<=0) return;
  const m=RANK_TILE[pos]||RANK_TILE[2];
  ctx.save(); ctx.globalAlpha=eu; ctx.translate(0,(1-eu)*26);
  ctx.save(); ctx.shadowColor=metal.glow; ctx.shadowBlur=40+22*BEAT_PULSE;
  rr(x,y,w,h,26);
  const bg=ctx.createLinearGradient(x,y,x+w,y+h); bg.addColorStop(0,metal.bg1); bg.addColorStop(1,metal.bg2);
  ctx.fillStyle=bg; ctx.fill(); ctx.restore();
  ctx.save(); rr(x,y,w,h,26); ctx.clip();
  const sh=ctx.createLinearGradient(0,y,0,y+90); sh.addColorStop(0,'rgba(255,255,255,0.12)'); sh.addColorStop(1,'rgba(255,255,255,0)');
  ctx.fillStyle=sh; ctx.fillRect(x,y,w,100); ctx.restore();
  rr(x+1.5,y+1.5,w-3,h-3,25); ctx.lineWidth=3; ctx.strokeStyle=metal.border; ctx.stroke();
  // Rank tile (left)
  const ts=104, tx=x+22, ty=y+(h-ts)/2;
  rr(tx,ty,ts,ts,20);
  const tg=ctx.createLinearGradient(tx,ty,tx+ts,ty+ts); tg.addColorStop(0,m.a); tg.addColorStop(1,m.b);
  ctx.save(); ctx.shadowColor=hexA(m.b,0.5); ctx.shadowBlur=14; ctx.fillStyle=tg; ctx.fill(); ctx.restore();
  rr(tx+2,ty+2,ts-4,ts-4,18); ctx.lineWidth=2; ctx.strokeStyle='rgba(255,255,255,0.35)'; ctx.stroke();
  ctx.textAlign='center'; ctx.textBaseline='middle';
  ctx.font=fnt(fit(row.rank, ts-18, 46, 900),900); ctx.fillStyle=m.txt;
  ctx.fillText(row.rank, tx+ts/2, ty+ts/2+2);
  // GPU name on the first line, brand badge on the second line, small data line
  const bx=tx+ts+20;
  const pw=214, ph=60, px=x+w-22-pw, py=y+30;
  const maxName=w-(bx-x)-pw-58;
  ctx.textAlign='left'; ctx.textBaseline='alphabetic';
  ctx.font=fnt(fit(row.name, maxName, 46, 900),900); ctx.fillStyle='#ffffff';
  ctx.fillText(row.name, bx, y+68);
  drawBadge(row.brand, bx, y+82, t, row.pos*0.9, 32, 18);
  ctx.font=fnt(19,700); ctx.fillStyle='rgba(255,255,255,0.56)';
  ctx.fillText(row.rank.charAt(0)==='T' ? 'Tied rank \u00b7 within ~3 FPS' : 'Average FPS \u00b7 Ultra, native raster', bx, y+156);
  // FPS pill (right)
  rr(px,py,pw,ph,16);
  const pg=ctx.createLinearGradient(px,py,px,py+ph); pg.addColorStop(0,'#ffe066'); pg.addColorStop(1,'#f5b400');
  ctx.save(); ctx.shadowColor='rgba(245,180,0,0.45)'; ctx.shadowBlur=16; ctx.fillStyle=pg; ctx.fill(); ctx.restore();
  ctx.textAlign='center'; ctx.textBaseline='middle'; ctx.fillStyle='#191300';
  ctx.font=fnt(fit(row.fps+' FPS', pw-24, 36, 900),900);
  ctx.fillText(row.fps+' FPS', px+pw/2, py+ph/2+2);
  ctx.textAlign='right'; ctx.textBaseline='alphabetic'; ctx.fillStyle='rgba(255,255,255,0.62)';
  ctx.font=fnt(20,800);
  const pct=Math.round(parseFloat(row.fps)/parseFloat(C.rows[0].fps)*100);
  ctx.fillText(pct+'% of #1', x+w-24, py+ph+28);
  ctx.restore();
}

function drawRow(row, pos, t, u){
  const eu=ease(u); if(eu<=0) return;
  const x=56, w=968, h=94, y=910+(pos-3)*104;
  ctx.save(); ctx.globalAlpha=eu; ctx.translate(0,(1-eu)*24);
  ctx.save(); ctx.shadowColor='rgba(0,0,0,0.45)'; ctx.shadowBlur=16; ctx.shadowOffsetY=7;
  rr(x,y,w,h,20);
  const bg=ctx.createLinearGradient(x,y,x+w,y+h); bg.addColorStop(0,'rgba(22,32,58,0.97)'); bg.addColorStop(1,'rgba(11,16,32,0.97)');
  ctx.fillStyle=bg; ctx.fill(); ctx.restore();
  rr(x,y,w,h,20); ctx.lineWidth=2; ctx.strokeStyle='rgba(139,156,255,0.22)'; ctx.stroke();
  // Colored rank tile
  const ts=66, tx=x+16, ty=y+14;
  const rc=ROW_COLORS[(pos-3)%ROW_COLORS.length];
  rr(tx,ty,ts,ts,16);
  const rg=ctx.createLinearGradient(tx,ty,tx+ts,ty+ts); rg.addColorStop(0,hexA(rc,0.95)); rg.addColorStop(1,hexA(rc,0.62));
  ctx.fillStyle=rg; ctx.fill();
  rr(tx+1.5,ty+1.5,ts-3,ts-3,14); ctx.lineWidth=1.5; ctx.strokeStyle='rgba(255,255,255,0.25)'; ctx.stroke();
  ctx.textAlign='center'; ctx.textBaseline='middle'; ctx.fillStyle='#ffffff';
  ctx.font=fnt(fit(row.rank, ts-12, 30, 900),900); ctx.fillText(row.rank, tx+ts/2, ty+ts/2+2);
  // GPU name, brand chip, small data line
  const nx=tx+ts+16;
  ctx.textAlign='left'; ctx.textBaseline='alphabetic';
  const ns=fit(row.name, 430, 32, 900);
  ctx.font=fnt(ns,900); ctx.fillStyle='#f4f7ff'; ctx.fillText(row.name, nx, y+42);
  const nw=ctx.measureText(row.name).width;
  drawBadge(row.brand, nx+nw+14, y+15, t, pos*0.7, 32, 17);
  ctx.textAlign='left'; ctx.font=fnt(19,700); ctx.fillStyle='rgba(255,255,255,0.50)';
  ctx.fillText(row.rank.charAt(0)==='T' ? 'Tied rank \u00b7 within ~3 FPS' : 'Average FPS \u00b7 Ultra, native raster', nx, y+76);
  // FPS pill (right)
  const pw=172, ph=44, px=x+w-20-pw, py=y+12;
  rr(px,py,pw,ph,12);
  const pg=ctx.createLinearGradient(px,py,px,py+ph); pg.addColorStop(0,'#ffe066'); pg.addColorStop(1,'#f5b400');
  ctx.fillStyle=pg; ctx.fill();
  ctx.textAlign='center'; ctx.textBaseline='middle'; ctx.fillStyle='#191300';
  ctx.font=fnt(fit(row.fps+' FPS', pw-18, 28, 900),900); ctx.fillText(row.fps+' FPS', px+pw/2, py+ph/2+1);
  ctx.textAlign='right'; ctx.textBaseline='alphabetic'; ctx.fillStyle='rgba(255,255,255,0.55)';
  ctx.font=fnt(18,800);
  const pct=Math.round(parseFloat(row.fps)/parseFloat(C.rows[0].fps)*100);
  ctx.fillText(pct+'% of #1', x+w-22, y+80);
  ctx.restore();
}

function drawSweep(t){
  const x=56, y=316, w=968, h=184;
  [3.55, 6.35].forEach(function(s){
    const u=(t-s)/0.95; if(u<0||u>1) return;
    ctx.save(); rr(x,y,w,h,26); ctx.clip();
    const a=Math.pow(Math.sin(Math.PI*u),1.2)*0.40;
    const px=x-150 + u*(w+300);
    ctx.translate(px, y+h/2); ctx.rotate(-0.42);
    const g=ctx.createLinearGradient(-95,0,95,0);
    g.addColorStop(0,'rgba(255,255,255,0)');
    g.addColorStop(0.5,'rgba(255,246,214,'+a+')');
    g.addColorStop(1,'rgba(255,255,255,0)');
    ctx.fillStyle=g; ctx.fillRect(-95,-h,190,h*2);
    ctx.restore();
  });
}

function drawPrompt(){
  ctx.save();
  const text=C.prompt+'  \u00b7  Comment it';
  const fs=fit(text, 760, 25, 800); ctx.font=fnt(fs,800);
  ctx.textAlign='left'; ctx.textBaseline='middle';
  const tw=ctx.measureText(text).width, w=tw+76, h=48, x=540-w/2, y=1640;
  rr(x,y,w,h,24); ctx.fillStyle='rgba(13,19,38,0.94)'; ctx.fill();
  rr(x,y,w,h,24); ctx.lineWidth=2; ctx.strokeStyle=hexA(C.theme.accent,0.55); ctx.stroke();
  ctx.fillStyle='#e7efff'; ctx.fillText(text, x+38, y+h/2+1);
  ctx.restore();
}

function drawFooter(){
  ctx.save(); ctx.textAlign='left'; ctx.textBaseline='alphabetic';
  ctx.fillStyle='#94a3c4'; ctx.font=fnt(20,700);
  ctx.fillText('Ties: cards within ~3 FPS share a tied rank.', 56, 1726);
  ctx.fillText('Tied ranks are within measurement noise.', 56, 1752);
  ctx.fillStyle='#7c8bb0'; ctx.font=fnt(20,700);
  ctx.fillText(C.source, 56, 1784);
  ctx.restore();
}

function drawPill(t){
  ctx.save(); ctx.font=fnt(24,900); ctx.textBaseline='middle'; ctx.textAlign='left';
  const tw=ctx.measureText(C.pill).width; const w=tw+44, h=56;
  const x=1024-w, y=1810;
  const pulse=0.5+0.5*Math.sin(2*Math.PI*0.5*t);
  ctx.shadowColor=hexA(C.theme.accent,0.55); ctx.shadowBlur=8+8*pulse;
  rr(x,y,w,h,28);
  const g=ctx.createLinearGradient(x,y,x+w,y+h); g.addColorStop(0,'rgba(13,17,36,0.96)'); g.addColorStop(1,'rgba(8,11,24,0.96)');
  ctx.fillStyle=g; ctx.fill(); ctx.shadowBlur=0;
  rr(x,y,w,h,28); ctx.lineWidth=2; ctx.strokeStyle=hexA(C.theme.accent,0.55+0.30*pulse); ctx.stroke();
  ctx.fillStyle='#ffffff'; ctx.fillText(C.pill, x+22, y+h/2+1);
  ctx.restore();
}

function drawOverlay(t){
  const u=clamp((t-8.0)/0.35,0,1); const e=ease(u); if(e<=0) return;
  ctx.save();
  ctx.fillStyle='rgba(4,6,15,'+(0.997*e)+')'; ctx.fillRect(0,0,W,H);
  ctx.globalAlpha=e;
  radial(540, 760, 640, hexA(C.theme.accent,0.14));
  ctx.textAlign='center'; ctx.textBaseline='alphabetic';
  ctx.fillStyle=C.theme.accent; ctx.font=fnt(28,800); ctx.fillText('RIG NOTES', 540, 700);
  const ps=fit(C.prompt, 940, 68, 900);
  ctx.fillStyle='#ffffff'; ctx.font=fnt(ps,900); ctx.fillText(C.prompt, 540, 888);
  const pulse=1+0.015*Math.sin(2*Math.PI*0.6*t);
  const bw=660, bh=136, bx=540-bw/2, by=1004;
  ctx.save(); ctx.translate(540, by+bh/2); ctx.scale(pulse,pulse); ctx.translate(-540, -(by+bh/2));
  ctx.shadowColor=hexA(C.theme.accent2,0.6); ctx.shadowBlur=44;
  rr(bx,by,bw,bh,68);
  const bg=ctx.createLinearGradient(bx,by,bx+bw,by+bh); bg.addColorStop(0,C.theme.btnA); bg.addColorStop(1,C.theme.btnB);
  ctx.fillStyle=bg; ctx.fill(); ctx.shadowBlur=0;
  rr(bx+2,by+2,bw-4,bh-4,66); ctx.lineWidth=2; ctx.strokeStyle='rgba(255,255,255,0.35)'; ctx.stroke();
  ctx.fillStyle='#ffffff'; ctx.textAlign='center'; ctx.textBaseline='middle';
  ctx.font=fnt(fit(C.button, bw-70, 52, 900),900); ctx.fillText(C.button, 540, by+bh/2+2);
  ctx.restore();
  ctx.textAlign='center'; ctx.textBaseline='alphabetic'; ctx.fillStyle='#93a0bf'; ctx.font=fnt(28,600);
  ctx.fillText('New GPU ranking cards every day', 540, 1220);
  ctx.restore();
}

function drawHook(t){
  if(t>=HOOK_END) return;
  const lines=C.hook||[]; if(!lines.length) return;
  const fade=clamp((HOOK_END-t)/0.25,0,1);
  const pop=ease(clamp(t/0.16,0,1));
  const sc=0.90+0.10*pop;
  const padX=46, padY=44, gap=18;
  const baseSizes=[58, 78, 64];
  const cols=['#ffffff', '#FFE45C', '#FFE45C'];
  ctx.save();
  ctx.globalAlpha=fade;
  ctx.translate(540, 800); ctx.scale(sc, sc); ctx.translate(-540, -800);
  const laid=[]; let h=padY*2;
  for(let i=0;i<lines.length;i++){
    const px=baseSizes[Math.min(i, baseSizes.length-1)];
    const s=fit(lines[i], 916, px, 900);
    laid.push({text:lines[i], px:s});
    h+=s+(i?gap:0);
  }
  const bw=1008, bx=36, by=800-h/2;
  ctx.save();
  ctx.shadowColor=hexA(C.theme.accent,0.55); ctx.shadowBlur=46+18*BEAT_PULSE;
  rr(bx,by,bw,h,36);
  const bg=ctx.createLinearGradient(bx,by,bx+bw,by+h);
  bg.addColorStop(0,'rgba(5,7,18,0.94)'); bg.addColorStop(1,'rgba(12,17,38,0.94)');
  ctx.fillStyle=bg; ctx.fill();
  ctx.restore();
  rr(bx+2,by+2,bw-4,h-4,34); ctx.lineWidth=4; ctx.strokeStyle='#FFE45C'; ctx.stroke();
  let y=by+padY;
  ctx.textAlign='center'; ctx.textBaseline='top'; ctx.lineJoin='round';
  for(let i=0;i<laid.length;i++){
    const ln=laid[i];
    const slide=(1-ease(clamp((t-0.05*i)/0.20,0,1)))*34;
    ctx.font=fnt(ln.px,900);
    ctx.save();
    ctx.translate(540, y+slide);
    ctx.lineWidth=Math.max(8, ln.px*0.16); ctx.strokeStyle='rgba(0,0,0,0.92)';
    ctx.strokeText(ln.text,0,0);
    ctx.fillStyle=cols[Math.min(i, cols.length-1)];
    ctx.fillText(ln.text,0,0);
    ctx.restore();
    y+=ln.px+(i<laid.length-1?gap:0);
  }
  ctx.restore();
}

function drawAt(t){
  ctx.setTransform(1,0,0,1,0,0); ctx.globalAlpha=1; ctx.globalCompositeOperation='source-over';
  ctx.clearRect(0,0,W,H);
  const bp=Math.pow(1-((t/BEAT)%1),3);
  BEAT_PULSE=bp;
  const z=(1 + 0.035*clamp(t/DUR,0,1)) * (1 + 0.012*bp);
  ctx.save();
  ctx.translate(540,960); ctx.scale(z,z); ctx.translate(-540,-960);
  drawBackground(t); drawHeader();
  const rows=C.rows;
  for(let pos=9; pos>=3; pos--){
    const at=0.40+(9-pos)*0.30;
    drawRow(rows[pos], pos, t, (t-at)/0.27);
  }
  drawPodiumCard(rows[2], 2, 56, 708, 968, 184, METAL[2], t, (t-(0.40+(9-2)*0.30))/0.27);
  drawPodiumCard(rows[1], 1, 56, 512, 968, 184, METAL[1], t, (t-(0.40+(9-1)*0.30))/0.27);
  drawPodiumCard(rows[0], 0, 56, 316, 968, 184, METAL[0], t, (t-(0.40+(9-0)*0.30))/0.27);
  drawSweep(t);
  drawPrompt();
  drawFooter();
  ctx.restore();
  if(bp>0.01){ ctx.save(); ctx.fillStyle='rgba(190,205,255,'+(0.020*bp)+')'; ctx.fillRect(0,0,W,H); ctx.restore(); }
  if(t>=8.0) drawOverlay(t);
  drawPill(t);
  drawHook(t);
}
window.drawAt = drawAt;
drawAt(0);
</script></body></html>"""


def subprocess_run(args: list[str]) -> None:
    proc = subprocess.run(args, capture_output=True, text=True)
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout or "").strip()[-1200:]
        raise RuntimeError(f"ffmpeg failed ({proc.returncode}): {tail}")


def _render_frames(video: dict, meta: dict, work: Path, thumbnail_out: Path | None) -> int:
    """Draw every animation frame with the shared headless Chrome and save PNGs."""
    import reel_maker
    _proc, cdp, _profile = reel_maker.get_browser()
    page = work / "card.html"
    page.write_text(_page_html(video, meta), encoding="utf-8")
    total = int(round(DURATION * FPS))
    thumb_t = 5.8
    thumb_frame = int(round(thumb_t * FPS))
    cdp.call("Page.enable")
    cdp.call("Runtime.enable")
    cdp.call("Emulation.setDeviceMetricsOverride", {
        "width": WIDTH, "height": HEIGHT, "deviceScaleFactor": 1, "mobile": False,
    })
    try:
        cdp.call("Page.navigate", {"url": page.as_uri()})
        deadline = time.time() + 30
        while time.time() < deadline:
            try:
                if cdp.evaluate("document.readyState") == "complete":
                    break
            except Exception:
                pass
            time.sleep(0.1)
        try:
            cdp.evaluate("document.fonts.ready.then(() => true)", await_promise=True, timeout=10)
        except Exception:
            pass
        for f in range(total):
            t = f / float(FPS)
            cdp.evaluate(f"drawAt({t:.5f}); true")
            shot = cdp.call("Page.captureScreenshot", {
                "format": "png", "fromSurface": True,
                "clip": {"x": 0, "y": 0, "width": WIDTH, "height": HEIGHT, "scale": 1},
            }, timeout=40)
            data = base64.b64decode(shot["data"])
            if len(data) < 10_000:
                raise RuntimeError("Ranking card screenshot is empty.")
            (work / f"frame-{f:04d}.png").write_bytes(data)
            if thumbnail_out is not None and f == thumb_frame:
                thumbnail_out.parent.mkdir(parents=True, exist_ok=True)
                thumbnail_out.write_bytes(data)
            if f and f % 90 == 0:
                log(f"Rendered {f}/{total} frames for {meta['id']}.")
    finally:
        try:
            cdp.call("Emulation.clearDeviceMetricsOverride")
        except Exception:
            pass
    if thumbnail_out is not None and not thumbnail_out.exists():
        shutil.copyfile(work / "frame-0000.png", thumbnail_out)
    return total


def _phonk_timing(idx: int, day_ord: int, variant: int | None = None) -> tuple[float, float]:
    """Beat length in seconds and BPM of the slowed + reverbed phonk track."""
    n = int(variant) if variant is not None else (day_ord * 97 + idx)
    bpm = 104.0 + float((n * 5) % 23) * 2.0
    slow = (0.80, 0.83, 0.86, 0.89, 0.92)[n % 5]
    atempo = 0.93 + float(n % 5) * 0.01
    out_bpm = bpm * slow * atempo
    return 60.0 / out_bpm, out_bpm


def _make_audio(idx: int, day_ord: int, work: Path, variant: int | None = None) -> Path:
    """Original slowed + reverbed phonk beat (no samples, no voice).
    Every PC video gets its own tempo, key, drum pattern and reverb settings."""
    from reel_maker_edits import write_phonk
    if not FFMPEG:
        raise RuntimeError("ffmpeg is not available.")
    raw = work / "phonk_raw.wav"
    n = int(variant) if variant is not None else (day_ord * 97 + idx)
    bpm = 104.0 + float((n * 5) % 23) * 2.0
    root = 20 + (n * 7) % 12
    seed = 1000 + n
    write_phonk(raw, bpm, root, seed, seconds=22.0)
    slow = (0.80, 0.83, 0.86, 0.89, 0.92)[n % 5]
    atempo = 0.93 + float(n % 5) * 0.01
    delay1 = 60 + (n * 13) % 55
    delay2 = delay1 * 2
    lowpass = 5000 + (n * 137) % 1800
    af = (
        f"asetrate=32000*{slow:.2f},aresample=44100,atempo={atempo:.2f},"
        f"aecho=0.82:0.88:{delay1}|{delay2}:0.32|0.20,"
        f"lowpass=f={lowpass},"
        "afade=t=in:st=0:d=0.08,"
        "afade=t=out:st=12.05:d=0.95,"
        "volume=1.65,alimiter=limit=0.92"
    )
    out = work / "phonk_slowed.wav"
    subprocess_run([
        FFMPEG, "-y", "-loglevel", "error", "-i", str(raw), "-af", af,
        "-t", f"{DURATION:.2f}", "-ar", "44100", "-ac", "2", "-c:a", "pcm_s16le", str(out),
    ])
    if not out.exists() or out.stat().st_size < 10_000:
        raise RuntimeError("Slowed phonk audio was not created.")
    return out


def _encode(frames: int, audio_wav: Path, out_mp4: Path, work: Path) -> None:
    if not FFMPEG:
        raise RuntimeError("ffmpeg is not available.")
    tmp = out_mp4.with_name(out_mp4.stem + ".part.mp4")
    subprocess_run([
        FFMPEG, "-y", "-loglevel", "error",
        "-framerate", str(FPS), "-start_number", "0", "-i", str(work / "frame-%04d.png"),
        "-i", str(audio_wav),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
        "-r", str(FPS),
        "-c:a", "aac", "-b:a", "160k",
        "-t", f"{DURATION:.2f}", "-movflags", "+faststart", str(tmp),
    ])
    if not tmp.exists() or tmp.stat().st_size < 120_000:
        raise RuntimeError("Ranking card video was not created.")
    tmp.replace(out_mp4)


def _probe_seconds(path: Path) -> float:
    proc = subprocess.run([FFMPEG, "-i", str(path)], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", (proc.stderr or ""))
    if not m:
        return 0.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def build_video(card: dict, idx: int, day_ord: int, out_mp4: Path,
                thumbnail_out: Path | None = None, phonk_seq: int | None = None,
                title: str | None = None) -> dict:
    """Build one 13-second Rig Notes ranking-card Short."""
    started = time.time()
    video = card_for_video(card, day_ord, idx, title=title)
    hook = list(video.get("hook") or [])
    beat_seconds, out_bpm = _phonk_timing(idx, day_ord, phonk_seq)
    meta = {
        "id": card["id"],
        "title": video["title"],
        "description": build_description(card, video),
        "pinned_comment": build_pinned_comment(card, video),
        "rows": video["rows"],
        "hook": hook,
        "beat_seconds": round(beat_seconds, 4),
        "phonk_bpm": round(out_bpm, 1),
    }
    work = Path(tempfile.mkdtemp(prefix=f"rig-notes-{card['id']}-"))
    try:
        log(f"Rendering ranking card: {video['title']} ({len(video['rows'])} rows)")
        if hook:
            log(f"Hook caption: {len(hook)} big line(s) for the first {HOOK_SECONDS:.1f}s.")
        log(f"Phonk beat: {out_bpm:.1f} BPM, pulse every {beat_seconds:.2f}s.")
        frames = _render_frames(video, meta, work, thumbnail_out)
        audio = _make_audio(idx, day_ord, work, variant=phonk_seq)
        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        _encode(frames, audio, out_mp4, work)
        seconds = _probe_seconds(out_mp4)
        if abs(seconds - DURATION) > 0.6:
            raise RuntimeError(f"Video length is {seconds:.2f}s, expected {DURATION:.0f}s.")
        return {
            "id": card["id"],
            "title": video["title"],
            "description": meta["description"],
            "pinned_comment": meta["pinned_comment"],
            "seconds": round(seconds, 2),
            "size": out_mp4.stat().st_size,
            "took_seconds": round(time.time() - started, 1),
            "rows": [{"rank": r["rank"], "name": r["name"], "brand": r["brand"], "fps": r["fps_text"]}
                     for r in video["rows"]],
            "hook": hook,
            "music": f"original slowed + reverbed phonk #{phonk_seq if phonk_seq is not None else (day_ord * 97 + idx)} (no voice)",
            "phonk_seq": int(phonk_seq) if phonk_seq is not None else (day_ord * 97 + idx),
            "phonk_bpm": round(out_bpm, 1),
        }
    finally:
        shutil.rmtree(work, ignore_errors=True)


def load_state() -> dict:
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data.setdefault("days", {})
            return data
    except (OSError, json.JSONDecodeError):
        pass
    return {"days": {}}


def save_state(state: dict) -> None:
    for old in sorted(state.get("days", {}))[:-20]:
        state["days"].pop(old, None)
    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(STATE_FILE)


def _queue_video(meta: dict, mp4: Path, thumb: Path, slot_text: str = "") -> Path:
    QUEUE_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    path = QUEUE_DIR / f"pc_rig-{meta['id']}-{stamp}.mp4"
    tmp = path.with_suffix(".mp4.part")
    shutil.copyfile(mp4, tmp)
    tmp.replace(path)
    thumb_name = f"pc_rig-{meta['id']}-{stamp}-cover.png"
    shutil.copyfile(thumb, QUEUE_DIR / thumb_name)
    tags = ["GPU", "GPU benchmarks", "GPU tier list", "PC gaming", "PC build", "NVIDIA", "AMD",
            "FPS", "1080p", "1440p", "4K", "ranking", "Rig Notes", "shorts"]
    qmeta = {
        "title": meta["title"][:100],
        "description": meta["description"][:5000],
        "tags": tags[:20],
        "category_id": "28",
        "made_for_kids": False,
        "idea": meta["title"],
        "style": "pc_rig_notes",
        "slot": slot_text,
        "follow_handle": CHANNEL_HANDLE,
        "phonk_version": 2,
        "phonk_seq": meta.get("phonk_seq"),
        "phonk_bpm": meta.get("phonk_bpm"),
        "motion_version": PC_MOTION_VERSION,
        "hook_version": 1,
        "hook_caption": True,
        "hook": meta.get("hook") or [],
        "quality_mode": True,
        "thumbnail": thumb_name,
        "rig_notes": {
            "channel": CHANNEL_NAME,
            "handle": CHANNEL_HANDLE,
            "seconds": DURATION,
            "music": meta.get("music") or "original slowed + reverbed phonk (no voice)",
            "source": SOURCE_LINE,
            "pinned_comment": meta["pinned_comment"],
            "rows": meta["rows"],
        },
    }
    path.with_name(path.name + ".json").write_text(
        json.dumps(qmeta, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return path


def _used_titles() -> set[str]:
    """Titles already used by Rig Notes cards (saved state, queue, channel state)."""
    used = set()
    for rec in (load_state().get("days") or {}).values():
        for t in (rec.get("titles") or []):
            s = str(t or "").strip().lower()
            if s:
                used.add(s)
    for qmeta in QUEUE_DIR.glob("*.json"):
        try:
            meta = json.loads(qmeta.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        s = str(meta.get("title") or "").strip().lower()
        if s:
            used.add(s)
    for fname, keys in (("state.json", ("scheduled",)), ("studio_state.json", ("used",))):
        try:
            data = json.loads((ROOT / fname).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if fname == "state.json":
            for entry in (data.get("scheduled") or {}).values():
                s = str(entry.get("title") or "").strip().lower()
                if s:
                    used.add(s)
        else:
            for t in (data.get("used") or {}).get("pc_rig_notes", []) or []:
                s = str(t or "").strip().lower()
                if s:
                    used.add(s)
    return used


def _ordered_cards_for_slot(order: list[dict], slot=None, base_idx: int = 0) -> list[dict]:
    """Order cards for a slot. Evening peak slots use NVIDIA ranking cards
    first because NVIDIA GPU lists get the most views. Off-peak slots use
    all-brand and AMD cards first to save NVIDIA cards for peak hours."""
    prime = slot is not None and 16 <= int(slot.hour) < 22
    scopes = ("nvidia", "all", "amd") if prime else ("all", "amd", "nvidia")
    out: list[dict] = []
    for scope in scopes:
        group = [c for c in order if c.get("scope") == scope]
        if group:
            shift = int(base_idx) % len(group)
            group = group[shift:] + group[:shift]
        out.extend(group)
    return out


def queue_for_slot(slot=None) -> Path:
    """Make one new Rig Notes card for a posting slot and put it in the queue.
    Never repeats a title that was already used. Runs one card at a time."""
    now = datetime.now(timezone.utc)
    day = now.date().isoformat()
    day_ord = now.date().toordinal()
    base_idx = ((slot.hour * 60 + slot.minute) if slot is not None
                else (now.hour * 60 + now.minute))
    with _RENDER_LOCK:
        used = _used_titles()
        state = load_state()
        rec = state.setdefault("days", {}).setdefault(day, {"count": 0, "titles": []})
        # A new phonk track number for every PC video, so the music always changes.
        phonk_seq = int(state.get("phonk_seq") or 0) + 1
        state["phonk_seq"] = phonk_seq
        order = CARDS[day_ord % len(CARDS):] + CARDS[:day_ord % len(CARDS)]
        order = _ordered_cards_for_slot(order, slot, base_idx)
        # Try every (card, title) pair. Evening peak slots try the best
        # NVIDIA cards first; off-peak slots keep those titles for later.
        for c_pos, card in enumerate(order):
            n_titles = len(card["titles"])
            for t_off in range(n_titles):
                t_idx = (day_ord + base_idx + t_off) % n_titles
                idx = base_idx + c_pos
                video = card_for_video(card, day_ord, idx)
                video["title"] = card["titles"][t_idx]
                title_key = video["title"].strip().lower()
                if title_key in used:
                    continue
                log(f"Making Rig Notes video: {video['title']}")
                tmp = Path(tempfile.mkdtemp(prefix="rig-notes-out-"))
                try:
                    mp4 = tmp / f"{card['id']}.mp4"
                    thumb = tmp / f"{card['id']}-cover.png"
                    info = build_video(card, idx, day_ord, mp4, thumb, phonk_seq=phonk_seq,
                                       title=video["title"])
                    slot_text = slot.isoformat(timespec="seconds") if slot is not None else ""
                    queued = _queue_video(info, mp4, thumb, slot_text=slot_text)
                    rec["count"] = int(rec.get("count") or 0) + 1
                    rec.setdefault("titles", []).append(info["title"])
                    save_state(state)
                    log(
                        f"Done: {info['title']} • {info['seconds']}s • "
                        f"{round(info['size'] / 1_000_000, 1)} MB • {info['took_seconds']}s build • "
                        f"{queued.name}"
                    )
                    return queued
                except Exception:
                    raise
                finally:
                    shutil.rmtree(tmp, ignore_errors=True)
    raise RuntimeError("No unused Rig Notes card is left; no duplicate PC video was made.")


def fill(limit: int = 9, out_dir: Path | None = None) -> int:
    """Make up to `limit` Rig Notes ranking-card PC videos today and queue them."""
    day = datetime.now(timezone.utc).date().isoformat()
    day_ord = datetime.now(timezone.utc).date().toordinal()
    state = load_state()
    rec = state.setdefault("days", {}).setdefault(day, {"count": 0, "titles": []})
    remaining = max(0, int(limit) - int(rec.get("count") or 0))
    if remaining <= 0:
        log(f"Daily Rig Notes video limit reached ({rec.get('count')}/{limit}). Skipping.")
        return 0
    in_use = {str(t).strip().lower() for t in (rec.get("titles") or []) if str(t).strip()}
    for qmeta in QUEUE_DIR.glob("*.json"):
        try:
            meta = json.loads(qmeta.read_text(encoding="utf-8"))
            qt = str(meta.get("title") or "").strip().lower()
        except (OSError, json.JSONDecodeError):
            continue
        if not qt:
            continue
        m = re.search(r"-(20\d{6})-", qmeta.name)
        qday = ""
        if m:
            d = m.group(1)
            qday = f"{d[:4]}-{d[4:6]}-{d[6:8]}"
        if not qday:
            try:
                qday = datetime.fromtimestamp(qmeta.stat().st_mtime, timezone.utc).date().isoformat()
            except OSError:
                qday = ""
        if qday == day:
            in_use.add(qt)
    made = 0
    # Change the start point each day so the upload order rotates.
    start = day_ord % len(CARDS)
    order = CARDS[start:] + CARDS[:start]
    for idx, card in enumerate(order):
        if made >= remaining:
            break
        video = card_for_video(card, day_ord, idx)
        title_key = video["title"].strip().lower()
        if title_key in in_use:
            log(f"Skipping duplicate Rig Notes video: {video['title']}")
            continue
        log(f"Making Rig Notes video: {video['title']}")
        tmp = Path(tempfile.mkdtemp(prefix="rig-notes-out-"))
        try:
            mp4 = tmp / f"{card['id']}.mp4"
            thumb = tmp / f"{card['id']}-cover.png"
            info = build_video(card, idx, day_ord, mp4, thumb)
            if out_dir is not None:
                out_dir.mkdir(parents=True, exist_ok=True)
                keep_mp4 = out_dir / f"{card['id']}.mp4"
                keep_thumb = out_dir / f"{card['id']}-cover.png"
                shutil.copyfile(mp4, keep_mp4)
                shutil.copyfile(thumb, keep_thumb)
                (out_dir / f"{card['id']}-text.json").write_text(
                    json.dumps({
                        "title": info["title"],
                        "description": info["description"],
                        "pinned_comment": info["pinned_comment"],
                    }, indent=2, ensure_ascii=False),
                    encoding="utf-8",
                )
                info["path"] = str(keep_mp4)
            else:
                queued = _queue_video(info, mp4, thumb)
                info["path"] = str(queued)
                rec["count"] = int(rec.get("count") or 0) + 1
                rec.setdefault("titles", []).append(info["title"])
                save_state(state)
                in_use.add(title_key)
            made += 1
            log(
                f"Done: {info['title']} • {info['seconds']}s • "
                f"{round(info['size'] / 1_000_000, 1)} MB • {info['took_seconds']}s build • "
                f"{Path(info['path']).name}"
            )
        except Exception as exc:
            log(f"Failed to make '{video['title']}': {exc}")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    log(f"Rig Notes PC videos finished with {made} video(s).")
    return made


def main(argv: list[str]) -> int:
    limit = 9
    out_dir = None
    args = argv[1:]
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--limit" and i + 1 < len(args):
            try:
                limit = int(args[i + 1])
            except ValueError:
                pass
            i += 2
            continue
        if a == "--out" and i + 1 < len(args):
            out_dir = Path(args[i + 1])
            i += 2
            continue
        i += 1
    try:
        fill(limit=limit, out_dir=out_dir)
        return 0
    except Exception as exc:
        log(f"Rig Notes video error: {exc}")
        return 1
    finally:
        try:
            import reel_maker
            reel_maker.close_browser()
        except Exception:
            pass


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
