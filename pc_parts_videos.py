#!/usr/bin/env python3
"""Make PC-part leaderboard Shorts and put them in the upload queue.

Each video has a clean ranked leaderboard image (for example Top 10 CPUs for
Gaming), a short voiceover, captions on every slide, and slow motion on the
images. It uses only local tools already used by the PC pipeline: Chrome for
the leaderboard image, edge-tts/gTTS for the voice, and the pinned ffmpeg.
"""

from __future__ import annotations

import array
import asyncio
import base64
import html
import json
import shutil
import sys
import tempfile
import time
import wave
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
QUEUE_DIR = ROOT / "queue"
STATE_FILE = ROOT / "pc_parts_state.json"
if str(ROOT / ".vendor") not in sys.path:
    sys.path.insert(0, str(ROOT / ".vendor"))

try:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
except Exception:  # pragma: no cover - fallback for a machine with system ffmpeg
    FFMPEG = shutil.which("ffmpeg") or ""

FPS = 30
VOICE = "en-US-GuyNeural"
VOICE_RATE = "+15%"
PAD_SECONDS = 0.22

LISTS = [
    {
        "id": "cpu_gaming",
        "title": "Top 10 CPUs for Gaming in 2026 (Leaderboard)",
        "headline": "TOP 10 CPUs FOR GAMING",
        "subtitle": "Ranked for 2026 • From budget to flagship",
        "hook_kicker": "GAMING PC UPGRADE",
        "hook_line": "Which CPU is really worth it?",
        "outro_title": "WHICH CPU WOULD YOU PICK?",
        "footer": "Master_YT picks • Scores are our view, not lab benchmarks • December 2026",
        "description": (
            "Top 10 CPUs for gaming in 2026, ranked from ultra-budget to flagship.\n\n"
            "1. AMD Ryzen 7 9800X3D — best overall gaming CPU\n"
            "2. AMD Ryzen 9 9950X3D — fastest gaming plus heavy work\n"
            "3. AMD Ryzen 7 7800X3D — high-end gaming, better value\n"
            "4. Intel Core Ultra 9 285K — strong all-round Intel pick\n"
            "5. AMD Ryzen 7 9700X — cool and efficient 8-core\n"
            "6. Intel Core i7-14700K — fast Intel value for gaming\n"
            "7. AMD Ryzen 5 7600X3D — best mid-range gaming pick\n"
            "8. Intel Core i5-14600K — best budget Intel all-rounder\n"
            "9. AMD Ryzen 5 7600 — simple AM5 entry\n"
            "10. AMD Ryzen 5 5600 — best ultra-budget gaming CPU\n\n"
            "Scores and order are Master_YT picks, not lab benchmarks. Follow for more PC builds.\n\n"
            "#shorts #pc #gaming #pcparts #cpu"
        ),
        "tags": ["PC", "gaming CPU", "best CPU for gaming", "PC parts", "PC build",
                 "gaming PC", "Ryzen", "Intel", "top 10", "PC tips", "shorts"],
        "intro": "Building a gaming PC? Here are our top ten gaming CPUs for 2026.",
        "outro": "Which CPU would you pick? Comment below and follow for more PC builds.",
        "items": [
            {"rank": 1, "name": "AMD Ryzen 7 9800X3D", "short": "Ryzen 7 9800X3D", "score": 10.0, "bar": 100, "tag": "Best overall gaming CPU",
             "say": "Number one: the Ryzen 7 ninety-eight hundred X-three-D. Best for high-refresh gaming."},
            {"rank": 2, "name": "AMD Ryzen 9 9950X3D", "short": "Ryzen 9 9950X3D", "score": 9.7, "bar": 97, "tag": "Fastest gaming plus heavy work",
             "say": "Number two: the Ryzen 9 ninety-nine fifty X-three-D. Top gaming speed and strong for heavy work."},
            {"rank": 3, "name": "AMD Ryzen 7 7800X3D", "short": "Ryzen 7 7800X3D", "score": 9.5, "bar": 95, "tag": "High-end gaming, better value",
             "say": "Number three: the Ryzen 7 seventy-eight hundred X-three-D. Still a great high-end deal."},
            {"rank": 4, "name": "Intel Core Ultra 9 285K", "short": "Core Ultra 9 285K", "score": 9.1, "bar": 91, "tag": "Strong all-round Intel pick",
             "say": "Number four: the Core Ultra 9 two eighty-five K. A strong all-round Intel pick."},
            {"rank": 5, "name": "AMD Ryzen 7 9700X", "short": "Ryzen 7 9700X", "score": 8.9, "bar": 89, "tag": "Cool and efficient 8-core",
             "say": "Number five: the Ryzen 7 ninety-seven hundred X. Fast, cool and efficient."},
            {"rank": 6, "name": "Intel Core i7-14700K", "short": "Core i7-14700K", "score": 8.7, "bar": 87, "tag": "Fast Intel value for gaming",
             "say": "Number six: the Core i7 fourteen seven hundred K. Fast Intel value for gaming and work."},
            {"rank": 7, "name": "AMD Ryzen 5 7600X3D", "short": "Ryzen 5 7600X3D", "score": 8.6, "bar": 86, "tag": "Best mid-range gaming pick",
             "say": "Number seven: the Ryzen 5 seventy-six hundred X-three-D. A smart mid-range pick."},
            {"rank": 8, "name": "Intel Core i5-14600K", "short": "Core i5-14600K", "score": 8.4, "bar": 84, "tag": "Best budget Intel all-rounder",
             "say": "Number eight: the Core i5 fourteen six hundred K. A strong budget Intel all-rounder."},
            {"rank": 9, "name": "AMD Ryzen 5 7600", "short": "Ryzen 5 7600", "score": 8.2, "bar": 82, "tag": "Simple AM5 entry",
             "say": "Number nine: the Ryzen 5 seventy-six hundred. A simple, low-cost AM5 entry."},
            {"rank": 10, "name": "AMD Ryzen 5 5600", "short": "Ryzen 5 5600", "score": 7.9, "bar": 79, "tag": "Best ultra-budget gaming CPU",
             "say": "Number ten: the Ryzen 5 fifty-six hundred. A great ultra-budget gaming CPU."},
        ],
    },
    {
        "id": "pc_parts",
        "title": "Top 10 Best PC Parts for a Gaming PC in 2026",
        "headline": "TOP 10 PC PARTS FOR GAMING",
        "subtitle": "The parts that matter most in a 2026 build",
        "hook_kicker": "2026 GAMING PC BUILD",
        "hook_line": "Spend your budget in the right place.",
        "outro_title": "WHICH PART WOULD YOU UPGRADE?",
        "footer": "Master_YT picks • Scores are our view, not lab benchmarks • December 2026",
        "description": (
            "Top 10 best PC parts for a gaming PC in 2026.\n\n"
            "1. CPU — AMD Ryzen 7 9800X3D\n"
            "2. GPU — GeForce RTX 5070 Ti 16GB\n"
            "3. RAM — 32GB DDR5-6000 CL30\n"
            "4. SSD — 2TB PCIe 4.0 NVMe\n"
            "5. Motherboard — B650 or B850 AM5 board\n"
            "6. PSU — 750W 80+ Gold ATX 3.1\n"
            "7. CPU cooler — dual-tower air cooler\n"
            "8. Case — mesh airflow mid-tower\n"
            "9. Monitor — 27-inch 1440p 165Hz IPS\n"
            "10. Keyboard — hot-swap mechanical keyboard\n\n"
            "Scores and order are Master_YT picks, not lab benchmarks. Follow for more PC builds.\n\n"
            "#shorts #pc #gaming #pcparts #pcbuild"
        ),
        "tags": ["PC", "PC parts", "gaming PC", "PC build", "PC upgrade",
                 "best PC parts", "gaming CPU", "GPU", "RAM", "SSD", "shorts"],
        "intro": "Planning a gaming PC build? Here are the top ten parts for 2026.",
        "outro": "Which part would you upgrade first? Comment below and follow for more PC builds.",
        "items": [
            {"rank": 1, "name": "AMD Ryzen 7 9800X3D", "short": "Ryzen 7 9800X3D", "score": 9.9, "bar": 99, "tag": "CPU — best gaming processor",
             "say": "Number one: the Ryzen 7 ninety-eight hundred X-three-D. The best gaming CPU for most builds."},
            {"rank": 2, "name": "GeForce RTX 5070 Ti 16GB", "short": "RTX 5070 Ti 16GB", "score": 9.7, "bar": 97, "tag": "GPU — great 1440p gaming",
             "say": "Number two: the RTX fifty seventy Ti with sixteen gigabytes. Great for fourteen forty P gaming."},
            {"rank": 3, "name": "32GB DDR5-6000 CL30 RAM", "short": "32GB DDR5-6000 CL30", "score": 9.4, "bar": 94, "tag": "RAM — the gaming sweet spot",
             "say": "Number three: thirty-two gigabytes of DDR5 six thousand CL thirty RAM. The gaming sweet spot."},
            {"rank": 4, "name": "2TB PCIe 4.0 NVMe SSD", "short": "2TB PCIe 4.0 NVMe SSD", "score": 9.3, "bar": 93, "tag": "SSD — fast, roomy storage",
             "say": "Number four: a two terabyte PCIe gen four NVMe SSD. Fast, roomy storage."},
            {"rank": 5, "name": "B650 / B850 AM5 Motherboard", "short": "B650 / B850 AM5 Board", "score": 9.1, "bar": 91, "tag": "Motherboard — solid AM5 value",
             "say": "Number five: a B six fifty or B eight fifty AM5 motherboard. A solid value foundation."},
            {"rank": 6, "name": "750W 80+ Gold ATX 3.1 PSU", "short": "750W Gold ATX 3.1 PSU", "score": 9.0, "bar": 90, "tag": "PSU — safe, modern power",
             "say": "Number six: a seven hundred fifty watt eighty plus Gold ATX three point one power supply."},
            {"rank": 7, "name": "Dual-Tower Air Cooler", "short": "Dual-Tower Air Cooler", "score": 8.9, "bar": 89, "tag": "Cooler — quiet and reliable",
             "say": "Number seven: a dual-tower air cooler. Quiet, reliable and simple."},
            {"rank": 8, "name": "Mesh Airflow Mid-Tower Case", "short": "Mesh Airflow Case", "score": 8.7, "bar": 87, "tag": "Case — easy to build and cool",
             "say": "Number eight: a mesh airflow mid-tower case. Easy to build in and easy to cool."},
            {"rank": 9, "name": "27-inch 1440p 165Hz IPS Monitor", "short": "27-inch 1440p 165Hz IPS", "score": 8.6, "bar": 86, "tag": "Monitor — sharp, smooth upgrade",
             "say": "Number nine: a twenty-seven inch fourteen forty P one sixty-five hertz IPS monitor."},
            {"rank": 10, "name": "Hot-Swap Mechanical Keyboard", "short": "Hot-Swap Mechanical Keyboard", "score": 8.3, "bar": 83, "tag": "Keyboard — comfort and durability",
             "say": "Number ten: a hot-swap mechanical keyboard. Comfortable and built to last."},
        ],
    },
]


