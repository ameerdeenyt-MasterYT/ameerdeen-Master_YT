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
import time
import wave
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
QUEUE_DIR = ROOT / "queue"
STATE_FILE = ROOT / "rig_notes_state.json"
if str(ROOT / ".vendor") not in sys.path:
    sys.path.insert(0, str(ROOT / ".vendor"))

try:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
except Exception:  # pragma: no cover
    FFMPEG = shutil.which("ffmpeg") or ""

CHANNEL_NAME = "Rig Notes"
CHANNEL_HANDLE = "@RigNotes"
WIDTH = 1080
HEIGHT = 1920
FPS = 30
DURATION = 13.0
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
        ]
    if scope == "amd":
        return [
            f"Best AMD GPUs 2026 | {res} FPS Ranked #shorts",
            f"Top 10 AMD GPUs by {res} FPS | 2026 #shorts",
            f"AMD GPU Ranking: Best {res} Gaming Cards #shorts",
        ]
    return [
        f"Best GPUs for Gaming 2026 | {res} FPS #shorts",
        f"Top 10 GPUs by {res} FPS | Gaming 2026 #shorts",
        f"{res} GPU Ranking: Best Gaming GPUs 2026 #shorts",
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
            prefix = "gpu" if scope == "all" else scope
            cards.append({
                "id": f"{prefix}_{res}",
                "card_id": card_id,
                "scope": scope,
                "resolution": res,
                "headline": headline,
                "subtitle": f"{res} average FPS",
                "source": SOURCE_LINE,
                "prompt": "Which one are you running?",
                "button": f"FOLLOW {CHANNEL_HANDLE}",
                "pill": f"+ FOLLOW {CHANNEL_HANDLE}",
                "titles": _titles(scope, res),
                "raw": rows,
            })
    return cards


CARDS = _cards()


def card_for_video(card: dict, day_ord: int, idx: int) -> dict:
    """Apply the per-video rotation (title, theme, music) and rank the rows."""
    titled = card["titles"][(day_ord + idx) % len(card["titles"])]
    ranked = tied_rows(card["raw"])
    return {
        "id": card["id"],
        "title": titled,
        "headline": card["headline"],
        "subtitle": card["subtitle"],
        "source": card["source"],
        "prompt": card["prompt"],
        "button": card["button"],
        "pill": card["pill"],
        "rows": ranked,
        "theme": THEMES[(day_ord + idx) % len(THEMES)],
    }


def build_description(card: dict, video: dict) -> str:
    res = card["resolution"]
    scope = card["scope"]
    if scope == "nvidia":
        intro = f"The 10 fastest NVIDIA GPUs for gaming in 2026, ranked by {res} average FPS."
    elif scope == "amd":
        intro = f"The 10 fastest AMD GPUs for gaming in 2026, ranked by {res} average FPS."
    else:
        intro = f"The 10 fastest GPUs for gaming in 2026, ranked by {res} average FPS."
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
        "subtitle": video["subtitle"],
        "source": video["source"],
        "prompt": video["prompt"],
        "button": video["button"],
        "pill": video["pill"],
        "rows": [{"rank": r["rank"], "name": r["name"], "brand": r["brand"], "fps": r["fps_text"],
                  "pos": r["pos"]}
                 for r in video["rows"]],
        "theme": video["theme"],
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
const W=1080, H=1920, DUR=13.0;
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
  ctx.fillStyle=hexA(C.theme.accent,0.95); ctx.font=fnt(24,800);
  ctx.fillText('RIG NOTES  \u2022  GPU BENCHMARK RANKING', 56, 78);
  const hs=fit(C.headline, 960, 88, 900);
  const hg=ctx.createLinearGradient(0, 104, 0, 190);
  hg.addColorStop(0,'#ffffff'); hg.addColorStop(1,'#c7d2fe');
  ctx.fillStyle=hg; ctx.font=fnt(hs,900); ctx.fillText(C.headline, 56, 180);
  ctx.fillStyle='#a9b6e6'; ctx.font=fnt(38,700); ctx.fillText(C.subtitle, 56, 240);
  const ug=ctx.createLinearGradient(56,0,276,0); ug.addColorStop(0,C.theme.accent); ug.addColorStop(1,hexA(C.theme.accent,0));
  ctx.fillStyle=ug; rr(56, 264, 220, 5, 2.5); ctx.fill();
  ctx.restore();
}

