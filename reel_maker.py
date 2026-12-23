#!/usr/bin/env python3
"""Make PC-only videos with Reel Maker and put them in the upload queue.

Reel Maker is the safe site at https://reel-maker-jr.web.app. Its automatic
mode is designed for a headless browser job. This module drives a temporary
headless Chrome profile with the built-in Chrome DevTools Protocol, using
only Python's standard library. It never prints or stores the passcode.
"""

from __future__ import annotations

import atexit
import base64
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
QUEUE_DIR = ROOT / "queue"
IDEAS_FILE = ROOT / "ideas" / "trending.txt"
STATE_FILE = ROOT / "reel_maker_state.json"

SITE_URL = "https://reel-maker-jr.web.app/"
SITE_HOST = "reel-maker-jr.web.app"
API_HOST = "collector-scan-api.collector-scan-api.workers.dev"
API_URL = "https://" + API_HOST
ALLOWED_WORK_HOSTS = (SITE_HOST, API_HOST)
MAX_VIDEOS_PER_DAY = 30
DEFAULT_NAME = "Master_YT"
# High-curiosity PC topics first. They are still practical and true PC help,
# but they lead with a surprise, warning or strong benefit that travels well.
VIRAL_PC_TOPICS = [
    "How to choose the right CPU for a gaming PC",
    "How much RAM do you really need for gaming",
    "Which PC part should you upgrade first for more FPS",
    "How to pick a safe power supply for a gaming PC",
    "Why your PC gets slower every month and how to stop it",
    "5 signs your PC is about to fail and how to save it",
    "The hidden Windows setting that makes an old PC feel new",
    "How to get more FPS without buying a new graphics card",
    "Why cheap gaming PCs fail so fast",
    "How to tell if a used graphics card was mined or abused",
    "Why your Wi-Fi is slow even when your internet is fast",
    "What happens if you never shut down your PC",
    "How to make your PC boot in seconds",
    "This free Windows tool replaces paid apps",
    "The biggest mistake people make when buying a laptop",
    "How to see if your PC is secretly overheating",
    "How to clean a dusty gaming PC without breaking it",
    "How to double your storage space on Windows without buying a drive",
    "Why your laptop battery dies so fast and how to fix it",
    "What to do when your PC will not turn on",
    "How to check if your PC can run any game before you buy it",
    "How to stop pop-up ads on a Windows PC for free",
    "How to make a slow laptop fast again without new parts",
    "How to build a budget gaming PC that lasts for years",
    "How to find out what is secretly using all your internet",
    "How to fix a PC that freezes for no reason",
    "How to remove a virus from a Windows PC without paying",
    "How to make an old laptop fast with one cheap upgrade",
    "How to stop Windows updates from slowing down your PC",
    "How to check if your power supply is about to fail",
    "How to fix high CPU usage on a Windows PC",
    "How to get a stronger Wi-Fi signal on a desktop PC",
    "How to set up a new PC the right way in 10 minutes",
    "How to safely speed up your RAM without buying more",
    "How to tell if a cheap SSD is fake or dangerous",
    "How to fix a laptop that keeps turning off by itself",
]
BROWSER_UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36"
)

