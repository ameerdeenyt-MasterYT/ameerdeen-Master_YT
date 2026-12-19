#!/usr/bin/env python3
"""Make fast PC edit Shorts with Reel Maker's Data/Explainer edit mode.

Reel Maker's edit mode (https://reel-maker-jr.web.app/#/data) cuts photos on a
beat with Phonk music and jump-pop/glow effects. It needs no AI script credits.
This module renders PC-part cards, fills the edit sheet, builds the video in a
temporary headless Chrome, and puts the MP4 in the upload queue.
"""

from __future__ import annotations

import array
import base64
import html
import json
import math
import os
import re
import shutil
import sys
import tempfile
import time
import wave
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
QUEUE_DIR = ROOT / "queue"
STATE_FILE = ROOT / "reel_maker_edits_state.json"
SITE_URL = "https://reel-maker-jr.web.app/"
# Reel Maker's built-in Phonk is 135 BPM; each edit here gets its own track.

EDITS = [
    {
        "id": "gpu_vram_edit",
        "title": "Best GPUs for Local AI: Top 10 Ranked by VRAM #shorts #pcparts #pcbuild #nvidia",
        "art_word": "GPU",
        "hook": ("BEST GPUs FOR LOCAL AI", "TOP 10 RANKED BY VRAM"),
        "outro": ("WHICH GPU FOR LOCAL AI?", "FOLLOW FOR MORE PC EDITS"),
        "description": (
            "Fast PC edit with loud Phonk beat: the top 10 GPUs for local AI, ranked by VRAM "
            "and memory bandwidth. Consumer and workstation (PRO) cards together.\n\n"
            "1. RTX PRO 6000 Blackwell (96 GB, PRO) — 1792 GB/s\n"
            "2. RTX PRO 5000 Blackwell (72 GB, PRO) — 1344 GB/s\n"
            "3. Radeon PRO W7900 (48 GB, PRO) — 864 GB/s\n"
            "4. RTX 5090 (32 GB) — 1792 GB/s\n"
            "5. Radeon AI PRO R9700 (32 GB, PRO) — 640 GB/s\n"
            "6. RTX 4090 (24 GB) — 1008 GB/s\n"
            "7. RX 7900 XTX (24 GB) — 960 GB/s\n"
            "8. RTX 3090 (24 GB) — 936 GB/s\n"
            "9. RX 7900 XT (20 GB) — 800 GB/s\n"
            "10. RTX 5080 (16 GB) — 960 GB/s\n\n"
            "Ranked by VRAM, then memory bandwidth. This is a spec ranking, not a speed test. "
            "Workstation (PRO) cards cost far more than consumer cards. "
            "Specs from NVIDIA and AMD official product pages.\n"
            "#shorts #gpu #localai #pcparts #pcbuild #nvidia #amd #edit #phonk"
        ),
        "tags": ["GPU", "local AI", "VRAM", "PC parts", "PC build", "NVIDIA", "AMD",
                 "RTX 5090", "RTX 4090", "PC edit", "top 10", "phonk edit", "shorts"],
        "parts": [
            ("#10", "RTX 5080", "16 GB VRAM • 960 GB/S • CONSUMER", "GPU", "#fb923c"),
            ("#9", "RX 7900 XT", "20 GB VRAM • 800 GB/S • CONSUMER", "GPU", "#fb923c"),
            ("#8", "RTX 3090", "24 GB VRAM • 936 GB/S • CONSUMER", "GPU", "#facc15"),
            ("#7", "RX 7900 XTX", "24 GB VRAM • 960 GB/S • CONSUMER", "GPU", "#facc15"),
            ("#6", "RTX 4090", "24 GB VRAM • 1008 GB/S • CONSUMER", "GPU", "#facc15"),
            ("#5", "AI PRO R9700", "32 GB VRAM • 640 GB/S • PRO", "GPU", "#fb923c"),
            ("#4", "RTX 5090", "32 GB VRAM • 1792 GB/S • CONSUMER", "GPU", "#fb923c"),
            ("#3", "W7900 PRO", "48 GB VRAM • 864 GB/S • PRO", "GPU", "#fb923c"),
            ("#2", "RTX PRO 5000", "72 GB VRAM • 1344 GB/S • PRO", "GPU", "#f97316"),
            ("#1", "RTX PRO 6000", "96 GB VRAM • 1792 GB/S • PRO", "GPU", "#f97316"),
        ],
    },
    {
        "id": "cpu_edit",
        "title": "Top 10 Gaming CPUs Edit | PC Parts #shorts",
        "art_word": "CPU",
        "hook": ("TOP 10 GAMING CPUs", "2026 PC EDIT"),
        "outro": ("WHICH CPU WOULD YOU PICK?", "FOLLOW FOR MORE PC EDITS"),
        "description": (
            "Fast PC edit with loud Phonk beat: top 10 CPUs for gaming in 2026, cut to the beat.\n\n"
            "10. Ryzen 5 5600 — best ultra-budget\n"
            "9. Ryzen 5 7600 — simple AM5 entry\n"
            "8. Core i5-14600K — budget Intel all-rounder\n"
            "7. Ryzen 5 7600X3D — mid-range gaming pick\n"
            "6. Core i7-14700K — fast Intel value\n"
            "5. Ryzen 7 9700X — cool and efficient\n"
            "4. Core Ultra 9 285K — strong all-round Intel\n"
            "3. Ryzen 7 7800X3D — high-end value\n"
            "2. Ryzen 9 9950X3D — gaming plus heavy work\n"
            "1. Ryzen 7 9800X3D — best gaming CPU\n\n"
            "Scores and order are Master_YT picks, not lab benchmarks.\n"
            "#shorts #pc #gaming #pcparts #cpu #edit #phonk"
        ),
        "tags": ["PC", "gaming CPU", "PC edit", "PC parts", "gaming PC", "top 10",
                 "Ryzen", "Intel", "shorts", "phonk edit", "tech edit"],
        "parts": [
            ("#10", "RYZEN 5 5600", "BEST ULTRA-BUDGET GAMING", "cpu", "#22d3ee"),
            ("#9", "RYZEN 5 7600", "SIMPLE AM5 ENTRY", "cpu", "#38bdf8"),
            ("#8", "CORE i5-14600K", "BUDGET INTEL ALL-ROUNDER", "cpu", "#818cf8"),
            ("#7", "RYZEN 5 7600X3D", "MID-RANGE GAMING PICK", "cpu", "#a78bfa"),
            ("#6", "CORE i7-14700K", "FAST INTEL VALUE", "cpu", "#f472b6"),
            ("#5", "RYZEN 7 9700X", "COOL AND EFFICIENT", "cpu", "#fb7185"),
            ("#4", "CORE ULTRA 9 285K", "STRONG ALL-ROUND INTEL", "cpu", "#fb923c"),
            ("#3", "RYZEN 7 7800X3D", "HIGH-END GAMING VALUE", "cpu", "#facc15"),
            ("#2", "RYZEN 9 9950X3D", "GAMING PLUS HEAVY WORK", "cpu", "#4ade80"),
            ("#1", "RYZEN 7 9800X3D", "BEST OVERALL GAMING CPU", "cpu", "#34d399"),
        ],
    },
    {
        "id": "parts_edit",
        "title": "Gaming PC Parts Edit | 2026 Build #shorts",
        "art_word": "PC",
        "hook": ("BEST GAMING PC PARTS", "2026 BUILD EDIT"),
        "outro": ("WHICH PART DO YOU NEED?", "FOLLOW FOR MORE PC EDITS"),
        "description": (
            "Fast PC edit with loud Phonk beat: the 10 best PC parts for a gaming build in 2026.\n\n"
            "10. Hot-swap mechanical keyboard\n"
            "9. 27-inch 1440p 165Hz IPS monitor\n"
            "8. Mesh airflow mid-tower case\n"
            "7. Dual-tower air cooler\n"
            "6. 750W 80+ Gold ATX 3.1 PSU\n"
            "5. B650 or B850 AM5 motherboard\n"
            "4. 2TB PCIe 4.0 NVMe SSD\n"
            "3. 32GB DDR5-6000 CL30 RAM\n"
            "2. GeForce RTX 5070 Ti 16GB\n"
            "1. Ryzen 7 9800X3D\n\n"
            "Scores and order are Master_YT picks, not lab benchmarks.\n"
            "#shorts #pc #gaming #pcparts #pcbuild #edit #phonk"
        ),
        "tags": ["PC", "PC parts", "gaming PC", "PC build", "PC edit", "PC upgrade",
                 "gaming CPU", "GPU", "RAM", "SSD", "shorts", "phonk edit"],
        "parts": [
            ("#10", "HOT-SWAP KEYBOARD", "COMFORT AND DURABILITY", "KEYBOARD", "#fb7185"),
            ("#9", "1440P 165HZ IPS", "27-INCH SMOOTH MONITOR", "MONITOR", "#fb923c"),
            ("#8", "MESH MID-TOWER CASE", "EASY TO BUILD AND COOL", "CASE", "#facc15"),
            ("#7", "DUAL-TOWER AIR COOLER", "QUIET AND RELIABLE", "COOLER", "#a3e635"),
            ("#6", "750W GOLD ATX 3.1", "SAFE MODERN POWER", "PSU", "#4ade80"),
            ("#5", "B650 / B850 BOARD", "SOLID AM5 FOUNDATION", "BOARD", "#2dd4bf"),
            ("#4", "2TB PCIE 4.0 NVME", "FAST, ROOMY STORAGE", "SSD", "#22d3ee"),
            ("#3", "32GB DDR5-6000 CL30", "THE GAMING SWEET SPOT", "RAM", "#38bdf8"),
            ("#2", "RTX 5070 TI 16GB", "GREAT 1440P GAMING GPU", "GPU", "#818cf8"),
            ("#1", "RYZEN 7 9800X3D", "BEST GAMING CPU", "CPU", "#a78bfa"),
        ],
    },
    {
        "id": "gpu_gaming_edit",
        "title": "Top 10 Gaming GPUs Edit | 2026 Tier List #shorts",
        "art_word": "GPU",
        "hook": ("TOP 10 GAMING GPUs", "2026 GPU TIER LIST"),
        "outro": ("WHICH GPU WOULD YOU BUY?", "FOLLOW FOR MORE PC EDITS"),
        "description": (
            "Fast PC edit with loud Phonk beat: top 10 gaming GPUs for 2026.\n\n"
            "10. RTX 5070 (12 GB) — solid 1440p entry\n"
            "9. RX 7900 XT (20 GB) — big VRAM value\n"
            "8. RTX 4070 SUPER (12 GB) — efficient 1440p pick\n"
            "7. RX 7900 XTX (24 GB) — high-end raster value\n"
            "6. RTX 4080 SUPER (16 GB) — fast 4K gaming\n"
            "5. RX 9070 XT (16 GB) — strong new AMD value\n"
            "4. RTX 5070 Ti (16 GB) — great 1440p and 4K\n"
            "3. RTX 5080 (16 GB) — fast Blackwell gaming\n"
            "2. RTX 4090 (24 GB) — former flagship power\n"
            "1. RTX 5090 (32 GB) — ultimate gaming GPU\n\n"
            "Order is Master_YT picks, not lab benchmarks.\n"
            "#shorts #gpu #gaming #pcparts #pcbuild #nvidia #amd #edit #phonk"
        ),
        "tags": ["GPU", "gaming GPU", "GPU tier list", "PC parts", "PC build", "NVIDIA",
                 "AMD", "RTX 5090", "PC edit", "top 10", "phonk edit", "shorts"],
        "parts": [
            ("#10", "RTX 5070", "12 GB VRAM • SOLID 1440P ENTRY", "GPU", "#fb923c"),
            ("#9", "RX 7900 XT", "20 GB VRAM • BIG VALUE", "GPU", "#fb923c"),
            ("#8", "RTX 4070 SUPER", "12 GB VRAM • EFFICIENT 1440P", "GPU", "#facc15"),
            ("#7", "RX 7900 XTX", "24 GB VRAM • HIGH-END VALUE", "GPU", "#facc15"),
            ("#6", "RTX 4080 SUPER", "16 GB VRAM • FAST 4K GAMING", "GPU", "#facc15"),
            ("#5", "RX 9070 XT", "16 GB VRAM • NEW AMD VALUE", "GPU", "#a3e635"),
            ("#4", "RTX 5070 TI", "16 GB VRAM • GREAT 1440P + 4K", "GPU", "#4ade80"),
            ("#3", "RTX 5080", "16 GB VRAM • FAST BLACKWELL", "GPU", "#22d3ee"),
            ("#2", "RTX 4090", "24 GB VRAM • FORMER FLAGSHIP", "GPU", "#38bdf8"),
            ("#1", "RTX 5090", "32 GB VRAM • ULTIMATE GAMING", "GPU", "#818cf8"),
        ],
    },
    {
        "id": "upgrade_order_edit",
        "title": "PC Upgrade Order Edit | Best FPS First #shorts",
        "art_word": "PC",
        "hook": ("BEST PC UPGRADE ORDER", "FPS FIRST • 2026 EDIT"),
        "outro": ("WHAT WOULD YOU UPGRADE FIRST?", "FOLLOW FOR MORE PC EDITS"),
        "description": (
            "Fast PC edit with loud Phonk beat: what to upgrade first for more FPS.\n\n"
            "1. GPU — the biggest FPS jump in most games\n"
            "2. CPU — feed a fast graphics card\n"
            "3. RAM — 32 GB DDR5 for smooth modern games\n"
            "4. SSD — fast NVMe boots and load times\n"
            "5. PSU — safe power with headroom\n"
            "6. Cooler — stop thermal throttling\n"
            "7. Motherboard — match the CPU socket\n"
            "8. Monitor — see the frames you paid for\n"
            "9. Case — better airflow and space\n"
            "10. Peripherals — comfort for long sessions\n\n"
            "Order is a simple guide for most gaming builds.\n"
            "#shorts #pc #gaming #pcparts #pcbuild #pcupgrade #edit #phonk"
        ),
        "tags": ["PC upgrade", "PC build", "gaming PC", "PC parts", "PC tips", "FPS",
                 "GPU", "CPU", "RAM", "SSD", "PC edit", "phonk edit", "shorts"],
        "parts": [
            ("#10", "PERIPHERALS", "COMFORT FOR LONG SESSIONS", "PC", "#fb923c"),
            ("#9", "CASE AIRFLOW", "BETTER COOLING AND SPACE", "CASE", "#fb923c"),
            ("#8", "MONITOR", "SEE THE FRAMES YOU PAID FOR", "MON", "#facc15"),
            ("#7", "MOTHERBOARD", "MATCH THE CPU SOCKET", "MB", "#facc15"),
            ("#6", "CPU COOLER", "STOP THERMAL THROTTLING", "COOL", "#a3e635"),
            ("#5", "POWER SUPPLY", "SAFE POWER WITH HEADROOM", "PSU", "#4ade80"),
            ("#4", "NVME SSD", "FAST BOOT AND LOADS", "SSD", "#2dd4bf"),
            ("#3", "32 GB RAM", "SMOOTH MODERN GAMING", "RAM", "#22d3ee"),
            ("#2", "CPU", "FEED A FAST GPU", "CPU", "#38bdf8"),
            ("#1", "GPU", "BIGGEST FPS JUMP FIRST", "GPU", "#818cf8"),
        ],
    },
    {
        "id": "pc_mistakes_edit",
        "title": "Top 10 PC Building Mistakes Edit | Avoid These #shorts",
        "art_word": "BUILD",
        "hook": ("TOP 10 PC BUILD MISTAKES", "AVOID THESE • 2026 EDIT"),
        "outro": ("WHICH MISTAKE HURT YOU?", "FOLLOW FOR MORE PC EDITS"),
        "description": (
            "Fast PC edit with loud Phonk beat: the 10 most common PC building mistakes.\n\n"
            "10. Leaving the CPU cooler film on\n"
            "9. Forgetting motherboard standoffs\n"
            "8. Using one stick of RAM\n"
            "7. Putting RAM in the wrong slots\n"
            "6. Buying a cheap power supply\n"
            "5. No case airflow\n"
            "4. Old BIOS on a new board\n"
            "3. Tight messy cables\n"
            "2. Not checking temperatures\n"
            "1. Buying parts fast without a plan\n\n"
            "Simple build safety tips from Master_YT.\n"
            "#shorts #pc #pcbuild #gaming #pcparts #pcmistakes #edit #phonk"
        ),
        "tags": ["PC build", "PC mistakes", "PC tips", "PC parts", "gaming PC", "PC build guide",
                 "CPU", "GPU", "RAM", "PSU", "PC edit", "phonk edit", "shorts"],
        "parts": [
            ("#10", "COOLER FILM", "DO NOT LEAVE IT ON", "BUILD", "#fb923c"),
            ("#9", "NO STANDOFFS", "CAN SHORT THE BOARD", "BUILD", "#fb923c"),
            ("#8", "ONE RAM STICK", "YOU LOSE DUAL CHANNEL", "RAM", "#facc15"),
            ("#7", "WRONG RAM SLOTS", "READ THE MANUAL FIRST", "RAM", "#facc15"),
            ("#6", "CHEAP PSU", "RISKY FOR YOUR WHOLE PC", "PSU", "#a3e635"),
            ("#5", "NO AIRFLOW", "HOT PARTS RUN SLOWER", "CASE", "#4ade80"),
            ("#4", "OLD BIOS", "MISSING CPU SUPPORT", "BIOS", "#2dd4bf"),
            ("#3", "MESSY CABLES", "BLOCKS AIR AND LOOKS BAD", "BUILD", "#22d3ee"),
            ("#2", "NO TEMP CHECK", "ALWAYS CHECK TEMPS", "TEMP", "#38bdf8"),
            ("#1", "BUYING TOO FAST", "MAKE A PARTS PLAN FIRST", "BUILD", "#818cf8"),
        ],
    },
    {
        "id": "fps_settings_edit",
        "title": "Top 10 Settings for More FPS Edit | PC Tips #shorts",
        "art_word": "FPS",
        "hook": ("TOP 10 FPS BOOST SETTINGS", "NO NEW PC NEEDED"),
        "outro": ("TRY THESE SETTINGS FIRST", "FOLLOW FOR MORE PC EDITS"),
        "description": (
            "Fast PC edit with loud Phonk beat: 10 settings for more FPS.\n\n"
            "1. Fix temperatures so the PC does not throttle\n"
            "2. Turn on DLSS or FSR\n"
            "3. Use the right game resolution\n"
            "4. Turn on Game Mode\n"
            "5. Set the Windows power plan high\n"
            "6. Enable XMP or EXPO for full RAM speed\n"
            "7. Turn off extra overlays\n"
            "8. Update your graphics driver\n"
            "9. Close background apps\n"
            "10. Lower shadows and effects first\n\n"
            "Tips from Master_YT. Results depend on your PC.\n"
            "#shorts #pc #fps #gaming #pctips #pcgaming #edit #phonk"
        ),
        "tags": ["FPS", "more FPS", "PC tips", "PC settings", "gaming PC", "DLSS", "FSR",
                 "Windows tips", "PC edit", "phonk edit", "shorts"],
        "parts": [
            ("#10", "LOWER SHADOWS", "FREE FPS FIRST", "FPS", "#fb923c"),
            ("#9", "CLOSE APPS", "MORE SYSTEM HEADROOM", "FPS", "#fb923c"),
            ("#8", "UPDATE DRIVER", "FIXES AND OPTIMIZATIONS", "FPS", "#facc15"),
            ("#7", "OFF OVERLAYS", "LESS STUTTER", "FPS", "#facc15"),
            ("#6", "XMP OR EXPO", "FULL RAM SPEED", "RAM", "#a3e635"),
            ("#5", "POWER PLAN", "HIGH PERFORMANCE MODE", "WIN", "#4ade80"),
            ("#4", "GAME MODE", "FEWER INTERRUPTIONS", "WIN", "#2dd4bf"),
            ("#3", "RIGHT RESOLUTION", "MATCH YOUR MONITOR", "FPS", "#22d3ee"),
            ("#2", "DLSS OR FSR", "MORE FPS, GOOD QUALITY", "FPS", "#38bdf8"),
            ("#1", "FIX TEMPS", "NO THERMAL THROTTLE", "TEMP", "#818cf8"),
        ],
    },
    {
        "id": "used_pc_edit",
        "title": "Top 10 Used PC Checks Edit | Don't Get Scammed #shorts",
        "art_word": "USED",
        "hook": ("TOP 10 USED PC CHECKS", "BUY SAFE • 2026 EDIT"),
        "outro": ("CHECK BEFORE YOU PAY", "FOLLOW FOR MORE PC EDITS"),
        "description": (
            "Fast PC edit with loud Phonk beat: 10 checks before you buy a used PC.\n\n"
            "1. Meet in person and test before paying\n"
            "2. Run the PC under load for 15 minutes\n"
            "3. Check SSD and hard drive health\n"
            "4. Test the GPU memory\n"
            "5. Inspect the screws for old repairs\n"
            "6. Run a benchmark and compare results\n"
            "7. Ask for idle and load temperatures\n"
            "8. Listen to all fans\n"
            "9. Test every USB, HDMI and audio port\n"
            "10. Check serial numbers against the listing\n\n"
            "Simple buyer checks from Master_YT.\n"
            "#shorts #pc #usedpc #pcbuild #pcbuying #pctips #edit #phonk"
        ),
        "tags": ["used PC", "PC buying", "PC checks", "PC tips", "gaming PC", "PC parts",
                 "scam check", "PC edit", "phonk edit", "shorts"],
        "parts": [
            ("#10", "CHECK SERIALS", "MATCH THE LISTING", "USED", "#fb923c"),
            ("#9", "TEST ALL PORTS", "USB + HDMI + AUDIO", "USED", "#fb923c"),
            ("#8", "LISTEN TO FANS", "NO RATTLES OR GRINDS", "USED", "#facc15"),
            ("#7", "ASK FOR TEMPS", "IDLE AND LOAD SPECS", "TEMP", "#facc15"),
            ("#6", "RUN A BENCHMARK", "CHECK THE REAL SPEED", "TEST", "#a3e635"),
            ("#5", "INSPECT SCREWS", "NO OLD REPAIRS", "TEST", "#4ade80"),
            ("#4", "CHECK GPU VRAM", "TEST FOR MEMORY ERRORS", "GPU", "#2dd4bf"),
            ("#3", "SSD HEALTH", "CHECK DRIVE LIFE", "SSD", "#22d3ee"),
            ("#2", "LOAD TEST", "15 MINUTES OF STRESS", "TEST", "#38bdf8"),
            ("#1", "MEET IN PERSON", "TEST BEFORE YOU PAY", "USED", "#818cf8"),
        ],
    },
    {
        "id": "windows_speed_edit",
        "title": "Top 10 Windows Speed Tips Edit | Faster PC #shorts",
        "art_word": "WIN",
        "hook": ("TOP 10 WINDOWS SPEED TIPS", "MAKE AN OLD PC FEEL NEW"),
        "outro": ("WHICH TIP HELPED MOST?", "FOLLOW FOR MORE PC EDITS"),
        "description": (
            "Fast PC edit with loud Phonk beat: 10 simple Windows speed tips.\n\n"
            "1. Move Windows to an SSD\n"
            "2. Update your drivers\n"
            "3. Set the power plan high\n"
            "4. Pause OneDrive sync when you game\n"
            "5. Clear old temp files\n"
            "6. Turn off extra animations\n"
            "7. Keep at least 15% of the SSD free\n"
            "8. Disable startup apps you do not need\n"
            "9. Empty the Recycle Bin\n"
            "10. Install Windows updates\n\n"
            "Simple PC tips from Master_YT.\n"
            "#shorts #pc #windows #pctips #windows11 #fasterpc #edit #phonk"
        ),
        "tags": ["Windows tips", "Windows 11", "faster PC", "PC tips", "PC speed", "SSD",
                 "PC edit", "phonk edit", "shorts"],
        "parts": [
            ("#10", "WINDOWS UPDATE", "LATEST FIXES", "WIN", "#fb923c"),
            ("#9", "RECYCLE BIN", "FREE UP SPACE", "WIN", "#fb923c"),
            ("#8", "STARTUP APPS", "FASTER BOOT", "WIN", "#facc15"),
            ("#7", "KEEP SSD FREE", "KEEP 15% EMPTY", "SSD", "#facc15"),
            ("#6", "OFF ANIMATIONS", "SNAPPY WINDOWS", "WIN", "#a3e635"),
            ("#5", "TEMP FILES", "CLEAN OLD JUNK", "WIN", "#4ade80"),
            ("#4", "PAUSE SYNC", "MORE SPEED FOR GAMES", "WIN", "#2dd4bf"),
            ("#3", "POWER PLAN", "FULL CPU SPEED", "WIN", "#22d3ee"),
            ("#2", "UPDATE DRIVERS", "BETTER STABILITY", "WIN", "#38bdf8"),
            ("#1", "SSD UPGRADE", "BIGGEST SPEED JUMP", "SSD", "#818cf8"),
        ],
    },
]