function drawBadge(text, leftX, topY, t, phase){
  const col=brandColor(text);
  const pulse=0.5+0.5*Math.sin(2*Math.PI*0.5*t + phase);
  ctx.save(); ctx.font=fnt(25,900); ctx.textAlign='left'; ctx.textBaseline='middle';
  const tw=ctx.measureText(text).width; const w=tw+40, h=46, r=12;
  ctx.shadowColor=hexA(col,0.75); ctx.shadowBlur=7+12*pulse;
  rr(leftX, topY, w, h, r);
  const bg=ctx.createLinearGradient(leftX, topY, leftX+w, topY+h);
  bg.addColorStop(0, hexA(col, 0.17+0.07*pulse)); bg.addColorStop(1, hexA(col, 0.07+0.04*pulse));
  ctx.fillStyle=bg; ctx.fill();
  ctx.shadowBlur=0;
  rr(leftX, topY, w, h, r); ctx.lineWidth=2; ctx.strokeStyle=hexA(col, 0.62+0.30*pulse); ctx.stroke();
  ctx.fillStyle=col; ctx.fillText(text, leftX+20, topY+h/2+1);
  ctx.restore();
  return w;
}

function drawPodiumCard(row, x, y, w, h, metal, t, u){
  const eu=ease(u); if(eu<=0) return;
  ctx.save(); ctx.globalAlpha=eu; ctx.translate(0,(1-eu)*26);
  ctx.save(); ctx.shadowColor=metal.glow; ctx.shadowBlur=42;
  rr(x,y,w,h,30);
  const bg=ctx.createLinearGradient(0,y,0,y+h); bg.addColorStop(0,metal.bg1); bg.addColorStop(1,metal.bg2);
  ctx.fillStyle=bg; ctx.fill(); ctx.restore();
  ctx.save(); rr(x,y,w,h,30); ctx.clip();
  const sh=ctx.createLinearGradient(0,y,0,y+160); sh.addColorStop(0,'rgba(255,255,255,0.11)'); sh.addColorStop(1,'rgba(255,255,255,0)');
  ctx.fillStyle=sh; ctx.fillRect(x,y,w,180); ctx.restore();
  rr(x+1.5,y+1.5,w-3,h-3,29); ctx.lineWidth=3; ctx.strokeStyle=metal.border; ctx.stroke();
  // Rank number (top-left)
  ctx.textAlign='left'; ctx.textBaseline='alphabetic';
  ctx.font=fnt(fit(row.rank, 124, 46, 900),900); ctx.fillStyle=metal.hi; ctx.fillText(row.rank, x+24, y+68);
  // FPS number (top-right)
  ctx.textAlign='right';
  ctx.font=fnt(fit(row.fps, w-160, 58, 900),900); ctx.fillStyle='#ffffff'; ctx.fillText(row.fps, x+w-22, y+74);
  ctx.font=fnt(21,700); ctx.fillStyle='rgba(255,255,255,0.58)'; ctx.fillText('FPS', x+w-22, y+104);
  // GPU name on the first line
  ctx.textAlign='left';
  const ns=fit(row.name, w-44, 34, 900);
  ctx.font=fnt(ns,900); ctx.fillStyle='#ffffff'; ctx.fillText(row.name, x+24, y+h-116);
  // Brand badge on the second line
  drawBadge(row.brand, x+24, y+h-88, t, row.pos*0.9);
  ctx.restore();
}

function drawRow(row, pos, t, u){
  const eu=ease(u); if(eu<=0) return;
  const x=56, w=968, h=122, y=724+(pos-3)*135;
  ctx.save(); ctx.globalAlpha=eu; ctx.translate(0,(1-eu)*24);
  ctx.save(); ctx.shadowColor='rgba(0,0,0,0.45)'; ctx.shadowBlur=18; ctx.shadowOffsetY=8;
  rr(x,y,w,h,22);
  const bg=ctx.createLinearGradient(x,y,x+w,y+h); bg.addColorStop(0,'rgba(21,29,52,0.96)'); bg.addColorStop(1,'rgba(11,16,32,0.96)');
  ctx.fillStyle=bg; ctx.fill(); ctx.restore();
  rr(x,y,w,h,22); ctx.lineWidth=2; ctx.strokeStyle='rgba(139,156,255,0.20)'; ctx.stroke();
  const col=brandColor(row.brand);
  const pulse=0.5+0.5*Math.sin(2*Math.PI*0.5*t + pos*0.6);
  ctx.save(); ctx.shadowColor=col; ctx.shadowBlur=9+7*pulse; rr(x+3,y+28,7,h-56,3.5); ctx.fillStyle=hexA(col,0.9); ctx.fill(); ctx.restore();
  // Rank
  ctx.textAlign='center'; ctx.textBaseline='alphabetic';
  ctx.font=fnt(fit(row.rank, 100, 36, 900),900);
  ctx.fillStyle=(row.rank.charAt(0)==='T') ? '#ffd76a' : '#e2e8f7';
  ctx.fillText(row.rank, x+66, y+68);
  // GPU name
  ctx.textAlign='left';
  ctx.font=fnt(fit(row.name, 440, 38, 900),900); ctx.fillStyle='#f4f7ff'; ctx.fillText(row.name, x+128, y+66);
  // Brand badge
  drawBadge(row.brand, x+586, y+38, t, pos*0.7);
  // FPS
  ctx.textAlign='right'; ctx.font=fnt(46,900); ctx.fillStyle='#ffffff'; ctx.fillText(row.fps, x+w-26, y+68);
  ctx.font=fnt(18,700); ctx.fillStyle='rgba(255,255,255,0.50)'; ctx.fillText('FPS', x+w-26, y+96);
  ctx.restore();
}