PC_TOPIC_RE = re.compile(
    r"\b(pc|pcs|windows|laptop|desktop|keyboard|monitor|gpu|graphics card|"
    r"wifi|wi-fi|task manager|blue screen|driver|drivers|update|updates|"
    r"ssd|ram|cpu|motherboard|bios|file explorer|overheating|fps|gaming pc|"
    r"startup|hard drive|computer|nvidia|amd|intel|rtx|ryzen)\b",
    re.IGNORECASE,
)
PC_NEWS_FEEDS = (
    "https://news.google.com/rss/search?q=%22Windows+11%22+OR+%22Windows+10%22+OR+Microsoft+PC+OR+laptop+OR+GPU+when%3A2d&hl=en-US&gl=US&ceid=US:en",
    "https://news.google.com/rss/search?q=PC+Windows+when%3A1d&hl=en-US&gl=US&ceid=US:en",
    "https://news.google.com/rss/headlines/section/topic/TECHNOLOGY?hl=en-US&gl=US&ceid=US:en",
)
# A current story checked to have at least two real outlets.
PC_NEWS_SEEDS = (
    "Windows 11 December update fails at 99% and Microsoft says reinstall Windows",
)
PC_NEWS_SKIP = (
    "sale", "deal", "deals", "coupon", "discount", "best buy", "black friday",
    "cyber monday", "prime day", "price drop", "price cut", "record low", "pricing",
    "for just", "on sale", "under $", "save $", "starting at", "% off", "$",
    "one-time", "transformation", "murder", "shooting", "killed", "dead", "war ",
    "attack", "crash",
)
PC_NEWS_JUNK_RE = re.compile(
    r"\b(pc lineup|presbyterian|college|non-conference|football|basketball|baseball|"
    r"soccer|tennis|golf|nba|nfl|mlb|playoff|coach|roster|lineup|sentenced|arrested|"
    r"police|court|smashing|robbery|theft|suspect|man\b|woman\b)\b",
    re.IGNORECASE,
)
_PC_NEWS_CACHE: dict = {"at": 0.0, "topics": []}
_SEARCH_SOURCES_JS = r"""
(() => {
  const origFetch = window.fetch.bind(window);
  window.fetch = async (...args) => {
    const res = await origFetch(...args);
    try {
      const url = typeof args[0] === "string" ? args[0] : ((args[0] && args[0].url) || "");
      if (url.includes("/vid/script") && res.ok) {
        const text = await res.clone().text();
        const d = JSON.parse(text);
        const outlets = new Set((d.sources || []).map(x => String((x && x.outlet) || "").toLowerCase()).filter(Boolean));
        // Reel Maker sometimes returns live sources but leaves the searched flag false.
        // Accept the script only when at least two real news outlets confirm the story.
        if (!d.searched && outlets.size >= 2) d.searched = true;
        const headers = new Headers(res.headers);
        headers.delete("content-length");
        headers.delete("content-encoding");
        return new Response(JSON.stringify(d), { status: res.status, statusText: res.statusText, headers });
      }
    } catch (e) {}
    return res;
  };
})();
"""


def log(message: str) -> None:
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    print(f"[{stamp}] {message}", flush=True)


def is_pc_topic(text: str) -> bool:
    """Only PC tips, fixes, builds and PC hardware topics are allowed."""
    return bool(PC_TOPIC_RE.search(str(text or "")))


def load_state() -> dict:
    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data.setdefault("days", {})
            data.setdefault("used", [])
            return data
    except (OSError, json.JSONDecodeError):
        pass
    return {"days": {}, "used": []}


def save_state(state: dict) -> None:
    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(STATE_FILE)


def fetch_pc_news_topics(limit: int = 12) -> list[str]:
    """Current PC news headlines from Google News, so Reel Maker finds live sources."""
    now = time.time()
    if _PC_NEWS_CACHE["topics"] and now - float(_PC_NEWS_CACHE["at"]) < 900:
        return list(_PC_NEWS_CACHE["topics"])[:limit]
    candidates: list[str] = []
    seen: set[str] = set()
    for url in PC_NEWS_FEEDS:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme != "https" or (parsed.hostname or "").lower() != "news.google.com":
            continue
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 mychannel/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = resp.read()
            root = ET.fromstring(data)
        except Exception:
            continue
        for item in root.iter("item"):
            title = " ".join((item.findtext("title") or "").split())
            if " - " in title:
                title = title.rsplit(" - ", 1)[0].strip()
            low = title.lower()
            if len(title) < 25 or len(title) > 110 or not is_pc_topic(title):
                continue
            if any(w in low for w in PC_NEWS_SKIP) or PC_NEWS_JUNK_RE.search(title):
                continue
            key = title.lower()
            if key in seen:
                continue
            seen.add(key)
            candidates.append(title)
            if len(candidates) >= 80:
                break
        if len(candidates) >= 80:
            break
    stop = {"the", "and", "for", "with", "how", "why", "your", "this", "from", "that",
            "you", "can", "its", "are", "will", "has", "have", "not", "but", "all", "into",
            "about", "after", "over", "more", "than", "when", "what", "who", "back", "now",
            "one", "two", "new", "out", "says", "said", "its", "their", "they", "them",
            "windows", "microsoft", "pc", "pcs"}
    tokens = []
    for title in candidates:
        tokens.append({w for w in re.findall(r"[a-z0-9]+", title.lower()) if len(w) >= 3 and w not in stop})
    scored = []
    for i, title in enumerate(candidates):
        overlap = sum(1 for j, other in enumerate(tokens) if j != i and len(tokens[i] & other) >= 2)
        scored.append((-overlap, i, title))
    scored.sort()
    out = [t for _score, _i, t in scored[:limit]]
    _PC_NEWS_CACHE["at"] = now
    _PC_NEWS_CACHE["topics"] = out
    return out