# One different original Phonk beat for each edit: (BPM, bass root MIDI note, pattern seed).
PHONK_TRACKS = {
    "gpu_vram_edit": (135.0, 29, 1),
    "cpu_edit": (128.0, 31, 2),
    "parts_edit": (140.0, 27, 3),
    "gpu_gaming_edit": (132.0, 33, 4),
    "upgrade_order_edit": (124.0, 26, 5),
    "pc_mistakes_edit": (138.0, 30, 6),
    "fps_settings_edit": (130.0, 28, 7),
    "used_pc_edit": (126.0, 32, 8),
    "windows_speed_edit": (144.0, 25, 9),
}


def phonk_settings(edit: dict) -> tuple[float, int, int]:
    return PHONK_TRACKS.get(str(edit.get("id") or ""), (135.0, 29, 1))


def write_phonk(path: Path, bpm: float, root: int, seed: int, seconds: float = 24.0) -> None:
    """Write one original Phonk beat (808 bass, kick, clap, hats, cowbell, dark stab).

    Each edit gets its own tempo, key and drum pattern. No samples and no
    copyrighted audio. Reel Maker uses this track as its custom edit music.
    """
    sr = 32000
    n = int(seconds * sr)
    buf = [0.0] * n
    beat = 60.0 / float(bpm)
    bar = beat * 4.0
    hz = lambda m: 440.0 * 2.0 ** ((m - 69) / 12.0)
    # Deterministic noise for hats and claps.
    noise = []
    x = 1234567 + int(seed) * 7919
    for _ in range(sr):
        x = (x * 1664525 + 1013904223) & 0xFFFFFFFF
        noise.append((x / 4294967296.0) * 2.0 - 1.0)

    def add_808(t: float, dur: float, midi: int, amp: float) -> None:
        s0 = int(t * sr)
        cnt = int(dur * sr)
        if s0 >= n or cnt <= 0:
            return
        freq = hz(midi)
        phase = 0.0
        attack = int(0.004 * sr)
        hold = int(dur * 0.55 * sr)
        decay = max(1, cnt - attack - hold)
        for k in range(min(cnt, n - s0)):
            f = freq * (1.0 + 1.2 * math.exp(-k / max(1.0, 0.06 * sr)))
            phase += 2.0 * math.pi * f / sr
            if k < attack:
                env = k / attack
            elif k < attack + hold:
                env = 1.0
            else:
                env = math.exp(-5.0 * (k - attack - hold) / decay)
            buf[s0 + k] += amp * env * math.tanh(3.2 * math.sin(phase))

    def add_kick(t: float, amp: float) -> None:
        s0 = int(t * sr)
        cnt = int(0.35 * sr)
        phase = 0.0
        for k in range(min(cnt, n - s0)):
            u = k / sr
            f = 48.0 + (150.0 - 48.0) * math.exp(-u / 0.025)
            phase += 2.0 * math.pi * f / sr
            env = min(1.0, k / (0.002 * sr)) * math.exp(-u / 0.10)
            buf[s0 + k] += amp * env * math.sin(phase)

    def add_noise(t: float, dur: float, amp: float, kind: str) -> None:
        s0 = int(t * sr)
        cnt = int(dur * sr)
        off = (int(t * sr) * 17 + seed * 131) % sr
        for k in range(min(cnt, n - s0)):
            u = k / sr
            nz = noise[(off + k) % sr]
            if kind == "hat":
                prev = noise[(off + k - 1) % sr]
                val = nz - prev
                env = math.exp(-u / 0.018)
            else:
                val = nz
                env = math.exp(-u / 0.055)
            buf[s0 + k] += amp * env * val

    def add_clap(t: float, amp: float) -> None:
        for d, a in ((0.0, 0.5), (0.012, 0.45), (0.024, 0.4), (0.035, 0.7)):
            add_noise(t + d, 0.18 if d > 0.03 else 0.06, amp * a, "clap")

    def add_cowbell(t: float, amp: float) -> None:
        s0 = int(t * sr)
        cnt = int(0.28 * sr)
        p1 = 0.0
        p2 = 0.0
        f1, f2 = 587.0, 845.0
        for k in range(min(cnt, n - s0)):
            u = k / sr
            p1 += 2.0 * math.pi * f1 / sr
            p2 += 2.0 * math.pi * f2 / sr
            env = min(1.0, k / (0.001 * sr)) * math.exp(-u / 0.07)
            sq = (1.0 if math.sin(p1) >= 0 else -1.0) + (1.0 if math.sin(p2) >= 0 else -1.0)
            buf[s0 + k] += amp * env * 0.5 * sq

    def add_stab(t: float, dur: float, midis: list[int], amp: float) -> None:
        s0 = int(t * sr)
        cnt = int(dur * sr)
        phases = [0.0, 0.0, 0.0]
        freqs = [hz(m) for m in (list(midis) + [midis[-1]] * 3)[:3]]
        for k in range(min(cnt, n - s0)):
            u = k / sr
            v = 0.0
            for j in range(3):
                phases[j] += 2.0 * math.pi * freqs[j] / sr
                ph = phases[j] / (2.0 * math.pi)
                ph -= math.floor(ph + 0.5)
                v += 2.0 * ph
            env = min(1.0, k / (0.005 * sr)) * math.exp(-u / max(0.06, dur * 0.55))
            buf[s0 + k] += amp * env * v / 3.0

    kick_patterns = (
        (0.0, 1.75, 2.5, 3.25),
        (0.0, 1.5, 2.5, 3.0),
        (0.0, 1.75, 2.75, 3.5),
        (0.0, 1.5, 2.25, 3.0),
    )
    cowbell_patterns = (
        (0, 2, 3, 5, 7, 10, 12, 14),
        (0, 2, 4, 6, 8, 10, 13, 15),
        (0, 1, 3, 5, 6, 9, 11, 14),
        (0, 3, 4, 6, 8, 11, 12, 15),
    )
    root_cycle = (
        (0, 0, 3, -2), (0, 0, 5, -2), (0, 3, 0, -2), (0, 0, 3, 5),
    )
    kick_pat = kick_patterns[seed % len(kick_patterns)]
    cow_pat = cowbell_patterns[seed % len(cowbell_patterns)]
    roots = root_cycle[seed % len(root_cycle)]
    bars = int(math.ceil(seconds / bar))
    for b in range(bars):
        t0 = b * bar
        r = root + roots[b % 4]
        drop = b >= 4
        # 808 bass line with seed-based rhythm variation.
        add_808(t0, beat * 1.5, r, 0.85)
        add_808(t0 + beat * 2.5, beat * 0.9, r + (3 if b % 2 else 0), 0.72)
        if (b + seed) % 2:
            add_808(t0 + beat * 3.5, beat * 0.4, r + 7, 0.55)
        for pos in kick_pat:
            add_kick(t0 + pos * beat, 0.8 if pos == 0 else 0.5)
        add_clap(t0 + beat, 0.5)
        add_clap(t0 + beat * 3, 0.5)
        for i in range(8):
            add_noise(t0 + i * beat / 2, 0.04, 0.10 if i % 2 else 0.15, "hat")
        if (b + seed) % 2 == 0:
            for i in range(4):
                add_noise(t0 + beat * 3.5 + i * beat / 8, 0.035, 0.12, "hat")
        for i in cow_pat:
            add_cowbell(t0 + i * beat / 4, 0.19 if drop else 0.14)
        if drop or b % 2 == 0:
            add_stab(t0 + beat, beat * 0.9, [r + 24, r + 27, r + 31], 0.20)
            add_stab(t0 + beat * 3.5, beat * 0.45, [r + 24, r + 31], 0.16)
    peak = max((abs(v) for v in buf), default=1.0) or 1.0
    scale = 0.9 / peak
    fade_in = int(0.005 * sr)
    fade_out = int(0.35 * sr)
    pcm = array.array("h")
    for i, v in enumerate(buf):
        if i < fade_in:
            v *= i / fade_in
        elif i > n - fade_out:
            v *= max(0.0, (n - i) / fade_out)
        pcm.append(int(max(-1.0, min(1.0, v * scale)) * 32767))
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def log(message: str) -> None:
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    print(f"[reel_edit {stamp}] {message}", flush=True)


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