def log(message: str) -> None:
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    print(f"[pc_parts {stamp}] {message}", flush=True)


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


def _base_css() -> str:
    return """
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { width: 1080px; height: 1920px; overflow: hidden; }
body {
  font-family: "DejaVu Sans", "Liberation Sans", Arial, Helvetica, sans-serif;
  color: #f4f8ff;
  background:
    radial-gradient(900px 650px at 88% 6%, rgba(0, 214, 255, .20), transparent 65%),
    radial-gradient(800px 700px at 4% 96%, rgba(88, 101, 242, .22), transparent 65%),
    linear-gradient(160deg, #07111e 0%, #0a192b 46%, #06101c 100%);
  position: relative;
}
body::before {
  content: ""; position: absolute; inset: 0;
  background-image:
    linear-gradient(rgba(120, 180, 255, .055) 1px, transparent 1px),
    linear-gradient(90deg, rgba(120, 180, 255, .055) 1px, transparent 1px);
  background-size: 60px 60px;
  mask-image: linear-gradient(to bottom, rgba(0,0,0,.9), rgba(0,0,0,.25));
}
.frame {
  position: absolute; inset: 0; padding: 54px 52px 48px;
  display: flex; flex-direction: column;
}
.kicker {
  display: inline-flex; align-items: center; gap: 14px; align-self: flex-start;
  padding: 12px 24px; border-radius: 999px;
  background: rgba(0, 214, 255, .12); border: 2px solid rgba(0, 214, 255, .42);
  color: #7fe7ff; font-size: 26px; font-weight: 800; letter-spacing: 2.4px;
}
.kicker .dot { width: 14px; height: 14px; border-radius: 50%; background: #22e5a2; box-shadow: 0 0 18px #22e5a2; }
h1 {
  margin-top: 22px; font-size: 74px; line-height: .98; letter-spacing: -2px;
  font-weight: 900; text-transform: uppercase;
  background: linear-gradient(100deg, #ffffff 10%, #9be9ff 58%, #64ffd2 100%);
  -webkit-background-clip: text; background-clip: text; color: transparent;
}
.subtitle { margin-top: 16px; font-size: 29px; line-height: 1.25; color: #a9bfd6; font-weight: 600; }
.footer { margin-top: auto; padding-top: 18px; font-size: 21px; color: #8197ad; text-align: center; letter-spacing: .2px; }
.caption {
  margin-top: 18px; padding: 20px 26px; border-radius: 24px;
  background: rgba(7, 20, 36, .86); border: 2px solid rgba(124, 188, 255, .28);
  font-size: 33px; line-height: 1.26; font-weight: 800; color: #f7fbff;
  box-shadow: 0 16px 40px rgba(0,0,0,.35);
}
.caption span { color: #66f0cf; }
.board { margin-top: 26px; display: flex; flex-direction: column; gap: 11px; }
.row {
  display: grid; grid-template-columns: 78px 1fr 232px; align-items: center; gap: 16px;
  padding: 13px 20px 13px 16px; min-height: 112px; border-radius: 22px;
  background: linear-gradient(100deg, rgba(23, 42, 66, .94), rgba(14, 29, 48, .90));
  border: 2px solid rgba(120, 165, 215, .16);
  box-shadow: 0 8px 22px rgba(0,0,0,.24);
  position: relative; overflow: hidden;
}
.row .rank {
  width: 70px; height: 70px; border-radius: 20px; display: flex; align-items: center; justify-content: center;
  font-size: 38px; font-weight: 900; color: #d9e8f8;
  background: linear-gradient(145deg, #23415f, #152b42); border: 2px solid rgba(130, 180, 230, .25);
}
.row.top1 .rank { background: linear-gradient(145deg, #ffd76a, #e09a00); color: #2a1b00; border-color: #ffe69a; }
.row.top2 .rank { background: linear-gradient(145deg, #e3eefb, #a8bfd8); color: #142436; border-color: #f4fbff; }
.row.top3 .rank { background: linear-gradient(145deg, #f2a66b, #bd7035); color: #2c1300; border-color: #ffc694; }
.row .name { font-size: 36px; line-height: 1.08; font-weight: 900; letter-spacing: -0.5px; }
.row .tag { margin-top: 6px; font-size: 22px; line-height: 1.15; color: #9eb6ce; font-weight: 700; }
.row .scorebox { text-align: right; }
.row .score { font-size: 40px; font-weight: 900; color: #7ff0d3; line-height: 1; }
.row .track { margin-top: 11px; height: 15px; border-radius: 999px; background: rgba(255,255,255,.10); overflow: hidden; }
.row .fill { height: 100%; border-radius: 999px; background: linear-gradient(90deg, #1fd7ff, #5dffd0); }
.row.active {
  background: linear-gradient(100deg, rgba(14, 66, 92, .98), rgba(10, 38, 58, .95));
  border-color: #43e6ff; box-shadow: 0 0 0 2px rgba(67,230,255,.22), 0 18px 42px rgba(0,0,0,.42);
}
.row.active::before {
  content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 9px;
  background: linear-gradient(180deg, #2be7ff, #5dffd0);
}
.row.dim { opacity: .48; }
.hero-wrap {
  flex: 1; display: flex; flex-direction: column; justify-content: center;
}
.hero-wrap h1 { font-size: 106px; line-height: .92; margin-top: 30px; letter-spacing: -4px; }
.hero-wrap .year {
  margin-top: 12px; font-size: 190px; line-height: .88; font-weight: 900; letter-spacing: -8px;
  background: linear-gradient(180deg, #ffffff, #54e9ff 55%, #47ffc6);
  -webkit-background-clip: text; background-clip: text; color: transparent;
}
.hero-line { margin-top: 36px; font-size: 43px; line-height: 1.2; font-weight: 800; color: #d8e8f8; }
.hero-pill {
  margin-top: 34px; align-self: flex-start; padding: 18px 30px; border-radius: 20px;
  font-size: 34px; font-weight: 900; color: #052033;
  background: linear-gradient(100deg, #64efff, #65ffbf);
  box-shadow: 0 14px 36px rgba(60, 230, 240, .28);
}
.outro-wrap { flex: 1; display: flex; flex-direction: column; justify-content: center; align-items: flex-start; }
.outro-wrap h1 { font-size: 96px; line-height: .95; letter-spacing: -3px; margin-top: 0; }
.outro-card {
  margin-top: 42px; padding: 30px 36px; border-radius: 28px; width: 100%;
  background: rgba(12, 32, 52, .92); border: 2px solid rgba(89, 226, 255, .40);
}
.outro-card .big { font-size: 46px; font-weight: 900; color: #6ff2ff; line-height: 1.2; }
.outro-card .small { margin-top: 14px; font-size: 31px; font-weight: 700; color: #b8cde1; line-height: 1.3; }
.chip-art {
  margin-top: 40px; width: 250px; height: 250px; border-radius: 34px;
  border: 4px solid rgba(92, 234, 255, .55);
  background: linear-gradient(145deg, rgba(20, 72, 100, .7), rgba(10, 30, 48, .7));
  display: flex; align-items: center; justify-content: center;
  font-size: 68px; font-weight: 900; color: #7df3ff;
  box-shadow: 0 0 0 18px rgba(66, 224, 255, .06), 0 0 70px rgba(58, 220, 255, .18);
}
"""