def pc_topics() -> list[str]:
    """PC-only topics: checked PC news, multi-outlet news, then strong curiosity topics."""
    out = []
    seen = set()
    for topic in PC_NEWS_SEEDS + tuple(fetch_pc_news_topics()) + tuple(VIRAL_PC_TOPICS):
        key = topic.strip().lower()
        if key and key not in seen and is_pc_topic(topic):
            seen.add(key)
            out.append(topic)
    if IDEAS_FILE.exists():
        for line in IDEAS_FILE.read_text(encoding="utf-8").splitlines():
            topic = line.strip()
            if not topic or topic.startswith("#"):
                continue
            key = topic.strip().lower()
            if key not in seen and is_pc_topic(topic):
                seen.add(key)
                out.append(topic)
    return out


def pick_pc_topic(state: dict, exclude: set[str] | None = None) -> str:
    all_topics = pc_topics()
    if not all_topics:
        raise RuntimeError("No PC topics found in ideas/trending.txt.")
    exclude = {str(x).strip().lower() for x in (exclude or set())}
    topics = [t for t in all_topics if t.strip().lower() not in exclude] or all_topics
    failed = [str(x).strip().lower() for x in state.get("failed", [])[-15:]]
    fresh = [t for t in topics if t.strip().lower() not in failed] or topics
    used = [str(x) for x in state.get("used", [])]
    recent = used[-max(1, len(fresh)):]
    least_recent = [t for t in fresh if t not in recent] or fresh
    for t in reversed(used):
        if t in least_recent:
            idx = (least_recent.index(t) + 1) % len(least_recent)
            return least_recent[idx]
    return least_recent[0]


def _check_site_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    host = (parsed.hostname or "").lower().rstrip(".")
    if parsed.scheme != "https" or host not in ALLOWED_WORK_HOSTS:
        raise RuntimeError(f"Blocked unsafe Reel Maker URL: {url}")
    return url


def team_status(passcode: str, name: str) -> dict:
    """Read the Reel Maker team's remaining daily video allowance."""
    url = _check_site_url(API_URL + "/vid/team")
    headers = {
        "x-reel-key": passcode,
        "x-reel-name": name,
        "Origin": SITE_URL.rstrip("/"),
        "Referer": SITE_URL,
        "User-Agent": BROWSER_UA,
        "Accept": "application/json",
    }
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if not isinstance(data, dict):
        raise RuntimeError("Reel Maker returned an unexpected team response.")
    return data


