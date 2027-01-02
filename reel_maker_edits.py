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
import random
import re
import shutil
import sys
import tempfile
import time
import wave
from datetime import datetime, timezone
from pathlib import Path

from reel_maker_topics import build_extra_edits, _AREA_GOALS

ROOT = Path(__file__).resolve().parent
QUEUE_DIR = ROOT / "queue"
STATE_FILE = ROOT / "reel_maker_edits_state.json"
SITE_URL = "https://reel-maker-jr.web.app/"
# Reel Maker's built-in Phonk is 135 BPM; each edit here gets its own track.

EDITS = [
    {
        "id": "gpu_vram_edit",
        "title": "Top 10 GPUs for Local AI Edit | Most VRAM #shorts",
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
    {
        "id": "ram_edit",
        "title": "Top 10 DDR5 RAM Kits Edit | Best Memory #shorts",
        "art_word": "RAM",
        "hook": ("TOP 10 DDR5 RAM KITS", "BEST MEMORY FOR GAMING"),
        "outro": ("HOW MUCH RAM DO YOU USE?", "FOLLOW FOR MORE PC EDITS"),
        "description": (
            "Fast PC edit with loud Phonk beat: top 10 DDR5 RAM kits for gaming in 2026.\n\n"
            "10. 16GB DDR5-5600 CL40 — budget starter kit\n"
            "9. 16GB DDR5-6000 CL36 — faster 16GB kit\n"
            "8. 32GB DDR5-5200 CL40 — cheap 32GB kit\n"
            "7. 32GB DDR5-6000 CL36 — value 6000 kit\n"
            "6. 32GB DDR5-6000 CL32 — fast gaming kit\n"
            "5. 32GB DDR5-6400 CL32 — tuning kit\n"
            "4. 48GB DDR5-6400 CL32 — games plus work\n"
            "3. 64GB DDR5-5600 CL36 — big capacity kit\n"
            "2. 64GB DDR5-6000 CL30 — fast large kit\n"
            "1. 32GB DDR5-6000 CL30 — best overall value\n\n"
            "Turn on EXPO or XMP in BIOS to get the full speed.\n"
            "Order is Master_YT picks, not lab benchmarks.\n"
            "#shorts #pc #ram #ddr5 #pcparts #pcbuild #edit #phonk"
        ),
        "tags": ["RAM", "DDR5", "PC memory", "PC parts", "gaming PC", "PC build",
                 "EXPO", "XMP", "top 10", "PC edit", "phonk edit", "shorts"],
        "parts": [
            ("#10", "16GB DDR5-5600 CL40", "BUDGET STARTER KIT", "RAM", "#fb923c"),
            ("#9", "16GB DDR5-6000 CL36", "FASTER 16GB KIT", "RAM", "#fb923c"),
            ("#8", "32GB DDR5-5200 CL40", "CHEAP 32GB KIT", "RAM", "#facc15"),
            ("#7", "32GB DDR5-6000 CL36", "VALUE 6000 KIT", "RAM", "#facc15"),
            ("#6", "32GB DDR5-6000 CL32", "FAST GAMING KIT", "RAM", "#a3e635"),
            ("#5", "32GB DDR5-6400 CL32", "TUNING KIT", "RAM", "#4ade80"),
            ("#4", "48GB DDR5-6400 CL32", "GAMES PLUS WORK", "RAM", "#2dd4bf"),
            ("#3", "64GB DDR5-5600 CL36", "BIG CAPACITY KIT", "RAM", "#22d3ee"),
            ("#2", "64GB DDR5-6000 CL30", "FAST LARGE KIT", "RAM", "#38bdf8"),
            ("#1", "32GB DDR5-6000 CL30", "BEST OVERALL VALUE", "RAM", "#818cf8"),
        ],
    },
    {
        "id": "ssd_edit",
        "title": "Top 10 NVMe SSDs Edit | Fast Storage #shorts",
        "art_word": "SSD",
        "hook": ("TOP 10 NVME SSDs", "FAST STORAGE • 2026 EDIT"),
        "outro": ("WHICH SSD DO YOU USE?", "FOLLOW FOR MORE PC EDITS"),
        "description": (
            "Fast PC edit with loud Phonk beat: top 10 NVMe SSDs for a gaming PC in 2026.\n\n"
            "10. Kingston NV3 1TB — cheap everyday PCIe 4.0 drive\n"
            "9. WD Blue SN5000 1TB — low-power PCIe 4.0 pick\n"
            "8. Crucial P3 Plus 2TB — cheap big capacity\n"
            "7. Samsung 990 EVO 1TB — cool and efficient\n"
            "6. WD Black SN770 2TB — fast gaming drive\n"
            "5. Crucial T500 2TB — strong all-round PCIe 4.0\n"
            "4. SK hynix Platinum P41 2TB — high speed, low power\n"
            "3. Samsung 990 PRO 2TB — top PCIe 4.0 speed\n"
            "2. WD Black SN850X 4TB — big fast gaming drive\n"
            "1. Crucial T705 2TB — fastest PCIe 5.0 drive\n\n"
            "Check the rated MB/s and TBW before you buy.\n"
            "Order is Master_YT picks, not lab benchmarks.\n"
            "#shorts #pc #ssd #nvme #storage #pcparts #pcbuild #edit #phonk"
        ),
        "tags": ["SSD", "NVMe", "PCIe 5.0", "storage", "PC parts", "gaming PC",
                 "PC build", "Samsung 990 PRO", "WD Black", "PC edit", "phonk edit", "shorts"],
        "parts": [
            ("#10", "KINGSTON NV3", "1TB • CHEAP PCIE 4.0", "SSD", "#fb923c"),
            ("#9", "WD BLUE SN5000", "1TB • LOW POWER", "SSD", "#fb923c"),
            ("#8", "CRUCIAL P3 PLUS", "2TB • CHEAP BIG DRIVE", "SSD", "#facc15"),
            ("#7", "SAMSUNG 990 EVO", "1TB • COOL AND EFFICIENT", "SSD", "#facc15"),
            ("#6", "WD BLACK SN770", "2TB • FAST GAMING", "SSD", "#a3e635"),
            ("#5", "CRUCIAL T500", "2TB • ALL-ROUND PCIE 4.0", "SSD", "#4ade80"),
            ("#4", "SK HYNIX P41", "2TB • HIGH SPEED, LOW POWER", "SSD", "#2dd4bf"),
            ("#3", "SAMSUNG 990 PRO", "2TB • TOP PCIE 4.0 SPEED", "SSD", "#22d3ee"),
            ("#2", "WD BLACK SN850X", "4TB • BIG FAST GAMING", "SSD", "#38bdf8"),
            ("#1", "CRUCIAL T705", "2TB • FASTEST PCIE 5.0", "SSD", "#818cf8"),
        ],
    },
    {
        "id": "psu_edit",
        "title": "Top 10 PC Power Supplies Edit | Safe PSU #shorts",
        "art_word": "PSU",
        "hook": ("TOP 10 PC POWER SUPPLIES", "SAFE POWER • 2026 EDIT"),
        "outro": ("WHICH PSU IS IN YOUR PC?", "FOLLOW FOR MORE PC EDITS"),
        "description": (
            "Fast PC edit with loud Phonk beat: top 10 PC power supplies for a gaming build in 2026.\n\n"
            "10. MSI MAG A650BN 650W Bronze — cheap entry PSU\n"
            "9. Corsair CX750M 750W Bronze — simple 750W pick\n"
            "8. be quiet! Pure Power 12 M 750W Gold — quiet ATX 3.1\n"
            "7. Seasonic Focus GX-750 Gold — trusted 750W platform\n"
            "6. MSI MAG A850GL PCIE5 Gold — cheap ATX 3.0 850W\n"
            "5. Corsair RM850x Shift Gold — easy side cables\n"
            "4. Seasonic Focus GX-850 ATX 3.1 — safe modern 850W\n"
            "3. be quiet! Straight Power 12 1000W Platinum — quiet high-end\n"
            "2. Corsair HX1000i Platinum — clean 1000W power\n"
            "1. Seasonic Prime TX-1300 Titanium — top tier build\n\n"
            "Never use a cheap no-name PSU with a fast GPU.\n"
            "Order is Master_YT picks, not lab benchmarks.\n"
            "#shorts #pc #psu #powersupply #pcparts #pcbuild #edit #phonk"
        ),
        "tags": ["PSU", "power supply", "ATX 3.1", "80 Plus Gold", "PC parts", "gaming PC",
                 "PC build", "Corsair", "Seasonic", "be quiet", "PC edit", "phonk edit", "shorts"],
        "parts": [
            ("#10", "MSI MAG A650BN", "650W BRONZE • CHEAP ENTRY", "PSU", "#fb923c"),
            ("#9", "CORSAIR CX750M", "750W BRONZE • SIMPLE PICK", "PSU", "#fb923c"),
            ("#8", "PURE POWER 12 M", "750W GOLD • QUIET ATX 3.1", "PSU", "#facc15"),
            ("#7", "SEASONIC GX-750", "750W GOLD • TRUSTED", "PSU", "#facc15"),
            ("#6", "MSI MAG A850GL", "850W GOLD • ATX 3.0 VALUE", "PSU", "#a3e635"),
            ("#5", "CORSAIR RM850X SHIFT", "850W GOLD • SIDE CABLES", "PSU", "#4ade80"),
            ("#4", "SEASONIC GX-850", "850W GOLD • ATX 3.1 SAFE", "PSU", "#2dd4bf"),
            ("#3", "STRAIGHT POWER 12", "1000W PLATINUM • QUIET", "PSU", "#22d3ee"),
            ("#2", "CORSAIR HX1000I", "1000W PLATINUM • CLEAN POWER", "PSU", "#38bdf8"),
            ("#1", "SEASONIC PRIME TX", "1300W TITANIUM • TOP TIER", "PSU", "#818cf8"),
        ],
    },
    {
        "id": "cooler_edit",
        "title": "Top 10 CPU Coolers Edit | Best Cooling #shorts",
        "art_word": "COOL",
        "hook": ("TOP 10 CPU COOLERS", "BEST COOLING • 2026 EDIT"),
        "outro": ("AIR OR LIQUID?", "FOLLOW FOR MORE PC EDITS"),
        "description": (
            "Fast PC edit with loud Phonk beat: top 10 CPU coolers for gaming PCs in 2026.\n\n"
            "10. Cooler Master Hyper 212 Black — classic budget tower\n"
            "9. Thermalright Assassin X 120 R SE — cheap strong air\n"
            "8. DeepCool AK400 — clean budget tower\n"
            "7. Arctic Freezer 36 — great value tower\n"
            "6. DeepCool AK620 — dual tower value\n"
            "5. Thermalright Peerless Assassin 120 SE — best air value\n"
            "4. Thermalright Phantom Spirit 120 SE — stronger dual tower\n"
            "3. Noctua NH-D15 G2 — premium quiet air\n"
            "2. Arctic Liquid Freezer III 360 — best value AIO\n"
            "1. Corsair iCUE LINK TITAN 360 RX — top cooling and looks\n\n"
            "Check case clearance and CPU socket support first.\n"
            "Order is Master_YT picks, not lab benchmarks.\n"
            "#shorts #pc #cpucooler #aircooler #aio #pcparts #pcbuild #edit #phonk"
        ),
        "tags": ["CPU cooler", "air cooler", "AIO", "PC cooling", "PC parts", "gaming PC",
                 "PC build", "Noctua", "Arctic", "Thermalright", "PC edit", "phonk edit", "shorts"],
        "parts": [
            ("#10", "HYPER 212 BLACK", "CLASSIC BUDGET TOWER", "AIR", "#fb923c"),
            ("#9", "ASSASSIN X 120", "CHEAP STRONG AIR", "AIR", "#fb923c"),
            ("#8", "DEEPCOOL AK400", "CLEAN BUDGET TOWER", "AIR", "#facc15"),
            ("#7", "ARCTIC FREEZER 36", "GREAT VALUE TOWER", "AIR", "#facc15"),
            ("#6", "DEEPCOOL AK620", "DUAL TOWER VALUE", "AIR", "#a3e635"),
            ("#5", "PEERLESS ASSASSIN", "BEST AIR VALUE", "AIR", "#4ade80"),
            ("#4", "PHANTOM SPIRIT 120", "STRONGER DUAL TOWER", "AIR", "#2dd4bf"),
            ("#3", "NOCTUA NH-D15 G2", "PREMIUM QUIET AIR", "AIR", "#22d3ee"),
            ("#2", "LIQUID FREEZER III", "360MM • BEST VALUE AIO", "AIO", "#38bdf8"),
            ("#1", "TITAN 360 RX", "TOP COOLING AND LOOKS", "AIO", "#818cf8"),
        ],
    },
    {
        "id": "case_edit",
        "title": "Top 10 PC Cases Edit | Best Airflow #shorts",
        "art_word": "CASE",
        "hook": ("TOP 10 PC CASES", "BEST AIRFLOW • 2026 EDIT"),
        "outro": ("WHICH CASE DO YOU LIKE?", "FOLLOW FOR MORE PC EDITS"),
        "description": (
            "Fast PC edit with loud Phonk beat: top 10 PC cases for airflow and easy builds in 2026.\n\n"
            "10. NZXT H5 Flow — clean compact airflow\n"
            "9. Corsair 4000D Airflow — popular mid-tower\n"
            "8. Fractal Design North — wood look with airflow\n"
            "7. Cooler Master NR200P — small ITX favorite\n"
            "6. Phanteks XT Pro Ultra — cheap mesh and fans\n"
            "5. Montech Air 903 MAX — big fans, low price\n"
            "4. be quiet! Shadow Base 800 — quiet airflow\n"
            "3. Lian Li O11 Dynamic EVO — display build layout\n"
            "2. Lian Li Lancool 216 — best airflow value\n"
            "1. Fractal Design Torrent — top open airflow\n\n"
            "Check GPU length and cooler height before you buy.\n"
            "Order is Master_YT picks, not lab benchmarks.\n"
            "#shorts #pc #pccase #airflow #pcparts #pcbuild #edit #phonk"
        ),
        "tags": ["PC case", "airflow", "PC build", "PC parts", "gaming PC", "Lian Li",
                 "Fractal Design", "NZXT", "Corsair", "PC edit", "phonk edit", "shorts"],
        "parts": [
            ("#10", "NZXT H5 FLOW", "CLEAN COMPACT AIRFLOW", "CASE", "#fb923c"),
            ("#9", "CORSAIR 4000D", "POPULAR AIRFLOW MID-TOWER", "CASE", "#fb923c"),
            ("#8", "FRACTAL NORTH", "WOOD LOOK WITH AIRFLOW", "CASE", "#facc15"),
            ("#7", "COOLER MASTER NR200P", "SMALL ITX FAVORITE", "CASE", "#facc15"),
            ("#6", "PHANTEKS XT PRO ULTRA", "CHEAP MESH AND FANS", "CASE", "#a3e635"),
            ("#5", "MONTECH AIR 903 MAX", "BIG FANS, LOW PRICE", "CASE", "#4ade80"),
            ("#4", "SHADOW BASE 800", "QUIET AIRFLOW", "CASE", "#2dd4bf"),
            ("#3", "O11 DYNAMIC EVO", "DISPLAY BUILD LAYOUT", "CASE", "#22d3ee"),
            ("#2", "LIAN LI LANCOOL 216", "BEST AIRFLOW VALUE", "CASE", "#38bdf8"),
            ("#1", "FRACTAL TORRENT", "TOP OPEN AIRFLOW", "CASE", "#818cf8"),
        ],
    },
    {
        "id": "board_edit",
        "title": "Top 10 Gaming Motherboards Edit | Best Boards #shorts",
        "art_word": "BOARD",
        "hook": ("TOP 10 GAMING MOTHERBOARDS", "AM5 + INTEL • 2026 EDIT"),
        "outro": ("WHICH BOARD DO YOU USE?", "FOLLOW FOR MORE PC EDITS"),
        "description": (
            "Fast PC edit with loud Phonk beat: top 10 gaming motherboards for 2026.\n\n"
            "10. MSI PRO B650M-A WiFi — simple AM5 base\n"
            "9. ASRock B650M Pro RS — cheap AM5 value\n"
            "8. Gigabyte B650 Eagle AX — solid budget AM5\n"
            "7. MSI MAG B650 Tomahawk WiFi — popular AM5 pick\n"
            "6. ASUS TUF Gaming B650-PLUS WiFi — tough mid-range\n"
            "5. MSI MAG B850 Tomahawk WiFi — strong new AM5\n"
            "4. ASUS ROG Strix B650E-F — fast PCIe 5.0 AM5\n"
            "3. Gigabyte X870E Aorus Elite — high-end AM5\n"
            "2. ASRock X870E Taichi — top AM5 features\n"
            "1. ASUS ROG Strix X870E-E — premium AM5 board\n\n"
            "Intel pick: MSI MAG Z890 Tomahawk WiFi for Core Ultra CPUs.\n"
            "Order is Master_YT picks, not lab benchmarks.\n"
            "#shorts #pc #motherboard #am5 #pcparts #pcbuild #edit #phonk"
        ),
        "tags": ["motherboard", "AM5", "B650", "X870E", "PC parts", "gaming PC",
                 "PC build", "ASUS", "MSI", "Gigabyte", "PC edit", "phonk edit", "shorts"],
        "parts": [
            ("#10", "MSI PRO B650M-A", "SIMPLE AM5 BASE", "BOARD", "#fb923c"),
            ("#9", "ASROCK B650M PRO RS", "CHEAP AM5 VALUE", "BOARD", "#fb923c"),
            ("#8", "GIGABYTE B650 EAGLE", "SOLID BUDGET AM5", "BOARD", "#facc15"),
            ("#7", "B650 TOMAHAWK", "POPULAR AM5 PICK", "BOARD", "#facc15"),
            ("#6", "TUF B650-PLUS", "TOUGH MID-RANGE", "BOARD", "#a3e635"),
            ("#5", "B850 TOMAHAWK", "STRONG NEW AM5", "BOARD", "#4ade80"),
            ("#4", "ROG STRIX B650E-F", "FAST PCIE 5.0 AM5", "BOARD", "#2dd4bf"),
            ("#3", "X870E AORUS ELITE", "HIGH-END AM5", "BOARD", "#22d3ee"),
            ("#2", "ASROCK X870E TAICHI", "TOP AM5 FEATURES", "BOARD", "#38bdf8"),
            ("#1", "ROG STRIX X870E-E", "PREMIUM AM5 BOARD", "BOARD", "#818cf8"),
        ],
    },
    {
        "id": "monitor_edit",
        "title": "Top 10 Gaming Monitors Edit | Best Displays #shorts",
        "art_word": "MON",
        "hook": ("TOP 10 GAMING MONITORS", "BEST DISPLAYS • 2026 EDIT"),
        "outro": ("WHAT MONITOR DO YOU PLAY ON?", "FOLLOW FOR MORE PC EDITS"),
        "description": (
            "Fast PC edit with loud Phonk beat: top 10 gaming monitors for 2026.\n\n"
            "10. AOC 24G2SP — cheap 1080p 165Hz IPS\n"
            "9. LG 27GN800 — 1440p 144Hz IPS\n"
            "8. Gigabyte M27Q — 1440p 170Hz flat IPS\n"
            "7. LG 27GP850 — fast 1440p 180Hz IPS\n"
            "6. Samsung Odyssey G7 — 1440p 240Hz curved VA\n"
            "5. ASUS ROG Swift PG27AQDM — 1440p 240Hz OLED\n"
            "4. LG 27GR95QE — 1440p 240Hz OLED\n"
            "3. Alienware AW3423DWF — 34-inch QD-OLED\n"
            "2. Samsung Odyssey OLED G9 — super-wide OLED\n"
            "1. LG 32GS95UE — 4K 240Hz OLED\n\n"
            "Match the monitor to your GPU for smooth frames.\n"
            "Order is Master_YT picks, not lab benchmarks.\n"
            "#shorts #pc #monitor #gamingmonitor #oled #pcsetup #edit #phonk"
        ),
        "tags": ["gaming monitor", "monitor", "OLED", "1440p", "4K", "PC setup",
                 "gaming PC", "LG", "Samsung", "ASUS", "PC edit", "phonk edit", "shorts"],
        "parts": [
            ("#10", "AOC 24G2SP", "1080P 165HZ IPS • CHEAP", "MON", "#fb923c"),
            ("#9", "LG 27GN800", "1440P 144HZ IPS", "MON", "#fb923c"),
            ("#8", "GIGABYTE M27Q", "1440P 170HZ FLAT IPS", "MON", "#facc15"),
            ("#7", "LG 27GP850", "1440P 180HZ FAST IPS", "MON", "#facc15"),
            ("#6", "ODYSSEY G7", "1440P 240HZ CURVED VA", "MON", "#a3e635"),
            ("#5", "ROG PG27AQDM", "1440P 240HZ OLED", "MON", "#4ade80"),
            ("#4", "LG 27GR95QE", "1440P 240HZ OLED", "MON", "#4ade80"),
            ("#3", "ALIENWARE AW3423DWF", "34-INCH QD-OLED", "MON", "#2dd4bf"),
            ("#2", "ODYSSEY OLED G9", "SUPER-WIDE OLED", "MON", "#38bdf8"),
            ("#1", "LG 32GS95UE", "4K 240HZ OLED", "MON", "#818cf8"),
        ],
    },
    {
        "id": "budget_edit",
        "title": "Best Budget Gaming PC Edit | Under $700 #shorts",
        "art_word": "PC",
        "hook": ("BEST BUDGET GAMING PC", "UNDER $700 • 2026 EDIT"),
        "outro": ("WHAT WOULD YOU CHANGE?", "FOLLOW FOR MORE PC EDITS"),
        "description": (
            "Fast PC edit with loud Phonk beat: the best parts for a budget gaming PC under $700.\n\n"
            "10. Montech X3 Mesh case — cheap mesh airflow\n"
            "9. 650W 80+ Bronze PSU — safe power\n"
            "8. Thermalright Assassin X 120 — cheap air cooler\n"
            "7. 1TB PCIe 4.0 NVMe SSD — fast storage\n"
            "6. 16GB DDR5-5600 RAM — enough for gaming\n"
            "5. B650M WiFi board — AM5 upgrade path\n"
            "4. Ryzen 5 7600 — strong six-core CPU\n"
            "3. RTX 4060 8GB — other GPU pick\n"
            "2. RX 7600 8GB — best value GPU\n"
            "1. Total under $700 — smart budget plan\n\n"
            "Prices change; check local deals before you buy.\n"
            "Order is Master_YT picks, not lab benchmarks.\n"
            "#shorts #pc #budgetpc #gamingpc #pcbuild #pcparts #edit #phonk"
        ),
        "tags": ["budget PC", "gaming PC", "PC build", "PC parts", "RX 7600", "Ryzen 5 7600",
                 "B650", "cheap PC", "PC edit", "phonk edit", "shorts"],
        "parts": [
            ("#10", "MONTECH X3 MESH", "CHEAP MESH AIRFLOW CASE", "CASE", "#fb923c"),
            ("#9", "650W BRONZE PSU", "SAFE POWER FOR BUDGET", "PSU", "#fb923c"),
            ("#8", "ASSASSIN X 120", "CHEAP AIR COOLER", "AIR", "#facc15"),
            ("#7", "1TB NVME SSD", "FAST PCIE 4.0 STORAGE", "SSD", "#facc15"),
            ("#6", "16GB DDR5-5600", "ENOUGH FOR GAMING", "RAM", "#a3e635"),
            ("#5", "B650M WIFI BOARD", "AM5 UPGRADE PATH", "BOARD", "#4ade80"),
            ("#4", "RYZEN 5 7600", "STRONG SIX-CORE CPU", "CPU", "#2dd4bf"),
            ("#3", "RTX 4060 8GB", "OTHER GPU PICK", "GPU", "#22d3ee"),
            ("#2", "RX 7600 8GB", "BEST VALUE GPU", "GPU", "#38bdf8"),
            ("#1", "TOTAL UNDER $700", "SMART BUDGET PLAN", "PC", "#818cf8"),
        ],
    },
    {
        "id": "airflow_edit",
        "title": "Top 10 PC Airflow Tips Edit | Cooler PC #shorts",
        "art_word": "AIR",
        "hook": ("TOP 10 PC AIRFLOW TIPS", "COOLER AND QUIETER PC"),
        "outro": ("WHICH TIP WILL YOU TRY?", "FOLLOW FOR MORE PC EDITS"),
        "description": (
            "Fast PC edit with loud Phonk beat: 10 PC airflow tips for lower temperatures.\n\n"
            "10. Add a top exhaust fan\n"
            "9. Clean the dust filters\n"
            "8. Manage the cables\n"
            "7. Set a quiet fan curve\n"
            "6. Keep positive pressure\n"
            "5. Use good thermal paste\n"
            "4. Pick a mesh front panel\n"
            "3. Use a tower air cooler\n"
            "2. Two intake, one exhaust\n"
            "1. Clear path for air\n\n"
            "Simple PC cooling tips from Master_YT.\n"
            "#shorts #pc #airflow #pccooling #pctips #pcbuild #edit #phonk"
        ),
        "tags": ["PC airflow", "PC cooling", "PC tips", "fan curve", "PC build", "gaming PC",
                 "temperatures", "PC edit", "phonk edit", "shorts"],
        "parts": [
            ("#10", "TOP EXHAUST FAN", "PULL HOT AIR OUT", "AIR", "#fb923c"),
            ("#9", "CLEAN DUST FILTERS", "BETTER AIR FLOW", "AIR", "#fb923c"),
            ("#8", "MANAGE CABLES", "NO BLOCKED AIR", "AIR", "#facc15"),
            ("#7", "QUIET FAN CURVE", "LESS NOISE, SAME COOL", "AIR", "#facc15"),
            ("#6", "POSITIVE PRESSURE", "LESS DUST INSIDE", "AIR", "#a3e635"),
            ("#5", "GOOD THERMAL PASTE", "BETTER CPU CONTACT", "PASTE", "#4ade80"),
            ("#4", "MESH FRONT PANEL", "EASY COOL AIR INTAKE", "CASE", "#2dd4bf"),
            ("#3", "TOWER AIR COOLER", "QUIET AND RELIABLE", "AIR", "#22d3ee"),
            ("#2", "2 INTAKE, 1 EXHAUST", "SIMPLE FAN BALANCE", "AIR", "#38bdf8"),
            ("#1", "CLEAR AIR PATH", "FRONT TO BACK FLOW", "AIR", "#818cf8"),
        ],
    },
    {
        "id": "bottleneck_edit",
        "title": "Top 10 PC Bottleneck Signs Edit | Fix Slow PC #shorts",
        "art_word": "SLOW",
        "hook": ("TOP 10 BOTTLENECK SIGNS", "IS YOUR PC HOLDING BACK?"),
        "outro": ("WHICH PART BOTTLENECKS YOU?", "FOLLOW FOR MORE PC EDITS"),
        "description": (
            "Fast PC edit with loud Phonk beat: 10 signs your PC has a bottleneck.\n\n"
            "1. 8GB RAM in 2026 — too small for new games\n"
            "2. New GPU, same old FPS — the CPU cannot feed the GPU\n"
            "3. Desktop lag while a game runs — too little RAM or CPU cores\n"
            "4. Loud fans but low FPS — check the cooler and power limit\n"
            "5. One CPU core at 100% — one thread limits the game\n"
            "6. RAM near full in games — the game uses all memory\n"
            "7. Slow load times — an old drive holds you back\n"
            "8. Stutter and frame spikes — check RAM, CPU and drive\n"
            "9. Big FPS drops in busy scenes — check CPU and RAM\n"
            "10. GPU usage low, CPU usage high — the CPU is the limit\n\n"
            "Check your parts in Task Manager while you game.\n"
            "#shorts #pc #gaming #pcparts #bottleneck #pctips #edit #phonk"
        ),
        "tags": ["PC bottleneck", "PC tips", "gaming PC", "PC upgrade", "GPU", "CPU",
                 "RAM", "FPS", "PC edit", "phonk edit", "shorts"],
        "parts": [
            ("#10", "GPU USAGE LOW", "CPU IS WORKING TOO HARD", "GPU", "#fb923c"),
            ("#9", "FPS DROPS IN FIGHTS", "BIG SPIKES IN BUSY SCENES", "FPS", "#fb923c"),
            ("#8", "STUTTER AND SPIKES", "FRAME TIME IS NOT SMOOTH", "FPS", "#facc15"),
            ("#7", "SLOW LOAD TIMES", "OLD DRIVE HOLDS YOU BACK", "SSD", "#facc15"),
            ("#6", "RAM NEAR FULL", "GAME USES ALL MEMORY", "RAM", "#a3e635"),
            ("#5", "ONE CORE AT 100%", "ONE THREAD LIMITS THE GAME", "CPU", "#4ade80"),
            ("#4", "LOUD FANS, LOW FPS", "CHECK COOLER AND POWER LIMIT", "TEMP", "#2dd4bf"),
            ("#3", "DESKTOP LAG IN GAME", "TOO LITTLE RAM OR CORES", "PC", "#22d3ee"),
            ("#2", "NEW GPU, OLD FPS", "CPU CANNOT FEED THE GPU", "GPU", "#38bdf8"),
            ("#1", "8GB RAM IN 2026", "TOO SMALL FOR NEW GAMES", "RAM", "#818cf8"),
        ],
    },
    {
        "id": "free_upgrade_edit",
        "title": "Top 10 Free PC Upgrades Edit | More FPS #shorts",
        "art_word": "FREE",
        "hook": ("TOP 10 FREE PC UPGRADES", "MORE FPS FOR ZERO COST"),
        "outro": ("WHICH FREE UPGRADE HELPED?", "FOLLOW FOR MORE PC EDITS"),
        "description": (
            "Fast PC edit with loud Phonk beat: 10 free things that make your PC faster.\n\n"
            "1. New thermal paste — stop CPU throttling\n"
            "2. Clean cable airflow — cooler parts run faster\n"
            "3. Turn on Game Mode — fewer background tasks\n"
            "4. Turn off extra overlays — fewer stutters\n"
            "5. Free disk space — keep 15% of the SSD empty\n"
            "6. Enable XMP or EXPO — full RAM speed in BIOS\n"
            "7. Set the high power plan — full CPU speed\n"
            "8. Update drivers — fixes and new features\n"
            "9. Close startup apps — faster boot and more free RAM\n"
            "10. Clean the dust — less heat, more speed\n\n"
            "All of these cost nothing but a few minutes.\n"
            "#shorts #pc #gaming #pctips #fps #pcbuild #edit #phonk"
        ),
        "tags": ["free PC upgrade", "PC tips", "more FPS", "gaming PC", "PC speed", "XMP",
                 "EXPO", "PC edit", "phonk edit", "shorts"],
        "parts": [
            ("#10", "CLEAN THE DUST", "LESS HEAT, MORE SPEED", "AIR", "#fb923c"),
            ("#9", "CLOSE STARTUP APPS", "FASTER BOOT, MORE RAM", "WIN", "#fb923c"),
            ("#8", "UPDATE DRIVERS", "FIXES AND NEW FEATURES", "WIN", "#facc15"),
            ("#7", "HIGH POWER PLAN", "FULL CPU SPEED", "WIN", "#facc15"),
            ("#6", "XMP OR EXPO", "FULL RAM SPEED IN BIOS", "RAM", "#a3e635"),
            ("#5", "FREE DISK SPACE", "KEEP 15% OF SSD EMPTY", "SSD", "#4ade80"),
            ("#4", "OFF EXTRA OVERLAYS", "FEWER STUTTERS", "FPS", "#2dd4bf"),
            ("#3", "GAME MODE ON", "FEWER BACKGROUND TASKS", "WIN", "#22d3ee"),
            ("#2", "CLEAN CABLE AIRFLOW", "COOLER PARTS RUN FASTER", "AIR", "#38bdf8"),
            ("#1", "NEW THERMAL PASTE", "STOP CPU THROTTLING", "PASTE", "#818cf8"),
        ],
    },
    {
        "id": "myths_edit",
        "title": "Top 10 PC Myths Edit | Don't Waste Money #shorts",
        "art_word": "MYTH",
        "hook": ("TOP 10 PC MYTHS", "DO NOT WASTE YOUR MONEY"),
        "outro": ("WHICH MYTH DID YOU BELIEVE?", "FOLLOW FOR MORE PC EDITS"),
        "description": (
            "Fast PC edit with loud Phonk beat: 10 common PC myths, checked.\n\n"
            "1. Price always equals performance — check real benchmarks first\n"
            "2. 16GB is always enough — some new games need 32GB\n"
            "3. An AIO cooler adds FPS — only if the CPU overheats\n"
            "4. Higher Hz means more FPS — the monitor shows frames, the GPU makes them\n"
            "5. RGB makes it faster — lights do not add FPS\n"
            "6. An expensive PSU adds FPS — a good PSU is safe, not fast\n"
            "7. A bottleneck is always the GPU — CPU and RAM count too\n"
            "8. More cores means better games — games love fast cores\n"
            "9. An SSD makes games faster — it cuts load times, not raises FPS\n"
            "10. More RAM means more FPS — only when RAM is full\n\n"
            "Simple advice from Master_YT. Check benchmarks before you buy.\n"
            "#shorts #pc #gaming #pctips #pcbuild #pcmyths #edit #phonk"
        ),
        "tags": ["PC myths", "PC tips", "gaming PC", "PC build", "PC parts", "GPU", "CPU",
                 "RAM", "SSD", "PC edit", "phonk edit", "shorts"],
        "parts": [
            ("#10", "MORE RAM = MORE FPS", "ONLY WHEN RAM IS FULL", "RAM", "#fb923c"),
            ("#9", "SSD = MORE FPS", "IT CUTS LOADS, NOT RAISES FPS", "SSD", "#fb923c"),
            ("#8", "MORE CORES = BETTER", "GAMES LOVE FAST CORES", "CPU", "#facc15"),
            ("#7", "BOTTLENECK IS GPU", "CPU AND RAM COUNT TOO", "PC", "#facc15"),
            ("#6", "BIG PSU = MORE FPS", "A GOOD PSU IS SAFE, NOT FAST", "PSU", "#a3e635"),
            ("#5", "RGB MAKES IT FAST", "LIGHTS DO NOT ADD FPS", "RGB", "#4ade80"),
            ("#4", "HZ = MORE FPS", "HZ SHOWS FRAMES, GPU MAKES THEM", "MON", "#2dd4bf"),
            ("#3", "AIO = MORE FPS", "ONLY IF THE CPU OVERHEATS", "COOL", "#22d3ee"),
            ("#2", "16GB IS ENOUGH", "SOME NEW GAMES NEED 32GB", "RAM", "#38bdf8"),
            ("#1", "PRICE = PERFORMANCE", "CHECK REAL BENCHMARKS FIRST", "GPU", "#818cf8"),
        ],
    },
    {
        "id": "quiet_edit",
        "title": "Top 10 Ways to Make Your PC Quieter Edit #shorts",
        "art_word": "QUIET",
        "hook": ("TOP 10 PC QUIET TIPS", "SILENT PC, SAME SPEED"),
        "outro": ("IS YOUR PC LOUD?", "FOLLOW FOR MORE PC EDITS"),
        "description": (
            "Fast PC edit with loud Phonk beat: 10 ways to make your PC quieter.\n\n"
            "1. Set an FPS limit — it can stop GPU coil whine\n"
            "2. Use an airflow case — less restriction, less noise\n"
            "3. Use a big quiet cooler — big fans spin slower\n"
            "4. Set fans by temperature — use a fan control app\n"
            "5. Make a quiet fan curve — lower fan speed at idle\n"
            "6. Undervolt the GPU — less power, less noise\n"
            "7. Use good case feet — less desk rumble\n"
            "8. Use soft fan mounts — less vibration noise\n"
            "9. Use an SSD, no hard drive — an SSD is silent\n"
            "10. Move the PC off the floor — less dust and less noise\n\n"
            "Quiet fans need good airflow first.\n"
            "#shorts #pc #gaming #pctips #quietpc #pcbuild #edit #phonk"
        ),
        "tags": ["quiet PC", "PC noise", "fan curve", "PC tips", "PC cooling", "gaming PC",
                 "undervolt", "PC edit", "phonk edit", "shorts"],
        "parts": [
            ("#10", "PC OFF THE FLOOR", "LESS DUST AND LESS NOISE", "AIR", "#fb923c"),
            ("#9", "NO HARD DRIVE", "AN SSD IS SILENT", "SSD", "#fb923c"),
            ("#8", "SOFT FAN MOUNTS", "LESS VIBRATION NOISE", "AIR", "#facc15"),
            ("#7", "GOOD CASE FEET", "LESS DESK RUMBLE", "CASE", "#facc15"),
            ("#6", "UNDERVOLT THE GPU", "LESS POWER, LESS NOISE", "GPU", "#a3e635"),
            ("#5", "QUIET FAN CURVE", "LOWER SPEED AT IDLE", "AIR", "#4ade80"),
            ("#4", "FAN CONTROL APP", "SET FANS BY TEMPERATURE", "APP", "#2dd4bf"),
            ("#3", "BIG QUIET COOLER", "BIG FANS SPIN SLOWER", "COOL", "#22d3ee"),
            ("#2", "AIRFLOW CASE", "LESS RESTRICTION, LESS NOISE", "CASE", "#38bdf8"),
            ("#1", "SET AN FPS LIMIT", "CAN STOP GPU COIL WHINE", "GPU", "#818cf8"),
        ],
    },
    {
        "id": "win11_settings_edit",
        "title": "Top 10 Windows 11 Speed Settings Edit | Faster PC #shorts",
        "art_word": "WIN",
        "hook": ("TOP 10 WINDOWS 11 SETTINGS", "MAKE YOUR PC FASTER"),
        "outro": ("WHICH SETTING WILL YOU CHANGE?", "FOLLOW FOR MORE PC EDITS"),
        "description": (
            "Fast PC edit with loud Phonk beat: 10 Windows 11 settings that help PC speed.\n\n"
            "1. Update your graphics driver — new fixes and speed\n"
            "2. Turn on Game Mode — fewer background tasks\n"
            "3. Set the high power mode — full CPU performance\n"
            "4. Turn off notifications — no popups in games\n"
            "5. Limit Delivery Optimization — stop extra uploads\n"
            "6. Clean startup apps — faster boot\n"
            "7. Pause OneDrive sync while you game\n"
            "8. Turn off animations — snappy Windows\n"
            "9. Turn off transparency — less GPU load on the desktop\n"
            "10. Turn on Storage Sense — keep space free\n\n"
            "Simple Windows tips from Master_YT.\n"
            "#shorts #pc #windows11 #pctips #fasterpc #gaming #edit #phonk"
        ),
        "tags": ["Windows 11", "Windows tips", "faster PC", "PC tips", "PC speed", "gaming PC",
                 "PC edit", "phonk edit", "shorts"],
        "parts": [
            ("#10", "STORAGE SENSE", "KEEP SPACE FREE", "WIN", "#fb923c"),
            ("#9", "OFF TRANSPARENCY", "LESS GPU LOAD ON DESKTOP", "WIN", "#fb923c"),
            ("#8", "OFF ANIMATIONS", "SNAPPY WINDOWS", "WIN", "#facc15"),
            ("#7", "PAUSE ONEDRIVE", "NO SYNC WHILE YOU GAME", "WIN", "#facc15"),
            ("#6", "CLEAN STARTUP APPS", "FASTER BOOT", "WIN", "#a3e635"),
            ("#5", "DELIVERY OPTIMIZATION", "STOP EXTRA UPLOADS", "WIN", "#4ade80"),
            ("#4", "OFF NOTIFICATIONS", "NO POPUPS IN GAMES", "WIN", "#2dd4bf"),
            ("#3", "HIGH POWER MODE", "FULL CPU PERFORMANCE", "WIN", "#22d3ee"),
            ("#2", "GAME MODE ON", "FEWER BACKGROUND TASKS", "WIN", "#38bdf8"),
            ("#1", "GPU DRIVER UPDATE", "NEW FIXES AND SPEED", "GPU", "#818cf8"),
        ],
    },
    {
        "id": "laptop_edit",
        "title": "Top 10 Gaming Laptop Tips Edit | More FPS #shorts",
        "art_word": "LAP",
        "hook": ("TOP 10 GAMING LAPTOP TIPS", "MORE FPS WHILE PLUGGED IN"),
        "outro": ("WHAT LAPTOP DO YOU GAME ON?", "FOLLOW FOR MORE PC EDITS"),
        "description": (
            "Fast PC edit with loud Phonk beat: 10 tips for more FPS on a gaming laptop.\n\n"
            "1. Use 1080p or 1440p, not 4K — the laptop screen is small\n"
            "2. Check for dual channel RAM — it is a big laptop FPS boost\n"
            "3. Set an FPS limit — less heat and steady frames\n"
            "4. Use performance mode — full fan and power limit\n"
            "5. Plug in the power — battery mode cuts FPS\n"
            "6. Update the GPU driver — laptop drivers matter\n"
            "7. Turn off the keyboard light — saves power and heat\n"
            "8. Lower game settings — easier for the small cooler\n"
            "9. Clean the vents — dust blocks airflow\n"
            "10. Raise the back edge — more air for the fans\n\n"
            "Simple laptop tips from Master_YT.\n"
            "#shorts #pc #gaminglaptop #laptop #pctips #fps #edit #phonk"
        ),
        "tags": ["gaming laptop", "laptop tips", "more FPS", "PC tips", "FPS", "gaming PC",
                 "PC edit", "phonk edit", "shorts"],
        "parts": [
            ("#10", "RAISE THE BACK", "MORE AIR FOR THE FANS", "LAP", "#fb923c"),
            ("#9", "CLEAN THE VENTS", "DUST BLOCKS AIRFLOW", "LAP", "#fb923c"),
            ("#8", "LOWER GAME SETTINGS", "EASIER FOR SMALL COOLING", "FPS", "#facc15"),
            ("#7", "OFF KEYBOARD LIGHT", "SAVES POWER AND HEAT", "LAP", "#facc15"),
            ("#6", "UPDATE GPU DRIVER", "LAPTOP DRIVERS MATTER", "GPU", "#a3e635"),
            ("#5", "PLUG IN POWER", "BATTERY MODE CUTS FPS", "PWR", "#4ade80"),
            ("#4", "PERFORMANCE MODE", "FULL FAN AND POWER LIMIT", "PWR", "#2dd4bf"),
            ("#3", "FPS LIMIT ON", "LESS HEAT, STEADY FRAMES", "FPS", "#22d3ee"),
            ("#2", "DUAL CHANNEL RAM", "BIG FPS BOOST ON LAPTOPS", "RAM", "#38bdf8"),
            ("#1", "1080P OR 1440P", "NOT 4K ON A SMALL SCREEN", "LAP", "#818cf8"),
        ],
    },
    {
        "id": "pc_terms_edit",
        "title": "Top 10 PC Terms Every Gamer Should Know Edit #shorts",
        "art_word": "TERM",
        "hook": ("TOP 10 PC TERMS", "KNOW YOUR PARTS"),
        "outro": ("WHICH TERM CONFUSED YOU?", "FOLLOW FOR MORE PC EDITS"),
        "description": (
            "Fast PC edit with loud Phonk beat: 10 PC terms every gamer should know.\n\n"
            "1. FPS — frames per second\n"
            "2. Frame time — the time to make one frame\n"
            "3. NVMe SSD — fast M.2 storage\n"
            "4. DLSS or FSR — upscaling for more FPS\n"
            "5. XMP or EXPO — the full RAM speed setting in BIOS\n"
            "6. Overclock — run a part faster than stock\n"
            "7. Bottleneck — one part limits the whole PC\n"
            "8. Hz — monitor refreshes per second\n"
            "9. VRAM — memory on the graphics card\n"
            "10. PSU — power supply unit\n\n"
            "Simple PC words from Master_YT.\n"
            "#shorts #pc #pctips #pcparts #gaming #pcbuild #edit #phonk"
        ),
        "tags": ["PC terms", "PC basics", "PC tips", "PC parts", "FPS", "VRAM", "PSU",
                 "PC build", "PC edit", "phonk edit", "shorts"],
        "parts": [
            ("#10", "PSU", "POWER SUPPLY UNIT", "PSU", "#fb923c"),
            ("#9", "VRAM", "MEMORY ON THE GRAPHICS CARD", "GPU", "#fb923c"),
            ("#8", "HZ", "MONITOR REFRESHES PER SECOND", "MON", "#facc15"),
            ("#7", "BOTTLENECK", "ONE PART LIMITS THE WHOLE PC", "PC", "#facc15"),
            ("#6", "OVERCLOCK", "RUN A PART FASTER THAN STOCK", "PC", "#a3e635"),
            ("#5", "XMP OR EXPO", "FULL RAM SPEED SETTING", "RAM", "#4ade80"),
            ("#4", "DLSS OR FSR", "UPSCALING FOR MORE FPS", "GPU", "#2dd4bf"),
            ("#3", "NVME SSD", "FAST M.2 STORAGE", "SSD", "#22d3ee"),
            ("#2", "FRAME TIME", "TIME TO MAKE ONE FRAME", "FPS", "#38bdf8"),
            ("#1", "FPS", "FRAMES PER SECOND", "FPS", "#818cf8"),
        ],
    },
    {
        "id": "cheap_upgrade_edit",
        "title": "Top 10 Cheap PC Upgrades Edit | Under $50 #shorts",
        "art_word": "DEAL",
        "hook": ("TOP 10 CHEAP PC UPGRADES", "UNDER $50 EACH"),
        "outro": ("WHICH UPGRADE IS WORTH IT?", "FOLLOW FOR MORE PC EDITS"),
        "description": (
            "Fast PC edit with loud Phonk beat: 10 cheap PC upgrades under $50 each.\n\n"
            "1. 16GB RAM kit — most games need it\n"
            "2. Second RAM stick — dual channel FPS boost\n"
            "3. Used GPU deal — big FPS for little money\n"
            "4. USB WiFi adapter — stable online play\n"
            "5. USB hub — more ports\n"
            "6. Cable ties — clean airflow\n"
            "7. Mouse pad — smoother aim\n"
            "8. Case fans — better airflow\n"
            "9. SATA SSD — fast boot for old PCs\n"
            "10. Thermal paste — cheap cooling reset\n\n"
            "Prices change; check local deals before you buy.\n"
            "#shorts #pc #budgetpc #pcupgrade #pctips #pcparts #edit #phonk"
        ),
        "tags": ["cheap PC upgrade", "budget PC", "PC upgrade", "PC tips", "PC parts", "RAM",
                 "SSD", "case fans", "PC edit", "phonk edit", "shorts"],
        "parts": [
            ("#10", "THERMAL PASTE", "CHEAP COOLING RESET", "PASTE", "#fb923c"),
            ("#9", "SATA SSD", "FAST BOOT FOR OLD PCS", "SSD", "#fb923c"),
            ("#8", "CASE FANS", "BETTER AIRFLOW", "FAN", "#facc15"),
            ("#7", "MOUSE PAD", "SMOOTHER AIM", "MOUSE", "#facc15"),
            ("#6", "CABLE TIES", "CLEAN AIRFLOW", "CASE", "#a3e635"),
            ("#5", "USB HUB", "MORE PORTS", "USB", "#4ade80"),
            ("#4", "WIFI ADAPTER", "STABLE ONLINE PLAY", "WIFI", "#2dd4bf"),
            ("#3", "USED GPU DEAL", "BIG FPS FOR LITTLE MONEY", "GPU", "#22d3ee"),
            ("#2", "SECOND RAM STICK", "DUAL CHANNEL FPS BOOST", "RAM", "#38bdf8"),
            ("#1", "16GB RAM KIT", "MOST GAMES NEED IT", "RAM", "#818cf8"),
        ],
    },
    {
        "id": "first_boot_edit",
        "title": "Top 10 New PC Setup Tips Edit | First Boot #shorts",
        "art_word": "BOOT",
        "hook": ("TOP 10 NEW PC SETUP TIPS", "FIRST BOOT CHECKLIST"),
        "outro": ("WHAT DID YOU FORGET?", "FOLLOW FOR MORE PC EDITS"),
        "description": (
            "Fast PC edit with loud Phonk beat: 10 things to do after you build a new PC.\n\n"
            "1. Install the GPU driver — before you game\n"
            "2. Check the resolution — match your monitor\n"
            "3. Install the monitor driver — full features\n"
            "4. Test all ports — USB, HDMI and audio\n"
            "5. Set a fan curve — cool and quiet\n"
            "6. Clean startup apps — faster boot\n"
            "7. Enable XMP or EXPO — full RAM speed\n"
            "8. Check temps — idle and in games\n"
            "9. Set the screen Hz — do not stay at 60Hz\n"
            "10. Install updates — Windows and drivers\n\n"
            "Simple first boot tips from Master_YT.\n"
            "#shorts #pc #pcbuild #newpc #pctips #firstboot #edit #phonk"
        ),
        "tags": ["new PC", "first boot", "PC setup", "PC build", "PC tips", "GPU driver",
                 "XMP", "EXPO", "PC edit", "phonk edit", "shorts"],
        "parts": [
            ("#10", "INSTALL UPDATES", "WINDOWS AND DRIVERS", "WIN", "#fb923c"),
            ("#9", "SET SCREEN HZ", "DO NOT STAY AT 60HZ", "MON", "#fb923c"),
            ("#8", "CHECK TEMPS", "IDLE AND IN GAMES", "TEMP", "#facc15"),
            ("#7", "XMP OR EXPO", "FULL RAM SPEED", "RAM", "#facc15"),
            ("#6", "CLEAN STARTUP APPS", "FASTER BOOT", "WIN", "#a3e635"),
            ("#5", "SET FAN CURVE", "COOL AND QUIET", "AIR", "#4ade80"),
            ("#4", "TEST ALL PORTS", "USB, HDMI AND AUDIO", "PC", "#2dd4bf"),
            ("#3", "MONITOR DRIVER", "FULL MONITOR FEATURES", "MON", "#22d3ee"),
            ("#2", "CHECK RESOLUTION", "MATCH YOUR MONITOR", "MON", "#38bdf8"),
            ("#1", "INSTALL GPU DRIVER", "BEFORE YOU GAME", "GPU", "#818cf8"),
        ],
    },
]

# Add the extra PC edit topics (60 hand-written + generated area-fit topics), so 30 fresh edits a day never repeat.
EDITS += build_extra_edits()

# Topic picker based on the latest daily analytics (2026-12-24 snapshot):
# the best Reel Maker PC edits were broad, useful topics (mouse settings for
# better aim, PC terms every gamer should know, cheap upgrades under $50,
# Windows 11 speed settings, monitor settings, game settings for more FPS).
# The 30 daily edits now come from a strong pool first, so random niche
# audience lists (pet homes, renters, dorms, small rooms) do not fill the day.
_GOAL_APPEAL = {
    "gamers": 12,
    "beginners": 12,
    "faster_pcs": 12,
    "old_pcs": 12,
    "budget_builds": 11,
    "small_budgets": 11,
    "slow_internet": 11,
    "competitive": 10,
    "online_games": 10,
    "wifi_homes": 10,
    "quiet": 9,
    "battery_life": 9,
    "upgrades": 9,
    "new_pcs": 9,
    "long_life": 8,
    "first_owners": 8,
    "clean_setups": 8,
    "work": 8,
    "students": 8,
    "content": 8,
    "streaming": 8,
    "video_editing": 8,
    "casual_play": 8,
}

# Only these PC areas fit each goal (one shared fit table with the topic file).
# This drops odd generated pairs such as "Power Supply for Night Use" or
# "Backups for Gamers" from the strong pool too.
_GOAL_AREAS: dict[str, set[str]] = {}
for _area, _goals in _AREA_GOALS.items():
    for _goal in _goals:
        _GOAL_AREAS.setdefault(_goal, set()).add(_area)

# Goals with a narrow audience or a use case that got few views are kept in the
# topic file, but they are not selected until the strong pool has no fresh title.
_NARROW_GOALS = {
    "pet_homes", "renters", "dorms", "commutes", "night_use", "hot_rooms",
    "dusty_homes", "small_rooms", "hand_me_down", "families", "travel",
    "small_business", "online_class", "smart_homes", "lan_parties",
    "console_switchers", "esports", "marathons", "three_d_work", "ai_work",
    "home_labs", "video_calls", "small_form", "photo_editing", "remote_work",
    "home_offices", "rgb_builds", "music", "coding", "multi_monitor",
}

_AREA_APPEAL = {
    "input": 3,
    "mon": 3,
    "game": 3,
    "gpu": 2,
    "cpu": 2,
    "ram": 2,
    "ssd": 2,
    "win": 2,
    "boot": 2,
    "net": 2,
    "upg": 2,
    "sec": 1,
    "cool": 1,
    "build": 1,
    "bios": 1,
    "lap": 1,
    "pwr": 1,
    "audio": 1,
    "web": 1,
    "case": 1,
    "psu": 1,
    "rec": 1,
}

_FORMAT_APPEAL = {"tips": 1, "must": 1, "ess": 0, "rules": 0}
_STRONG_TOPIC_MIN = 9


def _topic_strength(edit: dict) -> int:
    """Score one edit topic from the daily analytics winners (0 to 100)."""
    eid = str(edit.get("id") or "")
    if not eid.startswith("gen_"):
        return 100  # hand-written topics already include the proven winners
    parts = eid.split("_", 3)
    if len(parts) != 4:
        return 0
    _gen, area, fmt, goal = parts
    if goal in _NARROW_GOALS or area not in _GOAL_AREAS.get(goal, set()):
        return 0
    return (
        int(_GOAL_APPEAL.get(goal, 0))
        + int(_AREA_APPEAL.get(area, 0))
        + int(_FORMAT_APPEAL.get(fmt, 0))
    )


# Proven PC topics are refreshed from the newest 48-hour view winners in
# video_age_views.json (bot PC edits only, not the manual batch). Each video is
# mapped to its topic by edit_id or by the state.json file name
# pc_reeledit-<edit_id>-...mp4. The best 48-hour sample per topic counts, and
# the top 24 topics get extra weight and evening peak slots first.
AGE_VIEWS_FILE = ROOT / "video_age_views.json"
CHANNEL_STATE_FILE = ROOT / "state.json"
_PROVEN_TOPIC_LIMIT = 24
_PROVEN_CACHE_KEY = None
_PROVEN_CACHE: dict[str, int] = {}
_EDIT_IDS = {str(e.get("id") or "") for e in EDITS}
_PEAK_START_HOUR = 16
_PEAK_END_HOUR = 22
_DAILY_PICK_COUNT = 24


def _edit_id_from_state_name(fname):
    """Return the edit id from pc_reeledit-<edit_id>-<date>-<time>-<n>.mp4."""
    match = re.match(r"^pc_reeledit-(.+?)-\d{8}-\d{6}-\d+\.", str(fname or ""))
    return match.group(1) if match else ""


def _state_edit_ids(path):
    """Map video_id -> edit_id from the saved channel schedule file names."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(data, dict):
        return {}
    out = {}
    for fname, entry in (data.get("scheduled") or {}).items():
        if not isinstance(entry, dict):
            continue
        vid = str(entry.get("video_id") or "").strip()
        eid = _edit_id_from_state_name(fname)
        if vid and eid:
            out[vid] = eid
    return out


def _proven_file_stamp(path):
    p = Path(path)
    try:
        return (str(p), p.stat().st_mtime_ns)
    except OSError:
        return (str(p), None)


def proven_topic_views(age_views_path=None, state_path=None) -> dict[str, int]:
    """Return the current proven Reel Maker topics from 48-hour views."""
    global _PROVEN_CACHE_KEY, _PROVEN_CACHE
    views_path = Path(age_views_path) if age_views_path else AGE_VIEWS_FILE
    st_path = Path(state_path) if state_path else CHANNEL_STATE_FILE
    key = (_proven_file_stamp(views_path), _proven_file_stamp(st_path))
    if key == _PROVEN_CACHE_KEY:
        return dict(_PROVEN_CACHE)
    state_ids = _state_edit_ids(st_path)
    try:
        data = json.loads(views_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        data = {}
    videos = data.get("videos") if isinstance(data, dict) else {}
    best: dict[str, int] = {}
    for vid, entry in (videos or {}).items():
        if not isinstance(entry, dict):
            continue
        if str(entry.get("type") or "") != "pc_reelmaker_edit":
            continue
        if str(entry.get("source") or "") == "manual_batch":
            continue
        value = entry.get("views_48h")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            continue
        eid = str(entry.get("edit_id") or "").strip() or state_ids.get(str(vid), "")
        if not eid or eid not in _EDIT_IDS:
            continue
        views = int(value)
        if views > best.get(eid, -1):
            best[eid] = views
    ranked = sorted(best.items(), key=lambda item: (-item[1], item[0]))
    out = dict(ranked[:_PROVEN_TOPIC_LIMIT])
    _PROVEN_CACHE_KEY = key
    _PROVEN_CACHE = out
    return dict(out)


def proven_topics() -> set[str]:
    """Set of the current proven Reel Maker topic ids."""
    return set(proven_topic_views())


def _is_peak_slot(slot=None) -> bool:
    """True for the evening peak slots (16:00-21:59 local time)."""
    return slot is not None and _PEAK_START_HOUR <= int(slot.hour) < _PEAK_END_HOUR


def _topic_weight(edit: dict, proven=None) -> float:
    """Weight for the daily seeded pick. Proven 48h winners lead."""
    eid = str(edit.get("id") or "")
    if proven is None:
        proven = proven_topic_views()
    if eid in proven:
        return 150.0
    if not eid.startswith("gen_"):
        return 80.0
    return max(1.0, float(_topic_strength(edit)) - 4)


def _topic_group(edit: dict) -> tuple[str, str] | None:
    """Area + goal key for a generated topic, used to avoid repeats in one day."""
    eid = str(edit.get("id") or "")
    if not eid.startswith("gen_"):
        return None
    parts = eid.split("_", 3)
    if len(parts) != 4:
        return None
    return parts[1], parts[3]


def _daily_edits(day_ord: int) -> list[dict]:
    """Pick the day's edit order: high-appeal topics first, then the rest."""
    rnd = random.Random(f"masteryt-pc-edits-{day_ord}")
    strong: list[tuple[float, dict]] = []
    weak: list[dict] = []
    proven = proven_topic_views()
    for edit in EDITS:
        strength = _topic_strength(edit)
        if strength < _STRONG_TOPIC_MIN:
            weak.append(edit)
            continue
        weight = max(1.0, _topic_weight(edit, proven))
        key = rnd.random() ** (1.0 / weight)
        strong.append((key, edit))
    strong.sort(key=lambda item: item[0], reverse=True)
    picked: list[dict] = []
    repeated_group: list[dict] = []
    seen_groups: set[tuple[str, str]] = set()
    for _key, edit in strong:
        group = _topic_group(edit)
        if group is not None:
            if group in seen_groups:
                repeated_group.append(edit)
                continue
            seen_groups.add(group)
        picked.append(edit)
    # The first 24 items use one area+goal per generated topic. The rest is a
    # fallback for duplicate-title days, then the full old topic pool at the end.
    return picked + repeated_group + weak


def _ordered_edits_for_slot(order: list[dict], slot=None) -> list[dict]:
    """Put stronger topics in peak slots.

    The day's proven winners (from the latest analytics) fill evening peak
    slots first, in view order. Morning off-peak slots use the other strong
    topics first, so proven winners stay unused for peak hours.
    """
    if slot is None or not order:
        return order
    proven = proven_topic_views()
    top = order[:_DAILY_PICK_COUNT]
    proven_today = [e for e in top if str(e.get("id") or "") in proven]
    proven_today.sort(key=lambda e: -int(proven.get(str(e.get("id") or ""), 0)))
    if _is_peak_slot(slot):
        first_ids = {str(e.get("id") or "") for e in proven_today}
        return proven_today + [e for e in order if str(e.get("id") or "") not in first_ids]
    off_peak = [e for e in order if str(e.get("id") or "") not in proven]
    proven_rest = [e for e in order if str(e.get("id") or "") in proven]
    return off_peak + proven_rest


def _ordered_title_variants(variants: list[str], slot=None) -> list[str]:
    """Peak slots try the strongest title form first; off-peak slots try the
    plainer forms first, so the best titles stay unused for peak slots."""
    if slot is None or _is_peak_slot(slot):
        return list(variants)
    return list(reversed(variants))

# Phonk sounds modeled on the phonk styles that are popular on Shorts now.
# Each video gets a new track: new style, BPM, key, melody, drums and pattern.
PHONK_STYLES = {
    "drift": {"label": "drift phonk", "bpm": (132.0, 160.0)},
    "house": {"label": "Brazilian house phonk", "bpm": (124.0, 136.0)},
    "gym": {"label": "aggressive gym phonk", "bpm": (150.0, 172.0)},
    "memphis": {"label": "dark Memphis phonk", "bpm": (96.0, 114.0)},
    "chill": {"label": "chill lo-fi phonk", "bpm": (108.0, 124.0)},
}
PHONK_STYLE_ORDER = ("drift", "house", "gym", "memphis", "chill")


def phonk_style_name(seed: int) -> str:
    return PHONK_STYLE_ORDER[abs(int(seed)) % len(PHONK_STYLE_ORDER)]


def phonk_settings(edit: dict, seq=None) -> tuple[float, int, int]:
    """New BPM, bass root and pattern seed for every video, not per topic."""
    eid = str(edit.get("id") or "")
    base = sum((i + 1) * ord(ch) for i, ch in enumerate(eid))
    n = int(seq) if seq is not None else base
    style = phonk_style_name(n)
    lo, hi = PHONK_STYLES[style]["bpm"]
    bpm = float(lo + (n * 37 + base * 3) % int(hi - lo + 1))
    root = 20 + (n * 5 + base) % 12
    seed = 101 + (n * 7919 + base * 131) % 100000
    return bpm, root, seed


def write_phonk(path: Path, bpm: float, root: int, seed: int, seconds: float = 24.0,
                style: str = "") -> None:
    """Write one new Phonk track in a popular phonk style.

    Styles: drift, house (Brazilian), gym, Memphis and chill phonk. Each has
    its own drums, 808 slides, cowbell melody lead and energy curve. No samples
    and no copyrighted audio, so YouTube never claims the track.
    """
    sr = 32000
    n = int(seconds * sr)
    buf = [0.0] * n
    beat = 60.0 / float(bpm)
    bar = beat * 4.0
    hz = lambda m: 440.0 * 2.0 ** ((m - 69) / 12.0)
    style = str(style or "").strip().lower()
    if style not in PHONK_STYLES:
        style = phonk_style_name(seed)
    # Deterministic noise for hats and claps.
    noise = []
    x = 1234567 + int(seed) * 7919
    for _ in range(sr):
        x = (x * 1664525 + 1013904223) & 0xFFFFFFFF
        noise.append((x / 4294967296.0) * 2.0 - 1.0)

    def add_808(t: float, dur: float, midi: int, amp: float, glide=None) -> None:
        s0 = int(t * sr)
        cnt = int(dur * sr)
        if s0 >= n or cnt <= 0:
            return
        freq = hz(midi)
        end_freq = hz(glide) if glide is not None else freq
        phase = 0.0
        attack = int(0.004 * sr)
        hold = int(dur * 0.55 * sr)
        decay = max(1, cnt - attack - hold)
        limit = min(cnt, n - s0)
        for k in range(limit):
            # 808 slide: pitch glides to the next note on held notes.
            if glide is not None and k > limit * 0.45:
                g = (k - limit * 0.45) / max(1.0, limit * 0.55)
                f = freq + (end_freq - freq) * min(1.0, g)
            else:
                f = freq * (1.0 + 1.2 * math.exp(-k / max(1.0, 0.06 * sr)))
            phase += 2.0 * math.pi * f / sr
            if k < attack:
                env = k / attack
            elif k < attack + hold:
                env = 1.0
            else:
                env = math.exp(-5.0 * (k - attack - hold) / decay)
            buf[s0 + k] += amp * env * math.tanh(3.4 * math.sin(phase))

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

    def add_open_hat(t: float, amp: float) -> None:
        s0 = int(t * sr)
        cnt = int(0.16 * sr)
        off = (int(t * sr) * 23 + seed * 197) % sr
        for k in range(min(cnt, n - s0)):
            u = k / sr
            nz = noise[(off + k) % sr]
            val = nz - noise[(off + k - 1) % sr]
            buf[s0 + k] += amp * math.exp(-u / 0.06) * val

    def add_cowbell(t: float, amp: float, midi: int = 75) -> None:
        """Square-wave cowbell lead, the main melody sound of phonk."""
        s0 = int(t * sr)
        cnt = int(0.30 * sr)
        p1 = 0.0
        p2 = 0.0
        f1 = hz(midi)
        f2 = hz(midi + 7)
        for k in range(min(cnt, n - s0)):
            u = k / sr
            p1 += 2.0 * math.pi * f1 / sr
            p2 += 2.0 * math.pi * f2 / sr
            env = min(1.0, k / (0.001 * sr)) * math.exp(-u / 0.085)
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

    # Popular phonk styles: each has its own drums, melody feel and energy.
    drum_sets = {
        "drift": {
            "kick": ((0.0, 1.0, 2.0, 3.0), (0.0, 1.0, 2.0, 3.0, 3.5),
                     (0.0, 1.0, 1.75, 2.5, 3.0), (0.0, 1.0, 2.0, 2.75, 3.25)),
            "clap": (1.0, 3.0),
            "hat": "eighth",
            "melody": (0, None, 2, None, 3, None, 2, 1, 0, None, 2, 3, 4, None, 3, 2),
            "melody_amp": 0.30,
        },
        "house": {
            "kick": ((0.0, 1.0, 2.0, 3.0),),
            "clap": (1.0, 3.0),
            "hat": "offbeat",
            "melody": (0, None, None, 2, 3, None, 2, None, 0, None, 4, None, 3, 2, None, 1),
            "melody_amp": 0.30,
        },
        "gym": {
            "kick": ((0.0, 0.75, 1.5, 2.0, 2.75, 3.5), (0.0, 1.0, 1.75, 2.5, 3.0, 3.5),
                     (0.0, 0.5, 1.0, 2.0, 2.5, 3.0, 3.5), (0.0, 0.75, 1.5, 2.25, 3.0, 3.75)),
            "clap": (1.0, 3.0),
            "hat": "sixteenth",
            "melody": (4, None, 3, 2, None, 1, 2, None, 4, 3, None, 2, 1, None, 0, None),
            "melody_amp": 0.26,
        },
        "memphis": {
            "kick": ((0.0, 1.75, 2.5), (0.0, 1.5, 2.0), (0.0, 2.0, 2.75), (0.0, 1.25, 2.5)),
            "clap": (2.0,),
            "hat": "triplet",
            "melody": (0, None, None, None, 3, None, None, 2, None, None, 1, None, None, 4, None, None),
            "melody_amp": 0.34,
        },
        "chill": {
            "kick": ((0.0, 1.5, 2.5), (0.0, 1.75, 2.5, 3.25), (0.0, 1.5, 2.0, 3.0), (0.0, 1.25, 2.75, 3.5)),
            "clap": (1.0, 3.0),
            "hat": "swing",
            "melody": (0, None, 2, None, None, 3, None, 1, None, 2, None, None, 4, None, 3, None),
            "melody_amp": 0.28,
        },
    }
    dset = drum_sets[style]
    kick_pat = dset["kick"][seed % len(dset["kick"])]
    lead_pat = dset["melody"]
    lead_shift = (seed // 7) % 3
    pent = (0, 3, 5, 7, 10, 12, 15, 17)
    root_cycle = (
        (0, 0, 3, -2), (0, 0, 5, -2), (0, 3, 0, -2), (0, 0, 3, 5),
    )
    roots = root_cycle[seed % len(root_cycle)]
    bars = int(math.ceil(seconds / bar))
    for b in range(bars):
        t0 = b * bar
        r = root + roots[b % 4]
        drop = b >= 4
        # 808 bass line: held notes and slides like popular phonk tracks.
        if style == "memphis":
            add_808(t0, beat * 1.9, r, 0.92, glide=r - 2)
            add_808(t0 + beat * 2.5, beat * 1.2, r + 3, 0.78, glide=r)
        elif style == "house":
            add_808(t0, beat * 0.9, r, 0.90)
            add_808(t0 + beat * 1.5, beat * 0.6, r, 0.82)
            add_808(t0 + beat * 2.5, beat * 0.9, r + 3, 0.82, glide=r)
            add_808(t0 + beat * 3.5, beat * 0.5, r + 7, 0.60)
        elif style == "gym":
            add_808(t0, beat * 1.3, r, 0.92, glide=r + 3)
            add_808(t0 + beat * 1.75, beat * 0.8, r + 3, 0.78)
            add_808(t0 + beat * 2.75, beat * 1.1, r, 0.86, glide=r - 2)
        else:
            add_808(t0, beat * 1.5, r, 0.86)
            add_808(t0 + beat * 2.5, beat * 0.9, r + (3 if b % 2 else 0), 0.74, glide=r)
            if (b + seed) % 2:
                add_808(t0 + beat * 3.5, beat * 0.4, r + 7, 0.55)
        for pos in kick_pat:
            add_kick(t0 + pos * beat, 0.86 if pos == 0 else 0.56)
        for pos in dset["clap"]:
            add_clap(t0 + pos * beat, 0.5)
        # Snare roll into the drop (drift and gym phonk).
        if style in ("gym", "drift") and b == 3:
            for i in range(8):
                add_clap(t0 + beat * 3.5 + i * beat / 16, 0.20 + 0.03 * i)
        if dset["hat"] == "offbeat":
            for i in range(4):
                add_open_hat(t0 + (i + 0.5) * beat, 0.26)
            for i in range(16):
                add_noise(t0 + i * beat / 4, 0.035, 0.07, "hat")
        elif dset["hat"] == "sixteenth":
            for i in range(16):
                add_noise(t0 + i * beat / 4, 0.035, 0.10 if i % 4 == 2 else 0.14, "hat")
            for i in range(4):
                add_open_hat(t0 + (i + 0.5) * beat, 0.18)
        elif dset["hat"] == "triplet":
            for i in range(12):
                add_noise(t0 + i * beat / 3, 0.035, 0.12 if i % 3 == 0 else 0.08, "hat")
        elif dset["hat"] == "swing":
            for i in range(8):
                off = (0.06 if i % 2 else 0.0) * beat
                add_noise(t0 + i * beat / 2 + off, 0.04, 0.10 if i % 2 else 0.14, "hat")
        else:
            for i in range(8):
                add_noise(t0 + i * beat / 2, 0.04, 0.10 if i % 2 else 0.15, "hat")
            for i in range(4):
                add_open_hat(t0 + (i + 0.5) * beat, 0.16)
        # Cowbell melody lead (the hook of popular phonk edits), full on the drop.
        for i, deg in enumerate(lead_pat):
            if deg is None:
                continue
            midi = r + 36 + pent[min(len(pent) - 1, deg + lead_shift)]
            amp = dset["melody_amp"] * (1.0 if drop else 0.68)
            add_cowbell(t0 + i * beat / 4, amp, midi=midi)
        if drop or b % 2 == 0:
            add_stab(t0 + beat, beat * 0.9, [r + 24, r + 27, r + 31], 0.20)
            add_stab(t0 + beat * 3.5, beat * 0.45, [r + 24, r + 31], 0.16)
        # Last bar: one big hit for a clean ending.
        if b == bars - 1 and drop:
            add_kick(t0, 0.9)
            add_808(t0, beat * 1.2, r, 0.9, glide=r - 2)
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


def _card_html(rank: str, word: str, accent: str = "", kicker: str = "RIG NOTES • PC EDIT") -> str:
    """1080x1920 background card in the same blue-purple Rig Notes look."""
    esc = html.escape
    rank_text = esc(str(rank).replace("#", ""))
    chip = {"COOLER": "AIR", "KEYBOARD": "KEY", "MONITOR": "MON", "BOARD": "MB"}.get(word.upper(), word[:3].upper())
    metal = {"1": "#f5c451", "2": "#cbd5e1", "3": "#e08a4a"}
    tone = metal.get(rank_text, "#8b9cff")
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{ width: 1080px; height: 1920px; overflow: hidden; }}
body {{
  font-family: "DejaVu Sans", "Helvetica Neue", Arial, sans-serif;
  color: #f8fbff; position: relative;
  background:
    radial-gradient(760px 620px at 18% 8%, rgba(64,96,255,0.22), transparent 62%),
    radial-gradient(820px 700px at 92% 82%, rgba(124,58,237,0.20), transparent 64%),
    linear-gradient(160deg, #04050b 0%, #080a16 48%, #070812 100%);
}}
body::before {{
  content: ""; position: absolute; inset: 0;
  background-image:
    linear-gradient(rgba(139,156,255,.05) 1px, transparent 1px),
    linear-gradient(90deg, rgba(139,156,255,.05) 1px, transparent 1px);
  background-size: 64px 64px;
}}
.top {{
  position: absolute; left: 56px; right: 56px; top: 76px;
  display: flex; justify-content: space-between; align-items: center;
}}
.pill {{
  padding: 12px 24px; border-radius: 999px; font-size: 23px; font-weight: 800;
  letter-spacing: 2px; color: #8b9cff; background: rgba(13,17,36,.88);
  border: 2px solid rgba(139,156,255,.62);
}}
.year {{ font-size: 24px; font-weight: 800; color: #7c8bb0; letter-spacing: 2px; }}
.stage {{
  position: absolute; left: 0; right: 0; top: 230px; display: flex;
  flex-direction: column; align-items: center; text-align: center;
}}
.rank {{
  font-size: 430px; line-height: .82; font-weight: 900; letter-spacing: -18px;
  background: linear-gradient(180deg, #ffffff 4%, {tone} 62%, #a78bfa 100%);
  -webkit-background-clip: text; background-clip: text; color: transparent;
  filter: drop-shadow(0 0 46px {tone}55);
}}
.rank-label {{
  margin-top: 8px; font-size: 29px; font-weight: 800; letter-spacing: 11px; color: #7c8bb0;
}}
.word {{
  margin-top: 70px; font-size: 150px; line-height: .9; font-weight: 900;
  letter-spacing: -5px; text-transform: uppercase; color: #ffffff;
  text-shadow: 0 0 44px {tone}66, 0 8px 0 rgba(0,0,0,.35);
}}
.chip {{
  margin-top: 78px; width: 300px; height: 300px; border-radius: 54px;
  border: 5px solid {tone}aa;
  background:
    radial-gradient(circle at 32% 26%, {tone}44, transparent 55%),
    linear-gradient(145deg, rgba(20,28,58,.94), rgba(9,12,26,.96));
  box-shadow: 0 0 0 26px {tone}12, 0 0 110px {tone}33;
  display: flex; align-items: center; justify-content: center;
  font-size: 104px; font-weight: 900; color: #eef2ff; letter-spacing: -3px;
}}
.word.small {{ font-size: 120px; margin-top: 56px; }}
.side-line {{
  position: absolute; left: 56px; top: 700px; width: 10px; height: 520px;
  border-radius: 999px; background: linear-gradient(180deg, {tone}, transparent);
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


def _cover_html(edit: dict) -> str:
    """Bright 1080x1920 cover thumbnail led by the hook text and #1 item."""
    esc = html.escape
    hook = list(edit.get("hook") or [])
    h0 = str(hook[0]).strip() if len(hook) > 0 else str(edit.get("title") or "")
    h1 = str(hook[1]).strip() if len(hook) > 1 else ""
    word = str(edit.get("art_word") or "PC").upper()[:12]
    teaser = ""
    parts = list(edit.get("parts") or [])
    if parts:
        rank, name = str(parts[-1][0]).replace("#", ""), str(parts[-1][1])
        teaser = f"{rank}. {name}"[:44]

    def fit(text: str, base: int, floor: int) -> int:
        n = len(text.strip())
        if n <= 12:
            return base
        if n <= 20:
            return max(floor, int(base * 0.82))
        if n <= 30:
            return max(floor, int(base * 0.66))
        return floor

    size0 = fit(h0, 118, 66)
    size1 = fit(h1, 96, 54)
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{ width: 1080px; height: 1920px; overflow: hidden; }}
body {{
  font-family: "DejaVu Sans", "Helvetica Neue", Arial, sans-serif;
  color: #f8fbff; position: relative;
  background:
    radial-gradient(760px 660px at 18% 8%, rgba(64,96,255,0.34), transparent 62%),
    radial-gradient(820px 760px at 88% 90%, rgba(255,143,44,0.28), transparent 64%),
    linear-gradient(160deg, #050714 0%, #0a1026 48%, #070812 100%);
}}
body::before {{
  content: ""; position: absolute; inset: 0;
  background-image:
    linear-gradient(rgba(139,156,255,.07) 1px, transparent 1px),
    linear-gradient(90deg, rgba(139,156,255,.07) 1px, transparent 1px);
  background-size: 64px 64px;
}}
.top {{
  position: absolute; left: 56px; right: 56px; top: 74px;
  display: flex; justify-content: space-between; align-items: center;
}}
.pill {{
  padding: 14px 28px; border-radius: 999px; font-size: 28px; font-weight: 900;
  letter-spacing: 2px; color: #ffffff; background: linear-gradient(90deg, #5b6cff, #8b5cf6);
  box-shadow: 0 0 36px rgba(99,102,241,.55);
}}
.year {{ font-size: 32px; font-weight: 900; color: #ffd84a; letter-spacing: 2px; }}
.stage {{
  position: absolute; left: 50px; right: 50px; top: 250px; bottom: 210px;
  display: flex; flex-direction: column; align-items: center;
  justify-content: center; text-align: center; gap: 34px;
}}
.art {{
  padding: 12px 38px; border-radius: 26px; font-size: 76px; line-height: 1;
  font-weight: 900; letter-spacing: 2px; color: #0b1024;
  background: linear-gradient(180deg, #ffe27a, #ffb23e);
  box-shadow: 0 0 70px rgba(255,190,70,.35);
}}
.hook0 {{
  width: 980px; font-size: {size0}px; line-height: 1.02; font-weight: 900;
  letter-spacing: -2px; text-transform: uppercase; color: #ffffff;
  text-shadow: 0 8px 0 rgba(0,0,0,.32), 0 0 44px rgba(139,156,255,.45);
  overflow-wrap: break-word; word-wrap: break-word;
}}
.bar {{ width: 220px; height: 14px; border-radius: 999px; background: #ffd84a; }}
.hook1 {{
  width: 980px; font-size: {size1}px; line-height: 1.04; font-weight: 900;
  letter-spacing: -1px; text-transform: uppercase; color: #ffd84a;
  text-shadow: 0 6px 0 rgba(0,0,0,.35), 0 0 40px rgba(255,190,70,.35);
  overflow-wrap: break-word; word-wrap: break-word;
}}
.teaser {{
  margin-top: 18px; padding: 18px 30px; max-width: 940px; border-radius: 22px;
  border: 4px solid rgba(255,216,74,.65); background: rgba(10,14,30,.9);
  font-size: 38px; line-height: 1.15; font-weight: 800; color: #f8fbff;
}}
.foot {{
  position: absolute; left: 56px; right: 56px; bottom: 78px; text-align: center;
  font-size: 30px; font-weight: 900; letter-spacing: 4px; color: #9aa8ff;
}}
</style></head><body>
  <div class="top"><div class="pill">TOP 10 PC EDIT</div><div class="year">2026</div></div>
  <div class="stage">
    <div class="art">{esc(word)}</div>
    <div class="hook0">{esc(h0)}</div>
    <div class="bar"></div>
    <div class="hook1">{esc(h1)}</div>
    {f'<div class="teaser">{esc(teaser)}</div>' if teaser else ''}
  </div>
  <div class="foot">FOLLOW @Master_YT</div>
</body></html>"""


def _render_cards(edit: dict, work: Path) -> tuple[list[Path], Path]:
    """Render hook/rank/outro cards plus one bright cover thumbnail."""
    from pc_parts_videos import render_slides
    slides: list[tuple[str, Path]] = []
    slides.append((_card_html("10", edit["art_word"]), work / "bg-00-hook.png"))
    for i, (rank, _cap, _cap2, word, _accent) in enumerate(edit["parts"], start=1):
        slides.append((_card_html(rank, word), work / f"bg-{i:02d}.png"))
    slides.append((_card_html("PC", edit["art_word"], kicker="FOLLOW @Master_YT"), work / "bg-99-outro.png"))
    cover = work / "cover.png"
    slides.append((_cover_html(edit), cover))
    render_slides(slides)
    return [p for _doc, p in slides[:-1]], cover


def _beat_counts(bpm: float) -> tuple[int, int]:
    """Beats for the hook/outro scene and for each part.

    Uses the same counts as phonk_tracks.estimate_beat(), so the tempo picker
    scores the exact cut times that go into the edit sheet.
    """
    import phonk_tracks
    return phonk_tracks.scene_beats(bpm)


def _build_spec(edit: dict, bg_names: list[str], music_name: str = "",
                bpm: float | None = None, music_len: int = 24) -> dict:
    bpm = float(bpm or phonk_settings(edit)[0])
    beat = 60.0 / bpm
    edge_beats, part_beats = _beat_counts(bpm)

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

    scenes = [scene(bg_names[0], edge_beats, edit["hook"][0], edit["hook"][1])]
    for i, (_rank, cap, cap2, _word, _accent) in enumerate(edit["parts"], start=1):
        scenes.append(scene(bg_names[i], part_beats, cap, cap2))
    scenes.append(scene(bg_names[-1], edge_beats, edit["outro"][0], "FOLLOW @Master_YT"))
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
        # Our uploaded phonk track: Reel Maker cuts it on the beat grid in this sheet.
        spec["music_file"] = music_name
        spec["music_start"] = 0
        spec["music_len"] = int(music_len)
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


def build_edit(edit: dict, out_mp4: Path, thumbnail_out: Path | None = None,
               phonk_seq: int | None = None, avoid_tracks=None) -> dict:
    """Build one Reel Maker edit Short with a new phonk track each time."""
    import reel_maker
    started = time.time()
    work = Path(tempfile.mkdtemp(prefix=f"reel-edit-{edit['id']}-"))
    try:
        bg_paths, cover_path = _render_cards(edit, work)
        bg_names = [p.name for p in bg_paths]
        bpm, root, seed = phonk_settings(edit, phonk_seq)
        style = phonk_style_name(seed)
        # Real legal phonk first (CC BY track from Internet Archive / ccMixter).
        # If the download or check fails, use the made phonk beat.
        track = None
        try:
            import phonk_tracks
            track = phonk_tracks.fetch_track(
                work, phonk_seq if phonk_seq is not None else seed, log=log,
                avoid=avoid_tracks,
            )
        except Exception as exc:
            log(f"Legal phonk track skipped ({exc}); using the made phonk beat.")
        credit = ""
        music_name = ""
        if track:
            bpm = float(track["bpm"])
            phonk_path = Path(track["path"])
            music_name = phonk_path.name
            credit = str(track.get("credit") or "")
        else:
            phonk_path = work / f"phonk_{edit['id']}.wav"
            try:
                write_phonk(phonk_path, bpm, root, seed, style=style)
                music_name = phonk_path.name
            except Exception as exc:
                log(f"Phonk synth failed ({exc}); using Reel Maker built-in Phonk instead.")
        # Whole beats across the scenes, plus a small tail so the track never cuts early.
        edge_beats, part_beats = _beat_counts(bpm)
        total_beats = 2 * edge_beats + 10 * part_beats
        music_len = max(24, int(math.ceil(total_beats * 60.0 / float(bpm))) + 3)
        spec = _build_spec(edit, bg_names, music_name=music_name, bpm=bpm, music_len=music_len)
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
        if track:
            music_note = f"{track['label']} • {bpm:g} BPM • {track['source']}"
        elif music_name:
            music_note = f"{PHONK_STYLES[style]['label']} {bpm:g} BPM (new track)"
        else:
            music_note = "Phonk built-in"
        if credit:
            log(f"Music credit: {credit}")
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
            shutil.copyfile(cover_path, thumbnail_out)
        ext = str(meta.get("ext") or "mp4").lower()
        return {
            "id": edit["id"],
            "seconds": meta.get("seconds"),
            "size": len(video),
            "took_seconds": round(time.time() - started, 1),
            "ext": ext,
            "music_file": music_name,
            "phonk_bpm": bpm,
            "phonk_style": style,
            "phonk_track": (track["label"] if track
                            else f"{PHONK_STYLES[style]['label']} {bpm:g} BPM"),
            "phonk_credit": credit,
            "phonk_license": (track["license"] if track else ""),
            "phonk_source": (track["source"] if track else "made"),
            "phonk_page": (track["page"] if track else ""),
            "phonk_id": (track["id"] if track else ""),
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


def _title_core(title: str) -> str:
    core = re.sub(r"(\s*#\w+)+\s*$", "", str(title or "")).strip(" -|")
    return " ".join(core.split())


_ACRONYMS = {
    "PC": "PC", "GPU": "GPU", "CPU": "CPU", "RAM": "RAM", "SSD": "SSD",
    "HDD": "HDD", "FPS": "FPS", "PSU": "PSU", "BIOS": "BIOS",
    "WIFI": "Wi-Fi", "WI-FI": "Wi-Fi", "USB": "USB", "AI": "AI",
    "VRAM": "VRAM", "NVME": "NVMe", "DDR4": "DDR4", "DDR5": "DDR5",
    "HDR": "HDR", "RGB": "RGB", "DLSS": "DLSS", "FSR": "FSR",
    "HDMI": "HDMI", "DP": "DP", "OS": "OS", "XMP": "XMP",
    "EXPO": "EXPO", "HZ": "Hz", "MHZ": "MHz", "GB": "GB", "TB": "TB",
    "MB": "MB", "MS": "ms", "VPN": "VPN", "DNS": "DNS", "IP": "IP",
    "LAN": "LAN", "4K": "4K", "1440P": "1440p", "1080P": "1080p",
    "2FA": "2FA", "VSYNC": "VSync", "3D": "3D", "RTX": "RTX",
    "GTX": "GTX", "RX": "RX", "X3D": "X3D", "DDR": "DDR",
    "AM4": "AM4", "AM5": "AM5", "PCIE": "PCIe", "SATA": "SATA",
    "M2": "M.2", "INTEL": "Intel", "AMD": "AMD", "NVIDIA": "NVIDIA",
}


def _title_case(text: str) -> str:
    """Turn an all-caps hook line into a clean title phrase."""
    words: list[str] = []
    for raw in str(text or "").split():
        key = re.sub(r"[^A-Za-z0-9-]", "", raw).upper()
        if key in _ACRONYMS:
            words.append(_ACRONYMS[key])
        elif raw.isdigit():
            words.append(raw)
        elif "-" in raw:
            words.append("-".join(p[:1].upper() + p[1:].lower() for p in raw.split("-")))
        else:
            words.append(raw[:1].upper() + raw[1:].lower())
    return " ".join(words)


def _title_variants(edit: dict) -> list[str]:
    """Strong title forms for one edit, so a new video never repeats a title."""
    base = " ".join(str(edit.get("title") or "").split())
    core = _title_core(base)
    core_short = re.sub(r"\s+Edit\b", "", core).strip(" -|")
    hook = list(edit.get("hook") or [])
    h0 = _title_case(str(hook[0])) if len(hook) > 0 else ""
    h1 = _title_case(str(hook[1])) if len(hook) > 1 else ""
    hook_title = f"{h0}: {h1}" if h0 and h1 else h0
    hook_candidates = []
    if hook_title:
        hook_candidates.extend([
            f"{hook_title} #shorts",
            f"{hook_title} (2026) #shorts",
        ])
    if core_short and h1:
        hook_candidates.append(f"{core_short} | {h1} #shorts")
    standard_candidates = [
        base,
        f"{core} (2026) #shorts",
        f"{core_short} | PC Tips #shorts",
        f"{core} | Quick PC Guide #shorts",
        f"{core_short} | PC Tips 2026 #shorts",
        f"{core} | Easy PC Guide #shorts",
        f"{core_short} | 2026 PC Guide #shorts",
        f"{core} | Setup Guide 2026 #shorts",
        f"{core_short} | Must-Know PC Tips #shorts",
        f"{core} | PC Build Guide #shorts",
        f"{core_short} | Tech Tips 2026 #shorts",
        f"{core} | PC Checklist #shorts",
        f"2026 PC Edit: {core_short} #shorts",
        f"PC Edit 2026: {core_short} #shorts",
        f"{core_short} | Handy PC Tips #shorts",
    ]
    # Generated topics use the benefit-led hook title first; proven hand-written
    # edit titles keep their base title first.
    if str(edit.get("id") or "").startswith("gen_"):
        candidates = hook_candidates + standard_candidates
    else:
        candidates = [base] + hook_candidates + standard_candidates
    out: list[str] = []
    for cand in candidates:
        cand = " ".join(cand.split())
        if cand and len(cand) <= 100 and cand not in out:
            out.append(cand)
    # Keep 18 forms even when a long hook title is over the 100-char limit.
    extra = [
        f"{core_short} | PC Tips #shorts",
        f"{core_short} | Quick PC Guide #shorts",
        f"{core_short} | Easy PC Guide #shorts",
        f"{core_short} | PC Help #shorts",
        f"{core_short} | PC Guide 2026 #shorts",
        f"{core_short} | Gaming PC Tips #shorts",
    ]
    for cand in extra:
        cand = " ".join(cand.split())
        if len(out) >= 18:
            break
        if cand and len(cand) <= 100 and cand not in out:
            out.append(cand)
    return out


def _used_titles() -> set[str]:
    """Titles already used by Reel Maker edits (saved state, queue, channel state)."""
    used: set[str] = set()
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
    for fname in ("state.json", "studio_state.json"):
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
            for t in (data.get("used") or {}).get("pc_reelmaker_edit", []) or []:
                s = str(t or "").strip().lower()
                if s:
                    used.add(s)
    return used


def _queue_edit(edit: dict, mp4: Path, thumb: Path, info: dict,
                title: str | None = None, slot_text: str = "") -> Path:
    QUEUE_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    path = QUEUE_DIR / f"pc_reeledit-{edit['id']}-{stamp}.mp4"
    tmp = path.with_suffix(".mp4.part")
    shutil.copyfile(mp4, tmp)
    tmp.replace(path)
    thumb_name = f"pc_reeledit-{edit['id']}-{stamp}-cover.png"
    shutil.copyfile(thumb, QUEUE_DIR / thumb_name)
    title = (title or edit["title"])[:100]
    credit = str(info.get("phonk_credit") or "").strip()
    description = edit["description"].rstrip() + "\n\n"
    if credit:
        description += credit + "\n\n"
    description += "Follow @Master_YT for more PC edits."
    meta = {
        "title": title,
        "description": description[:5000],
        "tags": edit["tags"][:20],
        "category_id": "28",
        "made_for_kids": False,
        "idea": title,
        "edit_id": str(edit.get("id") or ""),
        "style": "pc_reelmaker_edit",
        "slot": slot_text,
        "follow_handle": "@Master_YT",
        "hook_version": 1,
        "hook_caption": True,
        "hook": list(edit.get("hook") or []),
        "motion_version": 3,
        "quality_mode": True,
        "thumbnail": thumb_name,
        "reel_maker_edit": {
            "site": SITE_URL,
            "mode": "explainer-edit",
            "music": (
                f"{info.get('phonk_license') or 'CC BY'} phonk: {info.get('phonk_track')}" if credit
                else (f"original {info.get('phonk_track') or 'phonk'}"
                      if info.get("music_file") else "Reel Maker built-in phonk")
            ),
            "music_credit": credit,
            "music_license": info.get("phonk_license") or "",
            "music_source": info.get("phonk_source") or "",
            "phonk_style": info.get("phonk_style") or "",
            "music_file": info.get("music_file") or "",
            "seconds": info.get("seconds"),
            "notes": info.get("notes") or [],
        },
    }
    path.with_name(path.name + ".json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return path


def queue_for_slot(slot=None) -> Path:
    """Make one Reel Maker PC edit for a posting slot and put it in the queue.
    Never repeats a title that was already used."""
    now = datetime.now(timezone.utc)
    day = now.date().isoformat()
    day_ord = now.date().toordinal()
    used = _used_titles()
    state = load_state()
    rec = state.setdefault("days", {}).setdefault(day, {"count": 0, "titles": []})
    # A new phonk track number for every video, so the music never repeats.
    phonk_seq = int(state.get("phonk_seq") or 0) + 1
    state["phonk_seq"] = phonk_seq
    made_today = {str(t).strip().lower() for t in (rec.get("titles") or []) if str(t).strip()}
    # Analytics-led pick: high-appeal topics fill the 24 daily edits first.
    # Peak evening slots get the day's proven winners and strongest titles.
    order = _ordered_edits_for_slot(_daily_edits(day_ord), slot)
    for edit in order:
        variants = _title_variants(edit)
        if any(v.strip().lower() in made_today for v in variants):
            continue  # this edit already has a video today
        title = ""
        for cand in _ordered_title_variants(variants, slot):
            if cand.strip().lower() not in used:
                title = cand
                break
        if not title:
            continue
        log(f"Making Reel Maker PC edit: {title}")
        tmp = Path(tempfile.mkdtemp(prefix="reel-edit-out-"))
        try:
            mp4 = tmp / f"{edit['id']}.mp4"
            thumb = tmp / f"{edit['id']}-cover.png"
            avoid_tracks = set(rec.get("tracks") or [])
            info = build_edit(edit, mp4, thumb, phonk_seq=phonk_seq, avoid_tracks=avoid_tracks)
            slot_text = slot.isoformat(timespec="seconds") if slot is not None else ""
            queued = _queue_edit(edit, mp4, thumb, info, title=title, slot_text=slot_text)
            rec["count"] = int(rec.get("count") or 0) + 1
            rec.setdefault("titles", []).append(title)
            if info.get("phonk_id"):
                rec.setdefault("tracks", []).append(str(info["phonk_id"]))
            save_state(state)
            made_today.add(title.strip().lower())
            used.add(title.strip().lower())
            log(
                f"Done: {title} • {info.get('seconds')}s • "
                f"{round(info['size'] / 1_000_000, 1)} MB • {info['took_seconds']}s build • "
                f"{queued.name}"
            )
            return queued
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    raise RuntimeError("No unused Reel Maker PC edit title is left; no duplicate PC edit was made.")


def fill(limit: int = 2, out_dir: Path | None = None) -> int:
    """Make up to `limit` Reel Maker PC edits today and queue them."""
    day = datetime.now(timezone.utc).date().isoformat()
    state = load_state()
    rec = state.setdefault("days", {}).setdefault(day, {"count": 0, "titles": []})
    remaining = max(0, int(limit) - int(rec.get("count") or 0))
    if remaining <= 0:
        log(f"Daily Reel Maker edit limit reached ({rec.get('count')}/{limit}). Skipping.")
        return 0
    # Only today's edits and videos queued today count as duplicates, so all
    # edit topics can be built again on a new day.
    in_use = {str(t).strip().lower() for t in (rec.get("titles") or []) if str(t).strip()}
    for qmeta in QUEUE_DIR.glob("*.json"):
        try:
            qt = str(json.loads(qmeta.read_text(encoding="utf-8")).get("title") or "").strip().lower()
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
    # Change the edit set each day with the analytics-led priority picker.
    try:
        day_ord = datetime.now(timezone.utc).date().toordinal()
    except (TypeError, ValueError):
        day_ord = 0
    order = _daily_edits(day_ord)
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
            phonk_seq = int(state.get("phonk_seq") or 0) + 1
            state["phonk_seq"] = phonk_seq
            avoid_tracks = set(rec.get("tracks") or [])
            info = build_edit(edit, mp4, thumb, phonk_seq=phonk_seq, avoid_tracks=avoid_tracks)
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
                if info.get("phonk_id"):
                    rec.setdefault("tracks", []).append(str(info["phonk_id"]))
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