def _board_html(spec: dict, active_rank: int | None = None, caption: str = "",
                full_board: bool = False) -> str:
    esc = html.escape
    rows = []
    for it in spec["items"]:
        rank = int(it["rank"])
        cls = ["row"]
        if rank == 1:
            cls.append("top1")
        elif rank == 2:
            cls.append("top2")
        elif rank == 3:
            cls.append("top3")
        if active_rank is not None:
            cls.append("active" if rank == active_rank else "dim")
        rows.append(
            f'<div class="{" ".join(cls)}">'
            f'<div class="rank">{rank}</div>'
            f'<div><div class="name">{esc(it["name"])}</div>'
            f'<div class="tag">{esc(it["tag"])}</div></div>'
            f'<div class="scorebox"><div class="score">{float(it["score"]):.1f}</div>'
            f'<div class="track"><div class="fill" style="width:{int(it["bar"])}%"></div></div></div>'
            f'</div>'
        )
    cap = f'<div class="caption">{esc(caption)}</div>' if caption else ""
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{_base_css()}</style></head>
<body><div class="frame">
  <div class="kicker"><span class="dot"></span>{esc(spec['hook_kicker'])}</div>
  <h1>{esc(spec['headline'])}</h1>
  <div class="subtitle">{esc(spec['subtitle'])}</div>
  <div class="board">{''.join(rows)}</div>
  {cap}
  <div class="footer">{esc(spec['footer'])}</div>