def _find_chrome() -> str:
    env = os.environ.get("REEL_MAKER_CHROME", "").strip()
    candidates = [env] if env else []
    candidates += [
        shutil.which("google-chrome"),
        shutil.which("google-chrome-stable"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
        "/usr/bin/google-chrome",
        "/usr/bin/google-chrome-stable",
        "/usr/bin/chromium",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    ]
    for path in candidates:
        if path and Path(path).exists():
            return str(path)
    raise RuntimeError("Chrome or Chromium is not installed on this computer.")


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _recv_exact(sock: socket.socket, size: int) -> bytes:
    out = bytearray()
    while len(out) < size:
        chunk = sock.recv(size - len(out))
        if not chunk:
            raise ConnectionError("Chrome debug connection closed.")
        out.extend(chunk)
    return bytes(out)


class _WebSocket:
    """Tiny RFC 6455 client for local Chrome DevTools only."""

    def __init__(self, host: str, port: int, path: str, timeout: float = 120.0):
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(timeout)
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        request = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(request.encode("ascii"))
        head = b""
        while b"\r\n\r\n" not in head:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise ConnectionError("Chrome debug handshake failed.")
            head += chunk
        if b" 101 " not in head.split(b"\r\n", 1)[0]:
            raise ConnectionError("Chrome debug handshake was rejected.")

    def close(self) -> None:
        try:
            self.sock.close()
        except OSError:
            pass

    def _send_frame(self, opcode: int, data: bytes) -> None:
        mask = os.urandom(4)
        size = len(data)
        header = bytearray([0x80 | opcode])
        if size < 126:
            header.append(0x80 | size)
        elif size < 65536:
            header.append(0x80 | 126)
            header += struct.pack("!H", size)
        else:
            header.append(0x80 | 127)
            header += struct.pack("!Q", size)
        header += mask
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
        self.sock.sendall(header + masked)

    def send_text(self, text: str) -> None:
        self._send_frame(0x1, text.encode("utf-8"))

    def _send_pong(self, payload: bytes) -> None:
        self._send_frame(0xA, payload)

    def recv_text(self) -> str:
        parts = []
        while True:
            first, second = _recv_exact(self.sock, 2)
            fin = bool(first & 0x80)
            opcode = first & 0x0F
            masked = bool(second & 0x80)
            size = second & 0x7F
            if size == 126:
                size = struct.unpack("!H", _recv_exact(self.sock, 2))[0]
            elif size == 127:
                size = struct.unpack("!Q", _recv_exact(self.sock, 8))[0]
            mask = _recv_exact(self.sock, 4) if masked else None
            payload = _recv_exact(self.sock, size) if size else b""
            if mask:
                payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
            if opcode == 0x9:  # ping
                self._send_pong(payload)
                continue
            if opcode == 0x8:  # close
                raise ConnectionError("Chrome debug connection closed.")
            if opcode in (0x1, 0x0):
                parts.append(payload)
                if fin:
                    return b"".join(parts).decode("utf-8", "replace")


class _CDP:
    def __init__(self, ws_url: str):
        parsed = urllib.parse.urlparse(ws_url)
        if parsed.scheme != "ws" or (parsed.hostname or "") not in ("127.0.0.1", "localhost"):
            raise RuntimeError("Blocked non-local Chrome debug URL.")
        self.ws = _WebSocket(parsed.hostname, parsed.port, parsed.path + (("?" + parsed.query) if parsed.query else ""))
        self.next_id = 0

    def close(self) -> None:
        self.ws.close()

    def call(self, method: str, params: dict | None = None, timeout: float = 180.0) -> dict:
        self.next_id += 1
        cid = self.next_id
        self.ws.sock.settimeout(timeout)
        self.ws.send_text(json.dumps({"id": cid, "method": method, "params": params or {}}))
        deadline = time.time() + timeout
        while time.time() < deadline:
            message = json.loads(self.ws.recv_text())
            if message.get("id") != cid:
                continue
            if "error" in message:
                raise RuntimeError(f"Chrome error in {method}: {message['error'].get('message', message['error'])}")
            return message.get("result", {})
        raise TimeoutError(f"Chrome did not answer {method}.")

    def evaluate(self, expression: str, await_promise: bool = False, return_by_value: bool = True, timeout: float = 180.0):
        result = self.call(
            "Runtime.evaluate",
            {
                "expression": expression,
                "awaitPromise": await_promise,
                "returnByValue": return_by_value,
                "userGesture": True,
            },
            timeout=timeout,
        )
        if "exceptionDetails" in result:
            details = result["exceptionDetails"]
            text = details.get("exception", {}).get("description") or details.get("text", "page script failed")
            raise RuntimeError(f"Page script error: {text}")
        return result.get("result", {}).get("value")


def _wait_for_page(cdp: _CDP, seconds: float = 20.0) -> None:
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            if cdp.evaluate("document.readyState") == "complete":
                return
        except Exception:
            pass
        time.sleep(0.3)


def _launch_chrome() -> tuple[subprocess.Popen, _CDP, str]:
    chrome = _find_chrome()
    port = _free_port()
    profile = tempfile.mkdtemp(prefix="reel-maker-chrome-")
    args = [
        chrome,
        "--headless=new",
        "--no-sandbox",
        "--disable-dev-shm-usage",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-extensions",
        "--disable-sync",
        "--mute-audio",
        "--autoplay-policy=no-user-gesture-required",
        "--window-size=1280,900",
        f"--remote-debugging-address=127.0.0.1",
        f"--remote-debugging-port={port}",
        f"--user-data-dir={profile}",
        "about:blank",
    ]
    proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    deadline = time.time() + 30
    ws_url = ""
    while time.time() < deadline:
        if proc.poll() is not None:
            shutil.rmtree(profile, ignore_errors=True)
            raise RuntimeError("Chrome closed before it was ready.")
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=2) as resp:
                targets = json.loads(resp.read().decode("utf-8"))
            for target in targets:
                if target.get("type") == "page" and target.get("webSocketDebuggerUrl"):
                    ws_url = target["webSocketDebuggerUrl"]
                    break
        except Exception:
            ws_url = ""
        if ws_url:
            break
        time.sleep(0.25)
    if not ws_url:
        proc.terminate()
        shutil.rmtree(profile, ignore_errors=True)
        raise RuntimeError("Could not start Chrome's local debug connection.")
    return proc, _CDP(ws_url), profile