function drawSweep(t){
  const x=382, y=276, w=316, h=414;
  [3.55, 6.35].forEach(function(s){
    const u=(t-s)/0.95; if(u<0||u>1) return;
    ctx.save(); rr(x,y,w,h,30); ctx.clip();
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

function drawFooter(){
  ctx.save(); ctx.textAlign='left'; ctx.textBaseline='alphabetic';
  ctx.fillStyle='#94a3c4'; ctx.font=fnt(21,700);
  ctx.fillText('Ties: cards within ~3 FPS share a tied rank.', 56, 1716);
  ctx.fillText('Tied ranks are within measurement noise.', 56, 1746);
  ctx.fillStyle='#7c8bb0'; ctx.font=fnt(21,700);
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

function drawAt(t){
  ctx.setTransform(1,0,0,1,0,0); ctx.globalAlpha=1; ctx.globalCompositeOperation='source-over';
  ctx.clearRect(0,0,W,H);
  const z=1 + 0.035*clamp(t/DUR,0,1);
  ctx.save();
  ctx.translate(540,900); ctx.scale(z,z); ctx.translate(-540,-900);
  drawBackground(t); drawHeader();
  const rows=C.rows;
  for(let pos=9; pos>=3; pos--){
    const at=0.40+(9-pos)*0.30;
    drawRow(rows[pos], pos, t, (t-at)/0.27);
  }
  drawPodiumCard(rows[1], 56, 302, 304, 388, METAL[1], t, (t-(0.40+(9-1)*0.30))/0.27);
  drawPodiumCard(rows[0], 382, 276, 316, 414, METAL[0], t, (t-(0.40+(9-0)*0.30))/0.27);
  drawPodiumCard(rows[2], 720, 302, 304, 388, METAL[2], t, (t-(0.40+(9-2)*0.30))/0.27);
  drawSweep(t);
  drawFooter();
  ctx.restore();
  if(t>=8.0) drawOverlay(t);
  drawPill(t);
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


def _make_audio(idx: int, day_ord: int, work: Path) -> Path:
    """Original slowed + reverbed phonk beat (no samples, no voice)."""
    from reel_maker_edits import write_phonk
    if not FFMPEG:
        raise RuntimeError("ffmpeg is not available.")
    raw = work / "phonk_raw.wav"
    bpm = 118.0 + float((day_ord * 7 + idx * 13) % 17)
    root = 22 + (day_ord * 5 + idx * 3) % 12
    seed = 100 + day_ord * 11 + idx * 7
    write_phonk(raw, bpm, root, seed, seconds=22.0)
    slow = (0.82, 0.86, 0.90)[(day_ord + idx) % 3]
    delay1 = 70 + (idx * 9 + day_ord) % 30
    delay2 = delay1 * 2
    af = (
        f"asetrate=32000*{slow:.2f},aresample=44100,atempo=0.96,"
        f"aecho=0.82:0.88:{delay1}|{delay2}:0.32|0.20,"
        "lowpass=f=6200,"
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
                thumbnail_out: Path | None = None) -> dict:
    """Build one 13-second Rig Notes ranking-card Short."""
    started = time.time()
    video = card_for_video(card, day_ord, idx)
    meta = {
        "id": card["id"],
        "title": video["title"],
        "description": build_description(card, video),
        "pinned_comment": build_pinned_comment(card, video),
        "rows": video["rows"],
    }
    work = Path(tempfile.mkdtemp(prefix=f"rig-notes-{card['id']}-"))
    try:
        log(f"Rendering ranking card: {video['title']} ({len(video['rows'])} rows)")
        frames = _render_frames(video, meta, work, thumbnail_out)
        audio = _make_audio(idx, day_ord, work)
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
            "music": "original slowed + reverbed phonk (no voice)",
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


def _queue_video(meta: dict, mp4: Path, thumb: Path) -> Path:
    QUEUE_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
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
        "slot": "",
        "motion_version": 4,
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