</div></body></html>"""


def _hook_html(spec: dict, caption: str) -> str:
    esc = html.escape
    art = "CPU" if spec.get("id") == "cpu_gaming" else "PC"
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{_base_css()}</style></head>
<body><div class="frame">
  <div class="kicker"><span class="dot"></span>{esc(spec['hook_kicker'])}</div>
  <div class="hero-wrap">
    <h1>{esc(spec['headline'])}</h1>
    <div class="year">2026</div>
    <div class="hero-line">{esc(spec['hook_line'])}</div>
    <div class="hero-pill">Ranked 10 to 1</div>
    <div class="chip-art">{art}</div>
  </div>
  <div class="caption">{esc(caption)}</div>
  <div class="footer">{esc(spec['footer'])}</div>
</div></body></html>"""


def _outro_html(spec: dict, caption: str) -> str:
    esc = html.escape
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{_base_css()}</style></head>
<body><div class="frame">
  <div class="kicker"><span class="dot"></span>MASTER_YT PC BUILDS</div>
  <div class="outro-wrap">
    <h1>{esc(spec['outro_title'])}</h1>
    <div class="outro-card">
      <div class="big">Comment your pick below.</div>
      <div class="small">Follow Master_YT for more simple PC builds, parts and tips.</div>
    </div>
    <div class="chip-art">PC</div>
  </div>
  <div class="caption">{esc(caption)}</div>
  <div class="footer">{esc(spec['footer'])}</div>