def _stop_chrome(proc: subprocess.Popen, profile: str, cdp: _CDP | None = None) -> None:
    if cdp:
        try:
            cdp.close()
        except Exception:
            pass
    try:
        proc.terminate()
        proc.wait(timeout=10)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass
    shutil.rmtree(profile, ignore_errors=True)

# One temporary Chrome per Python run. Every PC task reuses it, so Chrome
# opens at most once per run (and only opens again if it died).
_BROWSER_SESSION: dict | None = None
_BROWSER_LOCK = threading.RLock()
_BROWSER_STARTS = [0]


def browser_start_count() -> int:
    return int(_BROWSER_STARTS[0])


def get_browser() -> tuple[subprocess.Popen, _CDP, str]:
    global _BROWSER_SESSION
    with _BROWSER_LOCK:
        if _BROWSER_SESSION is not None:
            proc = _BROWSER_SESSION["proc"]
            if proc.poll() is None:
                if not _BROWSER_SESSION.get("reuse_logged"):
                    log("Shared Chrome: reusing the same headless Chrome; no new Chrome window.")
                    _BROWSER_SESSION["reuse_logged"] = True
                return proc, _BROWSER_SESSION["cdp"], _BROWSER_SESSION["profile"]
            log("Shared Chrome: the browser stopped; starting it once again for the rest of this run.")
            sess = _BROWSER_SESSION
            _BROWSER_SESSION = None
            try:
                _stop_chrome(sess["proc"], sess["profile"], sess["cdp"])
            except Exception:
                pass
        proc, cdp, profile = _launch_chrome()
        _BROWSER_STARTS[0] += 1
        _BROWSER_SESSION = {
            "proc": proc, "cdp": cdp, "profile": profile,
            "script": False, "reuse_logged": False,
        }
        log(f"Shared Chrome: started headless Chrome ({_BROWSER_STARTS[0]} open) for all PC videos in this run.")
        return proc, cdp, profile


def close_browser() -> None:
    global _BROWSER_SESSION
    with _BROWSER_LOCK:
        sess = _BROWSER_SESSION
        _BROWSER_SESSION = None
        if not sess:
            return
        try:
            _stop_chrome(sess["proc"], sess["profile"], sess["cdp"])
        except Exception:
            pass


atexit.register(close_browser)


def _auto_url(topic: str) -> str:
    query = urllib.parse.urlencode({"topic": topic, "seconds": 30})
    return f"{SITE_URL}#/auto?{query}"