def _card_html(rank: str, word: str, accent: str, kicker: str = "MASTER_YT • PC EDIT") -> str:
    esc = html.escape
    rank_text = esc(str(rank).replace("#", ""))
    chip = {"COOLER": "AIR", "KEYBOARD": "KEY", "MONITOR": "MON", "BOARD": "MB"}.get(word.upper(), word[:3].upper())
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{ width: 1080px; height: 1920px; overflow: hidden; }}
body {{
  font-family: "DejaVu Sans", "Helvetica Neue", Arial, sans-serif;
  color: #f8fbff; position: relative;
  background:
    radial-gradient(900px 700px at 86% 10%, {accent}44, transparent 62%),
    radial-gradient(900px 700px at 8% 92%, #6366f155, transparent 64%),
    linear-gradient(160deg, #050b14 0%, #0a1728 48%, #050b14 100%);
}}
body::before {{
  content: ""; position: absolute; inset: 0;
  background-image:
    linear-gradient(rgba(130, 190, 255, .07) 1px, transparent 1px),
    linear-gradient(90deg, rgba(130, 190, 255, .07) 1px, transparent 1px);
  background-size: 64px 64px;
}}
.top {{
  position: absolute; left: 58px; right: 58px; top: 92px;
  display: flex; justify-content: space-between; align-items: center;
}}
.pill {{
  padding: 14px 26px; border-radius: 999px; font-size: 25px; font-weight: 800;
  letter-spacing: 2px; color: {accent}; background: rgba(8, 22, 38, .82);
  border: 2px solid {accent}88;
}}
.year {{ font-size: 27px; font-weight: 800; color: #8ea7c0; letter-spacing: 2px; }}
.stage {{
  position: absolute; left: 0; right: 0; top: 230px; display: flex;
  flex-direction: column; align-items: center; text-align: center;
}}
.rank {{
  font-size: 430px; line-height: .82; font-weight: 900; letter-spacing: -18px;
  background: linear-gradient(180deg, #ffffff 4%, {accent} 58%, #48ffd0 100%);
  -webkit-background-clip: text; background-clip: text; color: transparent;
  filter: drop-shadow(0 0 46px {accent}55);
}}
.rank-label {{
  margin-top: 8px; font-size: 29px; font-weight: 800; letter-spacing: 11px; color: #8ea7c0;
}}
.word {{
  margin-top: 70px; font-size: 150px; line-height: .9; font-weight: 900;
  letter-spacing: -5px; text-transform: uppercase; color: #ffffff;
  text-shadow: 0 0 44px {accent}66, 0 8px 0 rgba(0,0,0,.35);
}}
.chip {{
  margin-top: 78px; width: 300px; height: 300px; border-radius: 54px;
  border: 5px solid {accent}aa;
  background:
    radial-gradient(circle at 32% 26%, {accent}44, transparent 55%),
    linear-gradient(145deg, rgba(16, 46, 72, .92), rgba(6, 16, 28, .94));
  box-shadow: 0 0 0 26px {accent}12, 0 0 110px {accent}33;
  display: flex; align-items: center; justify-content: center;
  font-size: 104px; font-weight: 900; color: #eaf9ff; letter-spacing: -3px;
}}
.word.small {{ font-size: 120px; margin-top: 56px; }}
.side-line {{
  position: absolute; left: 58px; top: 700px; width: 10px; height: 520px;
  border-radius: 999px; background: linear-gradient(180deg, {accent}, transparent);
}}
</style></head><body>
  <div class="top"><div class="pill">{esc(kicker)}</div><div class="year">2026</div></div>
  <div class="side-line"></div>
  <div class="stage">
    <div class="rank">{rank_text}</div>
    <div class="rank-label">RANK</div>
    <div class="word{' small' if len(word) > 4 else ''}">{esc(word.upper())}</div>
    <div class="chip">{esc(chip)}</div>
  </div>
</body></html>"""


def _render_cards(edit: dict, work: Path) -> list[Path]:
    """Render one 1080x1920 background card for the hook, 10 ranks and outro."""
    from pc_parts_videos import render_slides
    slides: list[tuple[str, Path]] = []
    hook_rank, hook_sub = edit["hook"]
    slides.append((_card_html("10", edit["art_word"], "#22d3ee", hook_sub), work / "bg-00-hook.png"))
    for i, (rank, _cap, _cap2, word, accent) in enumerate(edit["parts"], start=1):
        slides.append((_card_html(rank, word, accent), work / f"bg-{i:02d}.png"))
    outro_rank, outro_sub = edit["outro"]
    slides.append((_card_html("PC", edit["art_word"], "#4ade80", outro_sub), work / "bg-99-outro.png"))
    render_slides(slides)
    return [p for _doc, p in slides]


def _build_spec(edit: dict, bg_names: list[str], music_name: str = "") -> dict:
    bpm, _root, _seed = phonk_settings(edit)
    beat = 60.0 / bpm

    def scene(photo: str, beats: int, cap: str, cap2: str) -> dict:
        return {
            "type": "hook",
            "plain": True,
            "photo": photo,
            "minDur": round(beats * beat, 4),
            "dur": 0.01,
            "gap": -0.15,
            "hold": 0.0,
            "glow": True,
            "grade": True,
            "text": cap,
            "cap": cap,
            "cap2": cap2,
            "shots": [{"photo": photo, "zoom": 1.03, "zoom2": 1.11, "fx": 0.5, "fy": 0.5}],
        }

    scenes = [scene(bg_names[0], 4, edit["hook"][0], edit["hook"][1])]
    for i, (_rank, cap, cap2, _word, _accent) in enumerate(edit["parts"], start=1):
        scenes.append(scene(bg_names[i], 3, cap, cap2))
    scenes.append(scene(bg_names[-1], 4, edit["outro"][0], edit["outro"][1]))
    spec = {
        "format": "explainer",
        "edit": True,
        "title": edit["title"],
        "music_mood": "phonk",
        # Phonk at 0.85 gives a peak near -2 dB, clear and loud with no clipping.
        "music_vol": 0.85,
        "layout": "portrait",
        "footer": "Master_YT PC edits. Picks are our view, not lab benchmarks.",
        "facts": [s["text"] for s in scenes],
        "opening_override": True,
        "first3_override": True,
        "overlap_override": True,
        "length_override": True,
        "scenes": scenes,
    }
    if music_name:
        # The owner's own phonk track: Reel Maker cuts it on the beat grid in this sheet.
        spec["music_file"] = music_name
        spec["music_start"] = 0
        spec["music_len"] = 24
    return spec


def _wait_selector(cdp, selector: str, timeout: float = 30.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            if cdp.evaluate(f"!!document.querySelector({json.dumps(selector)})"):
                return
        except Exception:
            pass
        time.sleep(0.25)
    raise TimeoutError(f"Reel Maker page did not show {selector}")


def build_edit(edit: dict, out_mp4: Path, thumbnail_out: Path | None = None) -> dict:
    """Build one Reel Maker edit Short and return size/duration details."""
    import reel_maker
    started = time.time()
    work = Path(tempfile.mkdtemp(prefix=f"reel-edit-{edit['id']}-"))
    try:
        bg_paths = _render_cards(edit, work)
        bg_names = [p.name for p in bg_paths]
        bpm, root, seed = phonk_settings(edit)
        phonk_path = work / f"phonk_{edit['id']}.wav"
        music_name = ""
        try:
            write_phonk(phonk_path, bpm, root, seed)
            music_name = phonk_path.name
        except Exception as exc:
            log(f"Phonk synth failed ({exc}); using Reel Maker built-in Phonk instead.")
        spec = _build_spec(edit, bg_names, music_name=music_name)
        spec_path = work / "sheet.json"
        spec_path.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")

        _proc, cdp, _profile = reel_maker.get_browser()
        cdp.call("Page.enable")
        cdp.call("Runtime.enable")
        cdp.call("DOM.enable")
        cdp.call("Page.navigate", {"url": SITE_URL})
        reel_maker._wait_for_page(cdp, 25)
        time.sleep(1.0)
        passcode = os.environ.get("REEL_MAKER_PASSCODE", "").strip()
        name = os.environ.get("REEL_MAKER_NAME", "").strip() or "Master_YT"
        if passcode:
            cdp.evaluate(
                "(() => {"
                f"localStorage.setItem('reelKey', {json.dumps(passcode)});"
                f"localStorage.setItem('reelName', {json.dumps(name)});"
                "localStorage.setItem('reelRole', 'team');"
                "return true; })()"
            )
        cdp.call("Page.navigate", {"url": SITE_URL + "#/data"})
        reel_maker._wait_for_page(cdp, 25)
        _wait_selector(cdp, "#dSheet", 25)
        _wait_selector(cdp, "#dBuild", 25)

        # Put the edit sheet in the textarea.
        cdp.evaluate(
            "(sheet => { const el = document.querySelector('#dSheet');"
            " el.value = sheet; el.dispatchEvent(new Event('input', {bubbles: true}));"
            " return el.value.length; })(" + json.dumps(json.dumps(spec)) + ")"
        )
        # Add the background PNGs with the same names the sheet refers to.
        doc = cdp.call("DOM.getDocument", {"depth": -1})
        node = cdp.call("DOM.querySelector", {"nodeId": doc["root"]["nodeId"], "selector": "#dImgs"})
        if not node.get("nodeId"):
            raise RuntimeError("Reel Maker photo input was not found.")
        upload_paths = [str(p) for p in bg_paths]
        if music_name:
            upload_paths.append(str(phonk_path))
        cdp.call("DOM.setFileInputFiles", {
            "nodeId": node["nodeId"],
            "files": upload_paths,
        })
        # Audio voice select is unused in edit mode, but pick the default narrator.
        cdp.evaluate("(() => { const v = document.querySelector('#dVoiceSel'); if (v) v.value = 'eric'; return true; })()")
        music_note = f"Phonk {bpm:g} BPM (custom)" if music_name else "Phonk built-in"
        log(f"Reel Maker edit: building {edit['title']} ({len(spec['scenes'])} cuts, {music_note})")
        cdp.evaluate("document.querySelector('#dBuild').click(); true")

        deadline = time.time() + 240
        last_msg = ""
        state = ""
        while time.time() < deadline:
            try:
                state = cdp.evaluate(
                    "window.__data && window.__data.state ? window.__data.state : ''"
                ) or ""
                msg = cdp.evaluate(
                    "document.querySelector('#dReport')?.textContent || ''"
                ) or ""
            except Exception:
                state, msg = "", ""
            if msg and msg != last_msg:
                last_msg = msg
                log(f"Reel Maker edit: {msg[:180]}")
            if state in ("done", "failed"):
                break
            time.sleep(0.8)
        if state == "failed":
            err = cdp.evaluate("(window.__data && window.__data.error) || document.querySelector('#dReport')?.textContent || 'unknown error'")
            raise RuntimeError(f"Reel Maker edit failed: {err}")
        if state != "done":
            raise TimeoutError("Reel Maker edit did not finish before the timeout.")
        meta = json.loads(cdp.evaluate("JSON.stringify(window.__data)") or "{}")
        # Fetch the generated MP4 from the result download link as a data URL.
        cdp.evaluate(
            "(async () => {"
            "const a = document.querySelector('#dOut a.primary');"
            "if (!a) throw new Error('download link missing');"
            "const r = await fetch(a.href);"
            "const b = await r.blob();"
            "window.__editSize = b.size;"
            "const b64 = await new Promise((resolve, reject) => {"
            "const fr = new FileReader();"
            "fr.onload = () => resolve(String(fr.result));"
            "fr.onerror = () => reject(new Error('edit video read failed'));"
            "fr.readAsDataURL(b);"
            "});"
            "window.__editB64 = b64; return b64.length; })()",
            await_promise=True, return_by_value=True, timeout=180,
        )
        total_len = int(cdp.evaluate("window.__editB64 ? window.__editB64.length : 0") or 0)
        if total_len <= 0:
            raise RuntimeError("Reel Maker edit finished without a video file.")
        pieces = []
        chunk_size = 2_000_000
        for offset in range(0, total_len, chunk_size):
            piece = cdp.evaluate(
                f"window.__editB64.slice({offset}, {min(total_len, offset + chunk_size)})",
                timeout=120,
            )
            if not isinstance(piece, str):
                raise RuntimeError("Edit video transfer failed.")
            pieces.append(piece)
        data_url = "".join(pieces)
        if "," not in data_url:
            raise RuntimeError("Reel Maker returned an invalid edit payload.")
        video = base64.b64decode(data_url.split(",", 1)[1])
        if len(video) < 50_000:
            raise RuntimeError("Reel Maker edit video is too small.")
        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        tmp = out_mp4.with_name(out_mp4.stem + ".part.mp4")
        tmp.write_bytes(video)
        tmp.replace(out_mp4)
        if thumbnail_out is not None:
            thumbnail_out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(bg_paths[0], thumbnail_out)
        ext = str(meta.get("ext") or "mp4").lower()
        return {
            "id": edit["id"],
            "seconds": meta.get("seconds"),
            "size": len(video),
            "took_seconds": round(time.time() - started, 1),
            "ext": ext,
            "music_file": music_name,
            "phonk_bpm": bpm,
            "notes": meta.get("notes") or [],
            "description": meta.get("description") or "",
        }
    finally:
        # Keep the shared browser open so the next edit does not start Chrome again.
        shutil.rmtree(work, ignore_errors=True)


def _scheduled_titles() -> set[str]:
    titles: set[str] = set()
    try:
        state = json.loads((ROOT / "state.json").read_text(encoding="utf-8"))
        for entry in (state.get("scheduled") or {}).values():
            t = str(entry.get("title") or "").strip().lower()
            if t:
                titles.add(t)
    except (OSError, json.JSONDecodeError):
        pass
    try:
        for p in QUEUE_DIR.glob("*.json"):
            meta = json.loads(p.read_text(encoding="utf-8"))
            t = str(meta.get("title") or "").strip().lower()
            if t:
                titles.add(t)
    except (OSError, json.JSONDecodeError):
        pass
    return titles


def _queue_edit(edit: dict, mp4: Path, thumb: Path, info: dict) -> Path:
    QUEUE_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = QUEUE_DIR / f"pc_reeledit-{edit['id']}-{stamp}.mp4"
    tmp = path.with_suffix(".mp4.part")
    shutil.copyfile(mp4, tmp)
    tmp.replace(path)
    thumb_name = f"pc_reeledit-{edit['id']}-{stamp}-cover.png"
    shutil.copyfile(thumb, QUEUE_DIR / thumb_name)
    title = edit["title"][:100]
    meta = {
        "title": title,
        "description": edit["description"][:5000],
        "tags": edit["tags"][:20],
        "category_id": "28",
        "made_for_kids": False,
        "idea": title,
        "style": "pc_reelmaker_edit",
        "slot": "",
        "motion_version": 3,
        "quality_mode": True,
        "thumbnail": thumb_name,
        "reel_maker_edit": {
            "site": SITE_URL,
            "mode": "explainer-edit",
            "music": (
                f"original phonk {info.get('phonk_bpm', phonk_settings(edit)[0]):g} BPM"
                if info.get("music_file")
                else "Reel Maker built-in phonk"
            ),
            "music_file": info.get("music_file") or "",
            "seconds": info.get("seconds"),
            "notes": info.get("notes") or [],
        },
    }
    path.with_name(path.name + ".json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return path


def fill(limit: int = 2, out_dir: Path | None = None) -> int:
    """Make up to `limit` Reel Maker PC edits today and queue them."""
    day = datetime.now(timezone.utc).date().isoformat()
    state = load_state()
    rec = state.setdefault("days", {}).setdefault(day, {"count": 0, "titles": []})
    remaining = max(0, int(limit) - int(rec.get("count") or 0))
    if remaining <= 0:
        log(f"Daily Reel Maker edit limit reached ({rec.get('count')}/{limit}). Skipping.")
        return 0
    # Only today's edits and queued videos count as duplicates, so all 9
    # edit topics can be built again on a new day.
    in_use = {str(t).strip().lower() for t in (rec.get("titles") or []) if str(t).strip()}
    for qmeta in QUEUE_DIR.glob("*.json"):
        try:
            qt = str(json.loads(qmeta.read_text(encoding="utf-8")).get("title") or "").strip().lower()
        except (OSError, json.JSONDecodeError):
            continue
        if qt:
            in_use.add(qt)
    made = 0
    start = int(rec.get("count") or 0) % len(EDITS)
    order = EDITS[start:] + EDITS[:start]
    for edit in order:
        if made >= remaining:
            break
        if edit["title"].strip().lower() in in_use:
            log(f"Skipping duplicate edit: {edit['title']}")
            continue
        log(f"Making Reel Maker PC edit: {edit['title']}")
        tmp = Path(tempfile.mkdtemp(prefix="reel-edit-out-"))
        try:
            mp4 = tmp / f"{edit['id']}.mp4"
            thumb = tmp / f"{edit['id']}-cover.png"
            info = build_edit(edit, mp4, thumb)
            if out_dir is not None:
                out_dir.mkdir(parents=True, exist_ok=True)
                keep = out_dir / f"{edit['id']}.mp4"
                keep_thumb = out_dir / f"{edit['id']}-cover.png"
                shutil.copyfile(mp4, keep)
                shutil.copyfile(thumb, keep_thumb)
                info["path"] = str(keep)
            else:
                queued = _queue_edit(edit, mp4, thumb, info)
                info["path"] = str(queued)
                rec["count"] = int(rec.get("count") or 0) + 1
                rec.setdefault("titles", []).append(edit["title"])
                save_state(state)
                in_use.add(edit["title"].strip().lower())
            made += 1
            log(
                f"Done: {edit['title']} • {info.get('seconds')}s • "
                f"{round(info['size'] / 1_000_000, 1)} MB • {info['took_seconds']}s build • "
                f"{Path(info['path']).name}"
            )
        except Exception as exc:
            log(f"Failed to make '{edit['title']}': {exc}")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    log(f"Reel Maker PC edits finished with {made} video(s).")
    return made


def main(argv: list[str]) -> int:
    limit = 2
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
        log(f"Reel Maker edit error: {exc}")
        return 1
    finally:
        try:
            import reel_maker
            reel_maker.close_browser()
        except Exception:
            pass


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