</div></body></html>"""


def _launch_chrome():
    import reel_maker
    return reel_maker._launch_chrome()


def _stop_chrome(proc, profile, cdp) -> None:
    import reel_maker
    reel_maker._stop_chrome(proc, profile, cdp)


def _wait_page(cdp, timeout: float = 20.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            if cdp.evaluate("document.readyState") == "complete":
                break
        except Exception:
            pass
        time.sleep(0.12)


def render_slides(slides: list[tuple[str, Path]]) -> None:
    """Render HTML slides to 1080x1920 PNG files with the shared headless Chrome."""
    import reel_maker
    _proc, cdp, _profile = reel_maker.get_browser()
    try:
        cdp.call("Page.enable")
        cdp.call("Runtime.enable")
        cdp.call("Emulation.setDeviceMetricsOverride", {
            "width": 1080, "height": 1920, "deviceScaleFactor": 1, "mobile": False,
        })
        tmp_dir = Path(tempfile.mkdtemp(prefix="pcparts-html-"))
        try:
            for i, (doc, out_path) in enumerate(slides):
                page = tmp_dir / f"slide-{i}.html"
                page.write_text(doc, encoding="utf-8")
                cdp.call("Page.navigate", {"url": page.as_uri()})
                _wait_page(cdp)
                try:
                    cdp.evaluate("document.fonts.ready.then(() => true)", await_promise=True, timeout=10)
                except Exception:
                    pass
                time.sleep(0.12)
                shot = cdp.call("Page.captureScreenshot", {
                    "format": "png", "fromSurface": True,
                    "clip": {"x": 0, "y": 0, "width": 1080, "height": 1920, "scale": 1},
                }, timeout=40)
                data = base64.b64decode(shot["data"])
                if len(data) < 10_000:
                    raise RuntimeError("Leaderboard screenshot is empty.")
                out_path.parent.mkdir(parents=True, exist_ok=True)
                out_path.write_bytes(data)
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)
    finally:
        # Go back to the normal window size so the same browser can load other pages.
        try:
            cdp.call("Emulation.clearDeviceMetricsOverride")
        except Exception:
            pass


def _tts_clip(text: str, out_mp3: Path) -> None:
    """Make one voice clip with the approved free TTS tools."""
    try:
        import edge_tts

        async def run() -> None:
            talk = edge_tts.Communicate(text, VOICE, rate=VOICE_RATE)
            await talk.save(str(out_mp3))

        asyncio.run(run())
        if out_mp3.exists() and out_mp3.stat().st_size > 1200:
            return
    except Exception as exc:
        log(f"edge-tts failed ({exc}); trying gTTS fallback.")
    from gtts import gTTS
    gTTS(text=text, lang="en", slow=False).save(str(out_mp3))
    if not out_mp3.exists() or out_mp3.stat().st_size < 800:
        raise RuntimeError("Voiceover could not be made.")


def _trim_silence(frames: bytes, rate: int, threshold: int = 220) -> bytes:
    """Drop the empty edges that TTS adds so the countdown stays quick."""
    samples = array.array("h")
    samples.frombytes(frames)
    if sys.byteorder == "big":
        samples.byteswap()
    chunk = max(1, int(rate * 0.02))
    loud = []
    for start in range(0, len(samples), chunk):
        part = samples[start:start + chunk]
        loud.append(max((abs(x) for x in part), default=0) > threshold)
    if not any(loud):
        return frames
    first = next(i for i, on in enumerate(loud) if on)
    last = len(loud) - 1 - next(i for i, on in enumerate(reversed(loud)) if on)
    first_start = max(0, (first - 2) * chunk)
    last_end = min(len(samples), (last + 3) * chunk)
    return samples[first_start:last_end].tobytes()


def build_voice(texts: list[str], work: Path) -> tuple[Path, list[float]]:
    """Make one voice clip per slide and join them with short pauses."""
    if not FFMPEG:
        raise RuntimeError("ffmpeg is not available.")
    clips = []
    for i, text in enumerate(texts):
        mp3 = work / f"voice-{i:02d}.mp3"
        wav = work / f"voice-{i:02d}.wav"
        _tts_clip(text, mp3)
        subprocess_run([
            FFMPEG, "-y", "-loglevel", "error", "-i", str(mp3),
            "-ar", "24000", "-ac", "1", "-sample_fmt", "s16", str(wav),
        ])
        with wave.open(str(wav), "rb") as w:
            frames = w.readframes(w.getnframes())
            rate = w.getframerate()
            params = w.getparams()
        if params.nchannels != 1 or params.sampwidth != 2:
            raise RuntimeError("Unexpected voice format.")
        frames = _trim_silence(frames, rate)
        # 16-bit mono PCM: two bytes per sample.
        clips.append((frames, rate, (len(frames) / 2.0) / float(rate)))
    rate = 24000
    pad_frames = int(round(PAD_SECONDS * rate))
    silence = b"\x00\x00" * pad_frames
    durations = []
    voice_wav = work / "voice.wav"
    with wave.open(str(voice_wav), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        for frames, clip_rate, seconds in clips:
            if clip_rate != rate:
                raise RuntimeError("Voice clips were not converted to 24 kHz.")
            out.writeframes(frames)
            out.writeframes(silence)
            durations.append(seconds + PAD_SECONDS)
    return voice_wav, durations


def subprocess_run(args: list[str]) -> None:
    import subprocess
    proc = subprocess.run(args, capture_output=True, text=True)
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout or "").strip()[-1200:]
        raise RuntimeError(f"ffmpeg failed ({proc.returncode}): {tail}")


def render_video(slides: list[Path], durations: list[float], voice_wav: Path, out_mp4: Path,
                 work: Path) -> None:
    if not FFMPEG:
        raise RuntimeError("ffmpeg is not available.")
    seg_paths = []
    for i, (png, seconds) in enumerate(zip(slides, durations)):
        frames = max(1, int(round(seconds * FPS)))
        seg = work / f"seg-{i:02d}.mp4"
        # Scale up a little first so the slow push-in stays sharp on the text.
        vf = (
            "scale=1188:2112,"
            "zoompan=z='min(zoom+0.00018,1.045)':"
            "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"d=1:s=1080x1920:fps={FPS},format=yuv420p"
        )
        subprocess_run([
            FFMPEG, "-y", "-loglevel", "error",
            "-loop", "1", "-framerate", str(FPS), "-t", f"{seconds + 0.2:.3f}", "-i", str(png),
            "-vf", vf, "-frames:v", str(frames),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            str(seg),
        ])
        seg_paths.append(seg)
    concat_file = work / "segments.txt"
    concat_file.write_text("".join(f"file '{p.as_posix()}'\n" for p in seg_paths), encoding="utf-8")
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_mp4.with_name(out_mp4.stem + ".part.mp4")
    subprocess_run([
        FFMPEG, "-y", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_file),
        "-i", str(voice_wav),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart", "-shortest", str(tmp),
    ])
    if not tmp.exists() or tmp.stat().st_size < 50_000:
        raise RuntimeError("Video file was not created.")
    tmp.replace(out_mp4)


def build_video(spec: dict, out_mp4: Path, thumbnail_out: Path | None = None) -> dict:
    """Build one leaderboard Short and return its duration and size."""
    started = time.time()
    work = Path(tempfile.mkdtemp(prefix=f"pcparts-{spec['id']}-"))
    try:
        hook_text = spec["intro"]
        intro_slide = _hook_html(spec, hook_text)
        outro_text = spec["outro"]
        outro_slide = _outro_html(spec, outro_text)
        items_count = len(spec["items"])
        slides_html: list[tuple[str, Path]] = [(intro_slide, work / "slide-00-hook.png")]
        slide_meta = [{"kind": "hook", "rank": None, "caption": hook_text}]
        # Countdown from #10 to #1, each with the board highlighting that row.
        for idx, item in enumerate(reversed(spec["items"]), start=1):
            rank = int(item["rank"])
            cap = item.get("speech_display") or item["say"]
            page = _board_html(spec, active_rank=rank, caption=cap)
            png = work / f"slide-{idx:02d}-rank{rank:02d}.png"
            slides_html.append((page, png))
            slide_meta.append({"kind": "rank", "rank": rank, "caption": cap})
        outro_png = work / "slide-99-outro.png"
        slides_html.append((outro_slide, outro_png))
        slide_meta.append({"kind": "outro", "rank": None, "caption": outro_text})
        # Full board image for the thumbnail.
        board_png = work / "board-full.png"
        slides_html.append((_board_html(spec, full_board=True), board_png))
        render_slides(slides_html)

        texts = [hook_text] + [item["say"] for item in reversed(spec["items"])] + [outro_text]
        voice_wav, durations = build_voice(texts, work)
        slide_pngs = [p for _doc, p in slides_html[:items_count + 2]]
        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        render_video(slide_pngs, durations, voice_wav, out_mp4, work)
        if thumbnail_out is not None:
            thumbnail_out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(board_png, thumbnail_out)
        total = sum(durations)
        return {
            "id": spec["id"],
            "seconds": round(total, 1),
            "size": out_mp4.stat().st_size,
            "took_seconds": round(time.time() - started, 1),
        }
    finally:
        shutil.rmtree(work, ignore_errors=True)


def _scheduled_titles() -> set[str]:
    titles: set[str] = set()
    try:
        state = json.loads((ROOT / "state.json").read_text(encoding="utf-8"))
        for entry in (state.get("scheduled") or {}).values():
            title = str((entry.get("title") or "")).strip().lower()
            if title:
                titles.add(title)
    except (OSError, json.JSONDecodeError):
        pass
    try:
        for p in QUEUE_DIR.glob("*.json"):
            meta = json.loads(p.read_text(encoding="utf-8"))
            title = str(meta.get("title") or "").strip().lower()
            if title:
                titles.add(title)
    except (OSError, json.JSONDecodeError):
        pass
    return titles


def _queue_video(spec: dict, mp4: Path, thumb: Path, info: dict) -> Path:
    QUEUE_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = QUEUE_DIR / f"pc_parts-{spec['id']}-{stamp}.mp4"
    tmp = path.with_suffix(".mp4.part")
    shutil.copyfile(mp4, tmp)
    tmp.replace(path)
    thumb_name = f"pc_parts-{spec['id']}-{stamp}-leaderboard.png"
    shutil.copyfile(thumb, QUEUE_DIR / thumb_name)
    meta = {
        "title": spec["title"][:100],
        "description": spec["description"][:5000],
        "tags": spec["tags"][:20],
        "category_id": "28",
        "made_for_kids": False,
        "idea": spec["title"],
        "style": "pc_parts_leaderboard",
        "slot": "",
        "motion_version": 3,
        "quality_mode": True,
        "thumbnail": thumb_name,
        "leaderboard": {
            "items": [{"rank": i["rank"], "name": i["name"], "score": i["score"]} for i in spec["items"]],
            "seconds": info["seconds"],
        },
    }
    path.with_name(path.name + ".json").write_text(
        json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return path


def make_one(spec: dict, out_dir: Path | None = None) -> dict:
    tmp = Path(tempfile.mkdtemp(prefix="pcparts-build-"))
    try:
        mp4 = tmp / f"{spec['id']}.mp4"
        thumb = tmp / f"{spec['id']}-leaderboard.png"
        info = build_video(spec, mp4, thumb)
        if out_dir is not None:
            out_dir.mkdir(parents=True, exist_ok=True)
            keep_mp4 = out_dir / f"{spec['id']}.mp4"
            keep_thumb = out_dir / f"{spec['id']}-leaderboard.png"
            shutil.copyfile(mp4, keep_mp4)
            shutil.copyfile(thumb, keep_thumb)
            info["path"] = str(keep_mp4)
            info["thumbnail"] = str(keep_thumb)
            return info
        queued = _queue_video(spec, mp4, thumb, info)
        info["path"] = str(queued)
        return info
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def fill(limit: int = 2, out_dir: Path | None = None) -> int:
    """Make up to `limit` PC-part leaderboard videos today and queue them."""
    day = datetime.now(timezone.utc).date().isoformat()
    state = load_state()
    rec = state.setdefault("days", {}).setdefault(day, {"count": 0, "titles": []})
    remaining = max(0, int(limit) - int(rec.get("count") or 0))
    if remaining <= 0:
        log(f"Daily PC parts list limit reached ({rec.get('count')}/{limit}). Skipping.")
        return 0
    in_use = _scheduled_titles()
    made = 0
    # Pick the next list not already made today, rotating by today's count.
    start = int(rec.get("count") or 0) % len(LISTS)
    order = LISTS[start:] + LISTS[:start]
    for spec in order:
        if made >= remaining:
            break
        if spec["title"].strip().lower() in in_use:
            log(f"Skipping duplicate PC parts video: {spec['title']}")
            continue
        log(f"Making PC parts leaderboard video: {spec['title']}")
        try:
            info = make_one(spec, out_dir=out_dir)
        except Exception as exc:
            log(f"Failed to make '{spec['title']}': {exc}")
            continue
        if out_dir is None:
            rec["count"] = int(rec.get("count") or 0) + 1
            rec.setdefault("titles", []).append(spec["title"])
            save_state(state)
            in_use.add(spec["title"].strip().lower())
        made += 1
        log(f"Done: {spec['title']} • {info['seconds']}s • {round(info['size'] / 1_000_000, 1)} MB • {info['took_seconds']}s build • {Path(info['path']).name}")
    log(f"PC parts fill finished with {made} video(s).")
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
        log(f"PC parts video error: {exc}")
        return 1
    finally:
        try:
            import reel_maker
            reel_maker.close_browser()
        except Exception:
            pass


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