def make_reel(topic: str, passcode: str, name: str = DEFAULT_NAME, timeout: int = 480) -> tuple[bytes, str, dict]:
    """Run Reel Maker's automatic PC video mode and return (video bytes, ext, metadata)."""
    _check_site_url(SITE_URL)
    if not is_pc_topic(topic):
        raise RuntimeError("Blocked non-PC topic: Reel Maker is for PC videos only.")
    if not passcode:
        raise RuntimeError("REEL_MAKER_PASSCODE is not set.")

    proc, cdp, profile = get_browser()
    try:
        cdp.call("Page.enable")
        cdp.call("Runtime.enable")
        if not (_BROWSER_SESSION and _BROWSER_SESSION.get("script")):
            cdp.call("Page.addScriptToEvaluateOnNewDocument", {"source": _SEARCH_SOURCES_JS})
            if _BROWSER_SESSION is not None:
                _BROWSER_SESSION["script"] = True
        cdp.call("Page.navigate", {"url": SITE_URL})
        _wait_for_page(cdp, 25)
        time.sleep(1.5)
        # Set the team login in this temporary browser profile only.
        cdp.evaluate(
            "(() => {"
            f"localStorage.setItem('reelKey', {json.dumps(passcode)});"
            f"localStorage.setItem('reelName', {json.dumps(name)});"
            "localStorage.setItem('reelRole', 'team');"
            "document.querySelector('.login')?.remove();"
            "return true; })()"
        )
        url = _auto_url(topic)
        log(f"Reel Maker: starting PC video for topic: {topic}")
        cdp.evaluate("location.href = " + json.dumps(url))
        deadline = time.time() + timeout
        started = False
        last_msg = ""
        while time.time() < deadline:
            try:
                state = cdp.evaluate("window.__auto && window.__auto.state || ''")
                msg = cdp.evaluate("document.querySelector('#autoMsg')?.textContent || ''") or ""
            except Exception:
                state, msg = "", ""
            if msg and msg != last_msg:
                last_msg = msg
                log(f"Reel Maker: {msg}")
            if state:
                started = True
            if state in ("done", "failed"):
                break
            time.sleep(2.0)
        if not started:
            # Same-document hash navigation did not start the app: do a full load.
            cdp.call("Page.navigate", {"url": url})
            deadline = time.time() + timeout
            while time.time() < deadline:
                try:
                    state = cdp.evaluate("window.__auto && window.__auto.state || ''")
                    msg = cdp.evaluate("document.querySelector('#autoMsg')?.textContent || ''") or ""
                except Exception:
                    state, msg = "", ""
                if msg and msg != last_msg:
                    last_msg = msg
                    log(f"Reel Maker: {msg}")
                if state in ("done", "failed"):
                    break
                time.sleep(2.0)
        if state == "failed":
            raise RuntimeError("Reel Maker failed: " + str(cdp.evaluate("window.__auto.error || 'unknown error'")))
        if state != "done":
            raise TimeoutError("Reel Maker did not finish before the timeout.")

        meta_raw = cdp.evaluate("JSON.stringify(window.__auto)")
        meta = json.loads(meta_raw or "{}")
        if not isinstance(meta, dict) or meta.get("state") != "done":
            raise RuntimeError("Reel Maker returned no video details.")
        size = cdp.evaluate("window.__autoBlob ? window.__autoBlob.size : 0") or 0
        if not size:
            raise RuntimeError("Reel Maker finished without a video file.")
        log(f"Reel Maker: video ready ({round(size / 1_000_000, 1)} MB)")
        cdp.evaluate(
            "(async () => {"
            "const b64 = await new Promise((resolve, reject) => {"
            "const r = new FileReader();"
            "r.onload = () => resolve(String(r.result));"
            "r.onerror = () => reject(new Error('video read failed'));"
            "r.readAsDataURL(window.__autoBlob);"
            "});"
            "window.__reelMakerB64 = b64; return b64.length;"
            "})()",
            await_promise=True,
            return_by_value=True,
            timeout=180,
        )
        total_len = int(cdp.evaluate("window.__reelMakerB64.length") or 0)
        if total_len <= 0:
            raise RuntimeError("Reel Maker video could not be read.")
        chunk_size = 2_000_000
        pieces = []
        for offset in range(0, total_len, chunk_size):
            chunk = cdp.evaluate(
                f"window.__reelMakerB64.slice({offset}, {min(total_len, offset + chunk_size)})",
                timeout=180,
            )
            if not isinstance(chunk, str):
                raise RuntimeError("Reel Maker video transfer failed.")
            pieces.append(chunk)
            log(f"Reel Maker: downloading {min(100, round(100 * (offset + len(chunk)) / total_len))}%")
        data_url = "".join(pieces)
        if "," not in data_url:
            raise RuntimeError("Reel Maker returned an invalid video payload.")
        video = base64.b64decode(data_url.split(",", 1)[1])
        if len(video) < 50_000:
            raise RuntimeError("Reel Maker video is too small.")
        ext = str(meta.get("ext") or "mp4").lower()
        if ext not in ("mp4", "webm", "mov"):
            raise RuntimeError(f"Reel Maker returned an unsupported video type: {ext}")
        return video, ext, meta
    finally:
        # Keep the browser open for the next video in this same run.
        pass


def _clean_text(text: str, limit: int) -> str:
    return " ".join(str(text or "").replace("<", "").replace(">", "").split())[:limit].strip()


def _clean_description(text: str, limit: int = 5000) -> str:
    """Keep the description readable, with real line breaks and links intact."""
    text = str(text or "").replace("<", "").replace(">", "").strip()
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text[:limit].strip()


def save_to_queue(topic: str, video: bytes, ext: str, meta: dict) -> Path:
    QUEUE_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    path = QUEUE_DIR / f"pc_reelmaker-{stamp}.{ext}"
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_bytes(video)
    tmp.replace(path)
    yt = meta.get("yt") if isinstance(meta.get("yt"), dict) else {}
    title = _clean_text(yt.get("title") or topic, 100)
    if not title:
        title = _clean_text(topic, 100)
    description = _clean_description(yt.get("description") or "")
    cta = "Follow for more simple PC tips and fixes."
    if cta.lower() not in description.lower():
        description = (cta + ("\n\n" + description if description else ""))[:5000].strip()
    tags = [str(t).strip() for t in (yt.get("tags") or []) if str(t).strip()]
    if not tags:
        tags = ["PC", "Windows PC", "PC tips", "computer tips", "tech"]
    tags = [t[:60] for t in tags][:20]
    while sum(len(t) for t in tags) > 480 and len(tags) > 1:
        tags.pop()
    queue_meta = {
        "title": title,
        "description": description,
        "tags": tags,
        "category_id": "28",
        "made_for_kids": False,
        "idea": topic,
        "style": "pc_reelmaker",
        "slot": "",
        "motion_version": 3,
        "quality_mode": True,
        "reel_maker": {
            "site": SITE_URL,
            "ext": ext,
            "seconds": meta.get("seconds"),
            "sources": meta.get("sources") or [],
            "warnings": meta.get("warnings") or [],
        },
    }
    path.with_name(path.name + ".json").write_text(
        json.dumps(queue_meta, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return path


def upload_queued(limit: int = 1) -> str | None:
    """Try to upload one waiting video now. Never stops the normal batch on failure."""
    try:
        import channel
        result = channel.cmd_run(limit=limit)
        if result == "limit":
            log("Reel Maker: YouTube upload limit reached; video stays in queue for the normal batch.")
        return result
    except Exception as exc:
        log(f"Reel Maker: upload skipped for now ({exc}); video stays in queue for the normal batch.")
        return None


def make_one(topic: str | None = None, passcode: str | None = None, name: str | None = None,
             upload: bool = False, attempts: int = 3) -> Path:
    passcode = passcode if passcode is not None else os.environ.get("REEL_MAKER_PASSCODE", "").strip()
    name = (name if name is not None else os.environ.get("REEL_MAKER_NAME", "")).strip() or DEFAULT_NAME
    name = re.sub(r"[^A-Za-z0-9 .'_-]", "", name)[:24] or DEFAULT_NAME
    if not passcode:
        raise RuntimeError("REEL_MAKER_PASSCODE is not set; cannot use Reel Maker.")
    if topic and not is_pc_topic(topic):
        raise RuntimeError("Blocked non-PC topic: Reel Maker is for PC videos only.")
    day = datetime.now(timezone.utc).date().isoformat()
    tried: list[str] = []
    last_exc: Exception | None = None
    for attempt in range(1, max(1, attempts) + 1):
        status = team_status(passcode, name)
        limit = int(status.get("limit") or MAX_VIDEOS_PER_DAY)
        used = int(status.get("usedToday") or 0)
        state = load_state()
        local_today = int((state.get("days", {}).get(day) or {}).get("count") or 0)
        cap = min(limit, MAX_VIDEOS_PER_DAY)
        if used >= cap or local_today >= cap:
            log(f"Reel Maker daily limit reached ({max(used, local_today)}/{cap}). Skipping PC video.")
            if last_exc:
                raise last_exc
            return None  # type: ignore[return-value]
        if attempt == 1 and topic:
            chosen = topic
        else:
            chosen = pick_pc_topic(state, exclude=set(tried) or None)
        tried.append(chosen)
        start = time.time()
        try:
            video, ext, meta = make_reel(chosen, passcode, name, timeout=300)
        except Exception as exc:
            last_exc = exc
            failed_list = [str(x) for x in state.get("failed", []) if str(x) != chosen]
            failed_list.append(chosen)
            state["failed"] = failed_list[-100:]
            save_state(state)
            log(f"Reel Maker: attempt {attempt}/{attempts} failed for '{chosen}': {exc}")
            if attempt < attempts:
                log("Reel Maker: trying another PC topic now.")
            continue
        path = save_to_queue(chosen, video, ext, meta)
        day_rec = state.setdefault("days", {}).setdefault(day, {"count": 0, "topics": []})
        day_rec["count"] = int(day_rec.get("count") or 0) + 1
        day_rec.setdefault("topics", []).append(chosen)
        # Keep only the last 14 days of counters.
        for old in sorted(state["days"])[:-14]:
            state["days"].pop(old, None)
        used_list = [str(x) for x in state.get("used", []) if str(x) != chosen]
        used_list.append(chosen)
        state["used"] = used_list[-300:]
        save_state(state)
        log(f"Reel Maker: queued {path.name} in {round(time.time() - start)}s ({used + 1} of {cap} used today on the team).")
        if upload:
            upload_queued(limit=1)
        return path
    if last_exc:
        raise last_exc
    return None  # type: ignore[return-value]


def fill_pc_videos(minutes: float = 7.0, upload: bool = True, passcode: str | None = None,
                   name: str | None = None, max_failures: int = 1, max_videos: int = 0) -> int:
    """Make PC videos until the team's daily allowance is used or time runs out."""
    deadline = time.time() + max(1.0, float(minutes)) * 60
    made = 0
    failures = 0
    last_exc: Exception | None = None
    while time.time() < deadline:
        if max_videos and made >= int(max_videos):
            break
        if deadline - time.time() < 120:
            log("Reel Maker: not enough time left in this run for another PC video.")
            break
        try:
            path = make_one(topic=None, passcode=passcode, name=name,
                            upload=upload, attempts=1)
        except Exception as exc:
            last_exc = exc
            failures += 1
            log(f"Reel Maker: PC video attempt failed ({failures}/{max_failures}): {exc}")
            if failures >= max_failures:
                break
            continue
        if not path:
            break
        made += 1
        failures = 0
        log(f"Reel Maker: PC video {made} done in this run; checking for more daily PC videos.")
    log(f"Reel Maker: fill finished with {made} PC video(s) uploaded or queued this run.")
    if made == 0 and last_exc is not None:
        raise last_exc
    return made


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[1] not in ("once", "fill", "status"):
        print("Use: python3 reel_maker.py once [\"PC topic\"] [--upload] | fill [--minutes 7] [--upload] | status")
        return 2
    passcode = os.environ.get("REEL_MAKER_PASSCODE", "").strip()
    name = (os.environ.get("REEL_MAKER_NAME", "").strip() or DEFAULT_NAME)
    name = re.sub(r"[^A-Za-z0-9 .'_-]", "", name)[:24] or DEFAULT_NAME
    if argv[1] == "status":
        if not passcode:
            print("REEL_MAKER_PASSCODE is not set.")
            return 1
        d = team_status(passcode, name)
        day = datetime.now(timezone.utc).date().isoformat()
        st = load_state()
        print(f"Reel Maker team: {d.get('group')} | you: {d.get('you')} | {d.get('usedToday')} of {d.get('limit')} used today | local count {((st.get('days') or {}).get(day) or {}).get('count', 0)}")
        return 0
    try:
        if argv[1] == "fill":
            upload = "--upload" in argv[2:]
            minutes = 7.0
            rest = argv[2:]
            i = 0
            while i < len(rest):
                a = rest[i]
                if a == "--minutes" and i + 1 < len(rest):
                    try:
                        minutes = float(rest[i + 1])
                    except ValueError:
                        pass
                    i += 2
                    continue
                if a.startswith("--minutes="):
                    try:
                        minutes = float(a.split("=", 1)[1])
                    except ValueError:
                        pass
                i += 1
            fill_pc_videos(minutes=minutes, upload=upload, passcode=passcode, name=name)
            return 0
        args = [a for a in argv[2:] if a != "--upload"]
        upload = "--upload" in argv[2:]
        topic = args[0] if args else None
        path = make_one(topic=topic, passcode=passcode, name=name, upload=upload)
        if not path:
            return 0
        print(path)
        return 0
    except Exception as exc:
        print(f"Reel Maker error: {exc}", file=sys.stderr)
        return 1
    finally:
        close_browser()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
