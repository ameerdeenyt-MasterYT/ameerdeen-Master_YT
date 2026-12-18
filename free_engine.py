#!/usr/bin/env python3
"""free_engine.py - make a short video for free, with no API key.

How it works:
  1. A free text service (text.pollinations.ai, no account) writes 4 short lines.
     If it fails, a built-in script is used.
  2. A free image service (image.pollinations.ai, no account) draws one picture
     per line. It allows about 1 picture per 45 seconds.
  3. The Mac's built-in voice ("say") reads the script.
  4. ffmpeg (from the local .vendor folder) joins the pictures with a zoom
     effect and the voice into a 9:16 MP4.

The free image service adds a small watermark to each picture.
"""

import base64
from array import array
import concurrent.futures
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import wave
from pathlib import Path

import channel

ROOT = Path(__file__).resolve().parent
VENDOR_DIR = ROOT / ".vendor"
TEXT_URL = "https://text.pollinations.ai/"
IMAGE_URL = "https://image.pollinations.ai/prompt/"
USER_AGENT = "mychannel/1.0"

# Safety mode: only approved providers and HTTPS download hosts are used.
SAFE_IMAGE_PROVIDERS = ("agnes", "pollinations", "aihorde")
SAFE_VIDEO_PROVIDERS = ("agnes",)
TRUSTED_DOMAINS = (
    "agnes-ai.com", "pollinations.ai", "aihorde.net", "wavespeed.ai",
    "wikipedia.org", "wikimedia.org", "fotmob.com", "news.google.com", "youtube.com",
)


def is_trusted_url(url, domains=None):
    """True only for HTTPS URLs on an approved host (or its subdomains)."""
    try:
        parsed = urllib.parse.urlparse(str(url or "").strip())
    except ValueError:
        return False
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        return False
    host = parsed.hostname.lower().rstrip(".")
    allowed = tuple(domains or TRUSTED_DOMAINS)
    return any(host == d or host.endswith("." + d) for d in allowed)


def require_trusted_url(url, service="download", domains=None):
    """Block any download or request outside the approved HTTPS hosts."""
    if not is_trusted_url(url, domains):
        raise channel.ChannelError(
            f"Blocked unsafe {service} URL: only approved providers and secure HTTPS hosts are allowed."
        )
    return str(url).strip()


# --------------------------------------------------------------------------
# ffmpeg
# --------------------------------------------------------------------------

def ffmpeg_exe():
    if str(VENDOR_DIR) not in sys.path:
        sys.path.insert(0, str(VENDOR_DIR))
    try:
        import imageio_ffmpeg
    except ImportError:
        raise channel.ChannelError(
            "ffmpeg is not installed. Run: python3 -m pip install --target .vendor imageio-ffmpeg"
        )
    exe = Path(imageio_ffmpeg.get_ffmpeg_exe())
    if not exe.exists():
        raise channel.ChannelError(
            "ffmpeg file is missing. Run: python3 -m pip install --target .vendor imageio-ffmpeg"
        )
    return str(exe)


# --------------------------------------------------------------------------
# Free web services (no account, no key)
# --------------------------------------------------------------------------

def _http_get(url, timeout=90):
    url = require_trusted_url(url, "image/text service", ("pollinations.ai",))
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.headers, resp.read()
    except urllib.error.HTTPError as e:
        try:
            body = e.read()
        except Exception:
            body = b""
        return e.code, e.headers, body
    except (urllib.error.URLError, OSError, TimeoutError) as e:
        raise channel.ChannelError(f"Free service network error: {e}")


def fetch_script(prompt):
    """Ask the free text service for a short script. Returns plain text."""
    url = TEXT_URL + urllib.parse.quote(prompt, safe="")
    status, headers, body = _http_get(url, timeout=45)
    if status in (402, 429):
        wait = headers.get("Retry-After") if headers else None
        raise channel.ChannelError(f"free text service is busy (HTTP {status}, retry after {wait}s)")
    if status != 200:
        raise channel.ChannelError(f"free text service error (HTTP {status})")
    return body.decode("utf-8", "replace").strip()


def parse_script(text, min_lines=4, max_lines=4):
    """Clean the model reply into a list of short narration lines."""
    lines = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        line = re.sub(r"^\s*(?:[-*\u2022]|\d+[\.\)])\s*", "", line)
        line = line.strip().strip('"').strip("'").strip()
        if not line:
            continue
        if len(line) > 220:
            line = line[:220].rsplit(" ", 1)[0]
        lines.append(line)
        if len(lines) >= max_lines:
            break
    if len(lines) < min_lines:
        return None
    return lines


def fetch_image(prompt, dest, width, height, seed, attempts=3):
    """Download one generated picture to dest. Waits on busy replies."""
    params = urllib.parse.urlencode({
        "width": width, "height": height, "seed": seed, "nologo": "true",
    })
    url = f"{IMAGE_URL}{urllib.parse.quote(prompt, safe='')}?{params}"
    last_error = "no response"
    for _ in range(attempts):
        status, headers, body = _http_get(url, timeout=150)
        ctype = ""
        if headers is not None:
            try:
                ctype = (headers.get("Content-Type") or "").lower()
            except Exception:
                ctype = ""
        if status == 200 and ctype.startswith("image/") and len(body) > 1000:
            dest.write_bytes(body)
            return
        last_error = f"HTTP {status}"
        if status in (402, 429, 500, 502, 503):
            wait = None
            if headers is not None:
                try:
                    wait = float(headers.get("Retry-After"))
                except Exception:
                    wait = None
            wait = 46 if wait is None else min(max(wait, 5), 120)
            channel.log(f"Free image service is busy ({last_error}). Waiting {int(wait)}s...")
            time.sleep(wait)
            continue
        raise channel.ChannelError(
            f"Free image service error ({last_error}): {body[:160].decode('utf-8', 'replace')}"
        )
    raise channel.ChannelError(f"Free image service did not return an image ({last_error}).")


# --------------------------------------------------------------------------
# Agnes AI free image + image-to-video (optional; needs AGNES_API_KEY in .env)
# --------------------------------------------------------------------------

AGNES_BASE = "https://apihub.agnes-ai.com"
AGNES_DEFAULT_IMAGE_MODEL = "agnes-image-2.5-flash"
AGNES_DEFAULT_VIDEO_MODEL = "agnes-video-2.5-flash"
_agnes_last_create = [0.0]
_agnes_image_lock = threading.Lock()
_agnes_last_image = [0.0]


def _load_dotenv():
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


def agnes_api_key():
    _load_dotenv()
    return (os.environ.get("AGNES_API_KEY") or "").strip()


def _agnes_call(method, url, key, payload=None, timeout=120, raw=False):
    url = require_trusted_url(url, "Agnes AI", ("agnes-ai.com",))
    headers = {"Authorization": f"Bearer {key}", "User-Agent": USER_AGENT}
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read()
            if raw:
                return resp.status, body
            try:
                return resp.status, json.loads(body.decode("utf-8", "replace"))
            except ValueError:
                return resp.status, {"detail": body[:300].decode("utf-8", "replace")}
    except urllib.error.HTTPError as e:
        try:
            body = e.read()
        except Exception:
            body = b""
        if raw:
            return e.code, body
        try:
            return e.code, json.loads(body.decode("utf-8", "replace"))
        except ValueError:
            return e.code, {"detail": body[:300].decode("utf-8", "replace")}
    except (urllib.error.URLError, OSError, TimeoutError) as e:
        raise channel.ChannelError(f"Agnes AI network error: {e}")


def agnes_image(prompt, dest, width, height, free_cfg):
    """Draw one picture with the free Agnes image model. Raises ChannelError on failure."""
    key = agnes_api_key()
    if not key:
        raise channel.ChannelError("AGNES_API_KEY is not set in .env")
    model = str(free_cfg.get("agnes_image_model") or AGNES_DEFAULT_IMAGE_MODEL)
    url = f"{AGNES_BASE}/v1/images/generations"
    sizes = [f"{width}x{height}", "1024x1792", "1024x1024"]
    last = "no response"
    for size in sizes:
        status = 0
        data = {}
        for attempt in range(3):
            try:
                status, data = _agnes_call("POST", url, key, {
                    "model": model, "prompt": prompt, "n": 1, "size": size,
                }, timeout=75)
            except channel.ChannelError as e:
                last = str(e)
                wait = 5 * (attempt + 1)
                channel.log(f"Agnes image network problem ({last}). Waiting {wait}s, then retry...")
                time.sleep(wait)
                status = 0
                data = {}
                continue
            if status == 429 or status in (500, 502, 503, 504):
                wait = 8 * (attempt + 1)
                channel.log(f"Agnes image is busy (HTTP {status}). Waiting {wait}s...")
                last = f"HTTP {status}"
                time.sleep(wait)
                continue
            break
        if status == 0:
            raise channel.ChannelError(f"Agnes image failed after retries ({last})")
        if status != 200 or not isinstance(data, dict):
            last = f"HTTP {status}: {str(data)[:160]}"
            if status in (400, 422):
                continue
            raise channel.ChannelError(f"Agnes image failed ({last})")
        items = data.get("data") or []
        if not items:
            last = "no image in reply"
            continue
        item = items[0]
        if item.get("url"):
            safe_url = require_trusted_url(item["url"], "Agnes image", ("agnes-ai.com",))
            req = urllib.request.Request(safe_url, headers={"User-Agent": USER_AGENT})
            try:
                with urllib.request.urlopen(req, timeout=180) as r:
                    dest.write_bytes(r.read())
            except (urllib.error.URLError, OSError, TimeoutError) as e:
                raise channel.ChannelError(f"Could not download Agnes image: {e}")
            return
        if item.get("b64_json"):
            dest.write_bytes(base64.b64decode(item["b64_json"]))
            return
        last = "reply has no url or b64_json"
    raise channel.ChannelError(f"Agnes image failed ({last})")


def agnes_image_edit(prompt, src_path, dest, width, height, free_cfg):
    """Make the next moment of an existing picture with Agnes image editing (free).
    Keeps the same character and background, and changes the pose or action.
    src_path can be one picture or a list of reference pictures."""
    key = agnes_api_key()
    if not key:
        raise channel.ChannelError("AGNES_API_KEY is not set in .env")
    model = str(free_cfg.get("agnes_image_model") or AGNES_DEFAULT_IMAGE_MODEL)
    url = f"{AGNES_BASE}/v1/images/generations"
    sources = list(src_path) if isinstance(src_path, (list, tuple)) else [src_path]
    data_uris = []
    for source in sources:
        raw = Path(source).read_bytes()
        mime = "image/png" if raw[:8] == b"\x89PNG\r\n\x1a\n" else "image/jpeg"
        data_uris.append(f"data:{mime};base64," + base64.b64encode(raw).decode("ascii"))
    last = "no response"
    for size in (f"{width}x{height}", "1024x1792", "1024x1024"):
        payload = {"model": model, "prompt": prompt, "n": 1, "size": size,
                   "extra_body": {"image": data_uris}}
        status = 0
        data = {}
        for attempt in range(3):
            with _agnes_image_lock:
                gap = max(0.0, float(free_cfg.get("agnes_image_gap_seconds", 1.0) or 0))
                wait = gap - (time.time() - _agnes_last_image[0])
                if _agnes_last_image[0] and wait > 0:
                    time.sleep(wait)
                _agnes_last_image[0] = time.time()
            try:
                status, data = _agnes_call("POST", url, key, payload, timeout=75)
            except channel.ChannelError as e:
                last = str(e)
                time.sleep(4 * (attempt + 1))
                status = 0
                data = {}
                continue
            if status == 429 or status in (500, 502, 503, 504):
                last = f"HTTP {status}"
                time.sleep(6 * (attempt + 1))
                continue
            break
        if status == 0 and last.startswith("Agnes AI network error"):
            raise channel.ChannelError(f"Agnes image edit failed after retries ({last})")
        if status != 200 or not isinstance(data, dict):
            last = f"HTTP {status}: {str(data)[:150]}"
            if status in (400, 422):
                continue
            raise channel.ChannelError(f"Agnes image edit failed ({last})")
        items = data.get("data") or []
        if not items:
            last = "no image in reply"
            continue
        item = items[0]
        if item.get("url"):
            safe_url = require_trusted_url(item["url"], "edited Agnes image", ("agnes-ai.com",))
            req = urllib.request.Request(safe_url, headers={"User-Agent": USER_AGENT})
            try:
                with urllib.request.urlopen(req, timeout=180) as r:
                    dest.write_bytes(r.read())
            except (urllib.error.URLError, OSError, TimeoutError) as e:
                raise channel.ChannelError(f"Could not download edited Agnes image: {e}")
            return
        if item.get("b64_json"):
            dest.write_bytes(base64.b64decode(item["b64_json"]))
            return
        last = "reply has no url or b64_json"
    raise channel.ChannelError(f"Agnes image edit failed ({last})")


POLLINATIONS_BASE = "https://image.pollinations.ai/prompt/"


# Real player reference photos from Wikipedia/Wikimedia for accurate likeness.
PLAYER_WIKI_TITLES = {
    "Achraf Hakimi": "Achraf Hakimi",
    "Alessandro Bastoni": "Alessandro Bastoni",
    "Alphonso Davies": "Alphonso Davies",
    "Antoine Griezmann": "Antoine Griezmann",
    "Bernardo Silva": "Bernardo Silva",
    "Bradley Barcola": "Bradley Barcola",
    "Bruno Fernandes": "Bruno Fernandes",
    "Bukayo Saka": "Bukayo Saka",
    "Christian Pulisic": "Christian Pulisic",
    "Cole Palmer": "Cole Palmer",
    "Cristian Romero": "Cristian Romero",
    "Declan Rice": "Declan Rice",
    "Dusan Vlahovic": "Dušan Vlahović",
    "Enzo Fernandez": "Enzo Fernández",
    "Erling Haaland": "Erling Haaland",
    "Federico Dimarco": "Federico Dimarco",
    "Federico Valverde": "Federico Valverde",
    "Harry Kane": "Harry Kane",
    "Jamal Musiala": "Jamal Musiala",
    "James Maddison": "James Maddison",
    "Joshua Kimmich": "Joshua Kimmich",
    "Jude Bellingham": "Jude Bellingham",
    "Julian Alvarez": "Julián Álvarez",
    "Karim Adeyemi": "Karim Adeyemi",
    "Kenan Yildiz": "Kenan Yıldız",
    "Kevin De Bruyne": "Kevin De Bruyne",
    "Kobbie Mainoo": "Kobbie Mainoo",
    "Kylian Mbappe": "Kylian Mbappé",
    "Lamine Yamal": "Lamine Yamal",
    "Lautaro Martinez": "Lautaro Martínez",
    "Marcus Thuram": "Marcus Thuram",
    "Marquinhos": "Marquinhos (footballer)",
    "Mason Greenwood": "Mason Greenwood",
    "Michael Olise": "Michael Olise",
    "Mohamed Salah": "Mohamed Salah",
    "Nicolo Barella": "Nicolò Barella",
    "Ousmane Dembele": "Ousmane Dembélé",
    "Pedri": "Pedri",
    "Phil Foden": "Phil Foden",
    "Rafael Leao": "Rafael Leão",
    "Raphinha": "Raphinha (footballer, born 1996)",
    "Rodri": "Rodri (footballer, born 1996)",
    "Rodrygo": "Rodrygo",
    "Romelu Lukaku": "Romelu Lukaku",
    "Serhou Guirassy": "Serhou Guirassy",
    "Vinicius Junior": "Vinícius Júnior",
    "Virgil van Dijk": "Virgil van Dijk",
    "Vitinha": "Vitinha (footballer, born 2000)",
}


def player_names_in_prompt(text):
    """Find real player names written like 'Name, a real human football star'."""
    names = []
    pattern = r"([A-Z][A-Za-zÀ-ÿ'’.-]*(?:\s+[A-Za-zÀ-ÿ'’.-]*){0,3}),\s*a real human football star"
    for match in re.finditer(pattern, str(text or "")):
        name = " ".join(match.group(1).split())
        if name not in names and name not in ("Leo", "Marco"):
            names.append(name)
    return names


def wikipedia_player_photo(name, dest, timeout=25):
    """Download one real player photo from Wikipedia for face likeness."""
    title = PLAYER_WIKI_TITLES.get(name, name)
    url = "https://en.wikipedia.org/api/rest_v1/page/summary/" + urllib.parse.quote(
        title.replace(" ", "_"), safe=""
    )
    url = require_trusted_url(url, "Wikipedia lookup", ("wikipedia.org",))
    headers = {"User-Agent": "MasterYTStudio/1.0 (free football video photo lookup)"}
    data = None
    for attempt in range(2):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8", "replace"))
            break
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt == 0:
                time.sleep(2.5)
                continue
            return None
        except (urllib.error.URLError, OSError, TimeoutError, ValueError):
            return None
    if not isinstance(data, dict) or data.get("type") == "disambiguation":
        return None
    for key in ("originalimage", "thumbnail"):
        source = (data.get(key) or {}).get("source")
        if not source or not is_trusted_url(source, ("wikipedia.org", "wikimedia.org")):
            channel.log("Skipped a reference photo URL outside Wikipedia/Wikimedia.")
            continue
        try:
            req = urllib.request.Request(source, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                length = resp.headers.get("Content-Length")
                if length and int(length) > 9_000_000:
                    continue
                raw = resp.read(9_000_000)
            if len(raw) < 2000:
                continue
            if raw[:8] == b"\x89PNG\r\n\x1a\n" or raw[:2] == b"\xff\xd8":
                Path(dest).write_bytes(raw)
                return Path(dest)
        except (urllib.error.URLError, OSError, TimeoutError, ValueError):
            continue
    return None


def _crop_watermark(ffmpeg, raw_path, dest):
    """Crop off the small bottom watermark added by the free Pollinations image service."""
    try:
        proc = subprocess.run(
            [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(raw_path),
             "-vf", "crop=iw:ih*0.92:0:0", "-q:v", "2", str(dest)],
            capture_output=True, text=True, timeout=60,
        )
        if proc.returncode == 0 and dest.exists() and dest.stat().st_size > 1000:
            return
    except (OSError, subprocess.SubprocessError):
        pass
    shutil.copyfile(raw_path, dest)


def pollinations_image(prompt, dest, width, height, seed, free_cfg):
    """Free no-account image from Pollinations AI. Crops the small watermark."""
    models = free_cfg.get("pollinations_image_models") or ["flux", "sana"]
    if isinstance(models, str):
        models = [m.strip() for m in models.split(",") if m.strip()]
    last = "no response"
    raw = Path(str(dest) + ".raw.jpg")
    for model in models:
        params = urllib.parse.urlencode({
            "width": int(width), "height": int(height), "seed": int(seed),
            "model": model, "nologo": "true",
        })
        url = f"{POLLINATIONS_BASE}{urllib.parse.quote(prompt, safe='')}?{params}"
        try:
            status, headers, body = _http_get(url, timeout=180)
        except channel.ChannelError as e:
            last = str(e)
            continue
        ctype = ""
        if headers is not None:
            try:
                ctype = (headers.get("Content-Type") or "").lower()
            except Exception:
                ctype = ""
        if status == 200 and ctype.startswith("image/") and len(body) > 5000:
            raw.write_bytes(body)
            _crop_watermark(ffmpeg_exe(), raw, dest)
            try:
                raw.unlink()
            except OSError:
                pass
            if dest.exists() and dest.stat().st_size > 5000:
                return
        last = f"HTTP {status} {ctype}".strip()
    raise channel.ChannelError(f"Pollinations image failed ({last})")


def aihorde_image(prompt, dest, width, height, seed, free_cfg):
    """Free AI Horde (aihorde.net) image. Skips fast when the free queue is long."""
    max_wait = float(free_cfg.get("aihorde_max_wait_seconds", 12) or 0)
    headers = {
        "Content-Type": "application/json", "User-Agent": "mychannel/1.0:unknown:local",
        "apikey": "0000000000", "Client-Agent": "mychannel:1.0:unknown",
    }
    payload = {
        "prompt": prompt[:1000],
        "params": {"width": 576, "height": 1024, "steps": 8, "cfg_scale": 1,
                   "sampler_name": "k_euler", "karras": False},
        "models": ["Flux.1-Schnell fp8 (Compact)", "SDXL 1.0"],
        "nsfw": False, "censor_nsfw": True, "r2": True,
    }
    try:
        req = urllib.request.Request(
            "https://aihorde.net/api/v2/generate/async",
            data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST",
        )
        with urllib.request.urlopen(req, timeout=25) as r:
            jid = json.loads(r.read().decode("utf-8", "replace")).get("id")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:160]
        raise channel.ChannelError(f"AI Horde HTTP {e.code}: {body}")
    except Exception as e:
        raise channel.ChannelError(f"AI Horde submit failed: {e}")
    if not jid:
        raise channel.ChannelError("AI Horde did not return a job id")

    def cancel():
        try:
            req = urllib.request.Request(
                f"https://aihorde.net/api/v2/generate/status/{jid}",
                headers=headers, method="DELETE",
            )
            urllib.request.urlopen(req, timeout=10).read()
        except Exception:
            pass

    deadline = time.time() + max(1.0, max_wait)
    finished = False
    try:
        while time.time() < deadline:
            time.sleep(2.0)
            req = urllib.request.Request(
                f"https://aihorde.net/api/v2/generate/check/{jid}", headers=headers,
            )
            chk = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "replace"))
            if chk.get("faulted"):
                raise channel.ChannelError("AI Horde job faulted")
            if chk.get("finished"):
                finished = True
                break
            wait_left = float(chk.get("wait_time") or 0)
            if wait_left > max(5.0, max_wait * 0.7):
                raise channel.ChannelError(f"AI Horde queue busy (about {int(wait_left)}s wait)")
    except channel.ChannelError:
        cancel()
        raise
    except Exception as e:
        cancel()
        raise channel.ChannelError(f"AI Horde check failed: {e}")
    if not finished:
        cancel()
        raise channel.ChannelError("AI Horde did not finish in time")
    try:
        req = urllib.request.Request(
            f"https://aihorde.net/api/v2/generate/status/{jid}", headers=headers,
        )
        st = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "replace"))
        gens = st.get("generations") or []
        url = gens[0].get("url") if gens else ""
        if not url:
            raise channel.ChannelError("AI Horde returned no image url")
        safe_url = require_trusted_url(url, "AI Horde image", ("aihorde.net",))
        req = urllib.request.Request(safe_url, headers={"User-Agent": USER_AGENT})
        data = urllib.request.urlopen(req, timeout=90).read()
    except channel.ChannelError:
        raise
    except Exception as e:
        raise channel.ChannelError(f"AI Horde download failed: {e}")
    raw = Path(str(dest) + ".raw.webp")
    raw.write_bytes(data)
    try:
        proc = subprocess.run(
            [ffmpeg_exe(), "-y", "-hide_banner", "-loglevel", "error", "-i", str(raw),
             "-vf", f"scale={int(width)}:{int(height)}:force_original_aspect_ratio=increase:flags=lanczos,"
                    f"crop={int(width)}:{int(height)},unsharp=5:5:0.5:3:3:0.0",
             "-q:v", "2", str(dest)],
            capture_output=True, text=True, timeout=60,
        )
        if proc.returncode != 0 or not dest.exists() or dest.stat().st_size < 5000:
            raise channel.ChannelError("AI Horde image convert failed")
    finally:
        try:
            raw.unlink()
        except OSError:
            pass


def image_quality_score(ffmpeg, path, provider=""):
    """Score a picture for sharpness, resolution and detail so we can pick the best one."""
    try:
        proc = subprocess.run(
            [ffmpeg, "-hide_banner", "-i", str(path), "-vf",
             "scale=512:-1,blurdetect=block_width=32:block_height=32,metadata=print",
             "-f", "null", "-"],
            capture_output=True, text=True, timeout=40,
        )
        text = proc.stderr or ""
        m = re.search(r"blur mean:\s*([0-9.]+)", text)
        blur = float(m.group(1)) if m else 8.0
        dims = re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", text)
        pixels = (int(dims.group(1)) * int(dims.group(2))) if dims else 0
        size = path.stat().st_size
        score = max(0.0, 16.0 - blur) * 2.0
        score += min(pixels, 2000000) / 2000000.0 * 8.0
        score += min(6.0, math.log10(max(1000, size)) * 1.5)
        # Slight bonus for the strongest studio model, so we only replace it when another site beats it clearly.
        score += {"agnes": 1.5, "pollinations": 0.5, "aihorde": 0.0}.get(provider, 0.0)
        return round(score, 2)
    except Exception:
        return 0.0


def generate_scene_image(ffmpeg, prompt, dest, width, height, seed, free_cfg, providers, state=None):
    """Ask several free image websites for the same scene, score each picture, keep the best."""
    state = state if state is not None else {}
    candidates = []
    for prov in providers:
        if (state.get("disabled") or {}).get(prov):
            continue
        cand = dest.with_name(f"{dest.stem}_{prov}.jpg")
        started = time.time()
        try:
            if prov == "agnes":
                channel.log(f"  {dest.stem}: asking Agnes AI...")
                agnes_image(prompt, cand, width, height, free_cfg)
            elif prov == "pollinations":
                channel.log(f"  {dest.stem}: asking Pollinations...")
                pollinations_image(prompt, cand, width, height, seed, free_cfg)
            elif prov == "aihorde":
                channel.log(f"  {dest.stem}: asking AI Horde...")
                aihorde_image(prompt, cand, width, height, seed, free_cfg)
            else:
                continue
            if not cand.exists() or cand.stat().st_size < 5000:
                raise channel.ChannelError("empty image")
            if looks_like_collage(ffmpeg, cand):
                raise channel.ChannelError("picture looks like a collage")
            score = image_quality_score(ffmpeg, cand, prov)
            candidates.append((score, prov, cand))
            channel.log(f"  {dest.stem}: {prov} done in {round(time.time() - started, 1)}s, quality {score}")
        except Exception as e:
            fails = (state.setdefault("failures", {}).get(prov, 0) or 0) + 1
            state["failures"][prov] = fails
            if prov == "aihorde" or fails >= 2 or (prov == "pollinations" and ("402" in str(e) or "FREE_LIMIT" in str(e))):
                state.setdefault("disabled", {})[prov] = True
            channel.log(f"  {dest.stem}: {prov} failed ({str(e)[:150]})")
    if not candidates:
        raise channel.ChannelError("every picture website failed")
    candidates.sort(key=lambda item: item[0], reverse=True)
    best_score, best_provider, best_path = candidates[0]
    shutil.copyfile(best_path, dest)
    others = ", ".join(f"{p}={s}" for s, p, _ in candidates[1:])
    note = f" (other scores: {others})" if others else ""
    channel.log(f"Scene {dest.stem}: picked {best_provider} (quality {best_score}){note}")
    return best_provider


def _upload_public_image(path):
    """Disabled for safety: no local picture is uploaded to unknown public file hosts."""
    return ""


def motion_prompt(description, human=False, action="", quality=False):
    """Prompt that tells the video model how to move the characters in a scene."""
    act = f" The main action: {action}." if action else ""
    start = ("Start moving at the very first frame. Show a big clear movement in the first second, "
             "with no slow intro, no fade-in and no still opening. ")
    if quality:
        start += (
            "Use accurate natural motion and correct body physics: faces, hands, arms, legs and "
            "clothes move correctly. No warping, no extra limbs, no sliding, no morphing and no frozen frames. "
        )
    if human:
        return (
            f"{start}Animate this vertical realistic live-action scene with real humans: {description}.{act} "
            "Show clear continuous full-body motion: the real people walk, run, turn, point, kick or jump, "
            "their arms, legs, heads and bodies move visibly, faces change expression and mouths move as if talking. "
            "The camera moves slightly. Keep the same people, faces, clothes, realistic photo style, "
            "colours and setting as the picture. Photorealistic real humans only. "
            "No Roblox, no blocky bodies, no cartoon, no text, no captions, no watermark, no still image."
        )
    return (
        f"{start}Animate this vertical Roblox 3D animated story scene: {description}.{act} "
        "Show clear continuous full-body motion in raw Roblox gameplay style: the classic blocky Roblox avatars walk, run, turn, reach, wave or jump, "
        "their arms, legs, heads and bodies move visibly, faces change expression and mouths move as if talking. "
        "Fog, lights and background move and the camera moves slightly. "
        "Keep the same classic blocky Roblox avatars, raw Roblox game screenshot look, colours and setting as the picture. "
        "No text, no captions, no watermark, no still image."
    )


def agnes_animate(image_path, prompt, out_mp4, seconds, free_cfg):
    """Turn one picture into a moving clip with the free Agnes video model.
    Saves the MP4 to out_mp4. Raises ChannelError on failure."""
    key = agnes_api_key()
    if not key:
        raise channel.ChannelError("AGNES_API_KEY is not set in .env")
    model = str(free_cfg.get("agnes_video_model") or AGNES_DEFAULT_VIDEO_MODEL)
    seconds = max(4, min(12, int(seconds)))
    raw = Path(image_path).read_bytes()
    mime = "image/png" if raw[:8] == b"\x89PNG\r\n\x1a\n" else "image/jpeg"
    data_uri = f"data:{mime};base64," + base64.b64encode(raw).decode("ascii")
    public_url = [""]

    def frame_ref(use_public):
        if not use_public:
            return data_uri
        if not public_url[0]:
            public_url[0] = _upload_public_image(image_path)
        if not public_url[0]:
            raise channel.ChannelError("could not upload the picture to a free public host")
        return public_url[0]

    attempts = [("keyframe", False)]
    video_id = ""
    mode_used = attempts[0][0]
    last = "no response"
    create_url = f"{AGNES_BASE}/v1/videos"
    create_timeout = float(free_cfg.get("video_create_timeout_seconds", 600) or 600)
    create_deadline = time.time() + create_timeout
    gap = float(free_cfg.get("video_create_gap_seconds", 62) or 0)
    variant = 0
    while not video_id and variant < len(attempts):
        mode, use_public = attempts[variant]
        try:
            ref = frame_ref(use_public)
        except channel.ChannelError as e:
            last = str(e)
            variant += 1
            continue
        payload = {
            "model": model, "prompt": prompt, "mode": mode,
            "first_frame": ref, "seconds": str(seconds),
            "size": "720P", "n": 1,
        }
        # keyframe mode follows the input picture, so it must not send aspect_ratio
        if mode != "keyframe":
            payload["aspect_ratio"] = "9:16"
        retry_wait = 25
        while True:
            # the free video model allows about 1 new task a minute
            wait_left = gap - (time.time() - _agnes_last_create[0])
            if _agnes_last_create[0] and wait_left > 0:
                time.sleep(wait_left)
            _agnes_last_create[0] = time.time()
            status, data = _agnes_call("POST", create_url, key, payload, timeout=120)
            code = str(data.get("code") or "") if isinstance(data, dict) else ""
            if status in (200, 201) and isinstance(data, dict):
                video_id = str(data.get("video_id") or data.get("id") or data.get("task_id") or "")
                if video_id:
                    mode_used = mode
                    break
                last = f"no video id in reply: {str(data)[:160]}"
                channel.log(f"Agnes video attempt ({mode}, public image={use_public}) failed: {last}")
                variant += 1
                break
            if status in (429, 502, 503, 504) or code == "video_queue_full":
                last = f"HTTP {status} {code or 'busy'}".strip()
                if time.time() + retry_wait > create_deadline:
                    variant = len(attempts)
                    break
                channel.log(f"Agnes video is busy ({last}). Waiting {retry_wait}s, then retry...")
                time.sleep(retry_wait)
                retry_wait = min(90, int(retry_wait * 1.5))
                continue
            last = f"HTTP {status} ({mode}, public image={use_public}): {str(data)[:200]}"
            channel.log(f"Agnes video attempt failed: {last}")
            variant += 1
            break
    if not video_id:
        raise channel.ChannelError(f"Agnes video task failed: {last}")
    channel.log(f"Agnes video task {video_id} created ({mode_used}); waiting for the clip...")

    poll_url = (f"{AGNES_BASE}/agnesapi?video_id={urllib.parse.quote(video_id)}"
                f"&model_name={urllib.parse.quote(model)}")
    timeout = float(free_cfg.get("video_timeout_seconds", 900) or 900)
    poll = max(1.0, float(free_cfg.get("video_poll_seconds", 3) or 3))
    deadline = time.time() + timeout
    while time.time() < deadline:
        status, data = _agnes_call("GET", poll_url, key, timeout=60)
        if status == 200 and isinstance(data, dict):
            state = str(data.get("status") or "").lower()
            if state == "completed":
                url = data.get("url") or ""
                if not url:
                    raise channel.ChannelError("Agnes video completed but gave no url")
                url = require_trusted_url(url, "Agnes video", ("agnes-ai.com",))
                req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
                try:
                    with urllib.request.urlopen(req, timeout=300) as r, open(out_mp4, "wb") as f:
                        shutil.copyfileobj(r, f, 1024 * 1024)
                except (urllib.error.URLError, OSError, TimeoutError) as e:
                    raise channel.ChannelError(f"Could not download animated clip: {e}")
                if not out_mp4.exists() or out_mp4.stat().st_size < 1000:
                    raise channel.ChannelError("Animated clip download was empty")
                return
            if state in ("failed", "error", "cancelled"):
                raise channel.ChannelError(f"Agnes video failed: {data.get('error') or data}")
        elif status in (400, 401, 403, 404):
            raise channel.ChannelError(f"Agnes video status error (HTTP {status}): {str(data)[:160]}")
        time.sleep(poll)
    raise channel.ChannelError("Agnes video timed out")


ZHIPU_BASE = "https://open.bigmodel.cn/api/paas/v4"
MAGICHOUR_BASE = "https://api.magichour.ai"


def zhipu_api_key():
    _load_dotenv()
    return (os.environ.get("ZHIPU_API_KEY") or "").strip()


def magichour_api_key():
    _load_dotenv()
    return (os.environ.get("MAGICHOUR_API_KEY") or os.environ.get("MAGIC_HOUR_API_KEY") or "").strip()


def _video_api_call(method, url, key, service, payload=None, timeout=120):
    headers = {"Authorization": f"Bearer {key}", "User-Agent": USER_AGENT}
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read()
        try:
            return resp.status, json.loads(body.decode("utf-8", "replace"))
        except ValueError:
            return resp.status, {"detail": body[:300].decode("utf-8", "replace")}
    except urllib.error.HTTPError as e:
        try:
            body = e.read()
        except Exception:
            body = b""
        try:
            return e.code, json.loads(body.decode("utf-8", "replace"))
        except ValueError:
            return e.code, {"detail": body[:300].decode("utf-8", "replace")}
    except (urllib.error.URLError, OSError, TimeoutError) as e:
        raise channel.ChannelError(f"{service} network error: {e}")


def _download_clip(url, out_mp4, service, headers=None, timeout=300):
    url = require_trusted_url(url, service)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r, open(out_mp4, "wb") as f:
            shutil.copyfileobj(r, f, 1024 * 1024)
    except (urllib.error.URLError, OSError, TimeoutError) as e:
        raise channel.ChannelError(f"Could not download {service} clip: {e}")
    if not Path(out_mp4).exists() or Path(out_mp4).stat().st_size < 1000:
        raise channel.ChannelError(f"{service} clip download was empty")


def zhipu_animate(image_path, prompt, out_mp4, seconds, free_cfg):
    """Disabled for safety: this provider needs an unsafe public file host."""
    raise channel.ChannelError("Zhipu video is disabled for safety; only approved safe providers are used.")


def _zhipu_animate_disabled(image_path, prompt, out_mp4, seconds, free_cfg):
    key = zhipu_api_key()
    if not key:
        raise channel.ChannelError("ZHIPU_API_KEY is not set in .env")
    model = str(free_cfg.get("zhipu_video_model") or "cogvideox-flash")
    image_url = _upload_public_image(image_path)
    if not image_url:
        raise channel.ChannelError("could not upload the picture to a free public host")
    payload = {
        "model": model,
        "prompt": prompt[:512],
        "image_url": image_url,
        "size": str(free_cfg.get("zhipu_size") or "1080x1920"),
        "quality": "speed",
        "duration": 5,
        "fps": 30,
        "with_audio": False,
    }
    status, data = _video_api_call(
        "POST", f"{ZHIPU_BASE}/videos/generations", key, "Zhipu video", payload, timeout=120,
    )
    if status not in (200, 201) or not isinstance(data, dict):
        raise channel.ChannelError(f"Zhipu video start failed (HTTP {status}): {str(data)[:200]}")
    task_id = str(data.get("id") or data.get("task_id") or data.get("request_id") or "")
    if not task_id:
        raise channel.ChannelError(f"Zhipu video gave no task id: {str(data)[:160]}")
    channel.log(f"Zhipu video task {task_id} created; waiting for the clip...")
    timeout = float(free_cfg.get("video_timeout_seconds", 600) or 600)
    poll = max(2.0, float(free_cfg.get("video_poll_seconds", 3) or 3))
    deadline = time.time() + timeout
    poll_url = f"{ZHIPU_BASE}/async-result/{urllib.parse.quote(task_id)}"
    while time.time() < deadline:
        status, data = _video_api_call("GET", poll_url, key, "Zhipu video", timeout=60)
        if status == 200 and isinstance(data, dict):
            state = str(data.get("task_status") or data.get("status") or "").lower()
            if state in ("success", "succeeded", "completed", "complete"):
                results = data.get("video_result") or data.get("data") or []
                first = results[0] if isinstance(results, list) and results and isinstance(results[0], dict) else {}
                url = first.get("url") or first.get("video_url") or data.get("url") or ""
                if not url:
                    raise channel.ChannelError("Zhipu video completed but gave no url")
                _download_clip(url, out_mp4, "Zhipu video")
                return
            if state in ("fail", "failed", "error"):
                raise channel.ChannelError(f"Zhipu video failed: {str(data.get('error') or data)[:200]}")
        elif status in (400, 401, 403, 404):
            raise channel.ChannelError(f"Zhipu video status error (HTTP {status}): {str(data)[:160]}")
        time.sleep(poll)
    raise channel.ChannelError("Zhipu video timed out")


def magichour_animate(image_path, prompt, out_mp4, seconds, free_cfg):
    """Disabled for safety: this provider needs an unsafe public file host."""
    raise channel.ChannelError("Magic Hour video is disabled for safety; only approved safe providers are used.")


def _magichour_animate_disabled(image_path, prompt, out_mp4, seconds, free_cfg):
    key = magichour_api_key()
    if not key:
        raise channel.ChannelError("MAGICHOUR_API_KEY is not set in .env")
    image_url = _upload_public_image(image_path)
    if not image_url:
        raise channel.ChannelError("could not upload the picture to a free public host")
    payload = {
        "name": "Master_YT scene",
        "end_seconds": 5,
        "model": str(free_cfg.get("magichour_video_model") or "ltx-2.5"),
        "resolution": "480p",
        "audio": False,
        "style": {"prompt": prompt[:1500]},
        "assets": {"image_file_path": image_url},
    }
    status, data = _video_api_call(
        "POST", f"{MAGICHOUR_BASE}/v1/image-to-video", key, "Magic Hour video", payload, timeout=120,
    )
    if status not in (200, 201, 202) or not isinstance(data, dict):
        raise channel.ChannelError(f"Magic Hour start failed (HTTP {status}): {str(data)[:200]}")
    project_id = str(data.get("id") or "")
    if not project_id:
        raise channel.ChannelError(f"Magic Hour gave no project id: {str(data)[:160]}")
    channel.log(f"Magic Hour task {project_id} created ({data.get('credits_charged', '?')} free credits); waiting for the clip...")
    timeout = float(free_cfg.get("video_timeout_seconds", 900) or 900)
    poll = max(3.0, float(free_cfg.get("video_poll_seconds", 5) or 5))
    deadline = time.time() + timeout
    poll_url = f"{MAGICHOUR_BASE}/v1/video-projects/{urllib.parse.quote(project_id)}"
    while time.time() < deadline:
        status, data = _video_api_call("GET", poll_url, key, "Magic Hour video", timeout=60)
        if status == 200 and isinstance(data, dict):
            state = str(data.get("status") or "").lower()
            if state == "complete":
                downloads = data.get("downloads") or []
                first = downloads[0] if downloads and isinstance(downloads[0], dict) else {}
                url = first.get("url") or ""
                if not url:
                    raise channel.ChannelError("Magic Hour completed but gave no download url")
                _download_clip(url, out_mp4, "Magic Hour video")
                return
            if state in ("error", "canceled"):
                err = data.get("error") or {}
                detail = err.get("message") if isinstance(err, dict) else str(err)
                raise channel.ChannelError(f"Magic Hour video failed: {detail or data.get('status')}")
        elif status in (400, 401, 403, 404, 402):
            raise channel.ChannelError(f"Magic Hour video status error (HTTP {status}): {str(data)[:160]}")
        time.sleep(poll)
    raise channel.ChannelError("Magic Hour video timed out")


WAN_PUBLIC_SPACE = ""

# Disabled for safety. Only approved API providers are used, never unknown public demos.
PUBLIC_VIDEO_SPACES = ()
WAN_NEGATIVE_PROMPT = "blurry, static, frozen, still image, text, captions, subtitles, watermark, low quality, deformed"

_HF_TOKEN_CHECK = {"key": None, "result": None}
_HF_TOKEN_LOCK = threading.Lock()
_PUBLIC_SITE_CHECK = {}
_PUBLIC_SITE_LOCK = threading.Lock()
_PUBLIC_SITE_TTL_SECONDS = 600


def hf_token(free_cfg=None):
    """Read the free Hugging Face token from the environment, .env or settings."""
    _load_dotenv()
    token = (os.environ.get("HF_TOKEN") or "").strip()
    if not token and isinstance(free_cfg, dict):
        token = str(free_cfg.get("hf_token") or "").strip()
    return token


def check_hf_token(free_cfg=None, log=None, timeout=10.0):
    """Test the Hugging Face token once and log whether it is valid and free/paid."""
    token = hf_token(free_cfg)
    with _HF_TOKEN_LOCK:
        if _HF_TOKEN_CHECK["key"] == token and _HF_TOKEN_CHECK["result"] is not None:
            return _HF_TOKEN_CHECK["result"]
        def say(msg):
            if log:
                log(msg)
        if not token:
            result = {"ok": False, "reason": "HF_TOKEN is not set"}
            say("Hugging Face token check: HF_TOKEN is not set. Public video sites will use anonymous quota, which is small and often full.")
        else:
            req = urllib.request.Request(
                "https://huggingface.co/api/whoami-v2",
                headers={"Authorization": f"Bearer {token}", "User-Agent": USER_AGENT},
            )
            try:
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    data = json.loads(r.read().decode("utf-8", "replace"))
                name = data.get("name") or data.get("fullname") or "unknown"
                if data.get("isPro"):
                    plan = "pro"
                elif data.get("canPay"):
                    plan = "paid"
                elif data.get("plan"):
                    plan = str(data.get("plan"))
                else:
                    plan = "free"
                auth = data.get("auth") if isinstance(data.get("auth"), dict) else {}
                access = auth.get("accessToken") if isinstance(auth.get("accessToken"), dict) else {}
                role = str(access.get("role") or "")
                result = {"ok": True, "name": name, "plan": plan, "role": role}
                say(f"Hugging Face token check: OK for {name} (plan: {plan}" + (f", token role: {role}" if role else "") + ").")
            except urllib.error.HTTPError as e:
                if e.code == 401:
                    reason = "invalid or expired token (HTTP 401)"
                elif e.code == 403:
                    reason = "token has no read access (HTTP 403)"
                else:
                    reason = f"token check failed (HTTP {e.code})"
                result = {"ok": False, "reason": reason}
                say(f"Hugging Face token check: FAILED - {reason}. Public video sites will use anonymous quota.")
            except (urllib.error.URLError, OSError, TimeoutError, ValueError) as e:
                reason = f"network error: {str(e)[:80]}"
                result = {"ok": False, "reason": reason}
                say(f"Hugging Face token check: FAILED - {reason}. Public video sites will use anonymous quota.")
        _HF_TOKEN_CHECK["key"] = token
        _HF_TOKEN_CHECK["result"] = result
        return result


def hf_auth(free_cfg=None, log=None):
    """Send the HF token only when the token test passed."""
    token = hf_token(free_cfg)
    if not token:
        return {}
    if not check_hf_token(free_cfg, log).get("ok"):
        return {}
    return {"Authorization": f"Bearer {token}"}


def _set_public_site_status(space, ok, reason="", ttl=None):
    name = str(space or "").strip()
    if not name:
        return
    with _PUBLIC_SITE_LOCK:
        _PUBLIC_SITE_CHECK[name] = {
            "ok": bool(ok), "reason": str(reason or "")[:140],
            "time": time.time(), "ttl": _PUBLIC_SITE_TTL_SECONDS if ttl is None else ttl,
        }


def _public_site_cached(space):
    name = str(space or "").strip()
    with _PUBLIC_SITE_LOCK:
        row = _PUBLIC_SITE_CHECK.get(name)
        if row and time.time() - row.get("time", 0) < row.get("ttl", 0):
            return dict(row)
    return None


def _public_site_is_down(space):
    row = _public_site_cached(space)
    return bool(row and not row.get("ok"))


def _probe_public_space(space, auth, timeout=10.0):
    """Check one free video site before using it: running state, API info, endpoint."""
    name = str(space or "").strip()
    if not name:
        return False, "empty site name"
    if "/" in name and not name.startswith("http"):
        try:
            meta_req = urllib.request.Request(
                "https://huggingface.co/api/spaces/" + name,
                headers={"User-Agent": USER_AGENT, **auth},
            )
            with urllib.request.urlopen(meta_req, timeout=min(8.0, timeout)) as r:
                meta = json.loads(r.read().decode("utf-8", "replace"))
            stage = str(((meta or {}).get("runtime") or {}).get("stage") or "").upper()
            if stage and stage != "RUNNING":
                return False, f"space is {stage.lower()}"
        except Exception:
            pass
    host = _space_host(name)
    req = urllib.request.Request(host + "/gradio_api/info", headers={"User-Agent": USER_AGENT, **auth})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            info = json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        if e.code in (401, 403) and not auth:
            return False, f"HTTP {e.code} (needs a signed-in token)"
        return False, f"HTTP {e.code}"
    except (urllib.error.URLError, OSError, TimeoutError, ValueError) as e:
        return False, f"offline: {str(e)[:80]}"
    endpoint, _ep = _pick_space_endpoint(info or {})
    if not endpoint:
        return False, "no image-to-video endpoint"
    return True, endpoint


def check_public_sites(spaces, free_cfg=None, log=None, timeout=10.0, use_cache=True):
    """Public video sites are disabled for safety; use approved API providers only."""
    if log:
        log("Safety mode: public video sites are disabled; using approved API providers only.")
    return []


def _check_public_sites_disabled(spaces, free_cfg=None, log=None, timeout=10.0, use_cache=True):
    names = []
    for space in spaces or []:
        name = str(space or "").strip()
        if name and name not in names:
            names.append(name)
    if not names:
        return []
    check_hf_token(free_cfg, log)
    auth = hf_auth(free_cfg, log)
    results = {}
    to_probe = []
    for name in names:
        row = _public_site_cached(name) if use_cache else None
        if row is not None:
            results[name] = (row["ok"], row["reason"])
        else:
            to_probe.append(name)
    if to_probe:
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, len(to_probe))) as pool:
            futs = {pool.submit(_probe_public_space, name, auth, timeout): name for name in to_probe}
            for fut in concurrent.futures.as_completed(futs):
                name = futs[fut]
                try:
                    ok, reason = fut.result()
                except Exception as e:
                    ok, reason = False, str(e)[:100]
                results[name] = (ok, reason)
                if use_cache:
                    _set_public_site_status(name, ok, reason)
    working = [name for name in names if results.get(name, (False, ""))[0]]
    bad = [f"{name}: {results[name][1]}" for name in names if not results.get(name, (False, ""))[0]]
    if log:
        if working:
            msg = "Public video site check OK: " + ", ".join(working) + "."
            if bad:
                msg += " Not ready: " + "; ".join(bad) + "."
            log(msg)
        else:
            log("Public video site check: no site is ready" + (" (" + "; ".join(bad) + ")" if bad else "") + ".")
    return working


def _space_host(space):
    s = str(space or "").strip().rstrip("/")
    if s.startswith("http"):
        return s
    name = s.lower().replace("_", "-").replace(".", "-").replace("/", "-")
    return f"https://{name}.hf.space"


def _pick_space_endpoint(info):
    endpoints = info.get("named_endpoints") or {}
    for name in ("/generate_video", "/image_to_video", "/generate", "/video"):
        ep = endpoints.get(name)
        if not isinstance(ep, dict):
            continue
        names = [str(p.get("parameter_name") or "").lower() for p in (ep.get("parameters") or [])]
        has_image = any(n in ("input_image", "image", "image_input", "image_b64", "ref_img") for n in names)
        if name == "/video" and has_image:
            return name, ep
        has_prompt = any(n == "prompt" for n in names)
        if has_image and has_prompt:
            return name, ep
    return None, None


def _build_space_payload(ep, image_path, remote_path, prompt, seconds, seed):
    payload = []
    for p in ep.get("parameters") or []:
        name = str(p.get("parameter_name") or "").lower()
        typ = p.get("type") or {}
        tname = typ.get("type") if isinstance(typ, dict) else str(typ)
        is_file = isinstance(typ, dict) and typ.get("title") == "ImageData"
        if name in ("input_image", "image", "image_input", "ref_img") and (is_file or tname == "object"):
            payload.append({"path": remote_path, "meta": {"_type": "gradio.FileData"}})
        elif name == "image_b64":
            raw = Path(image_path).read_bytes()
            payload.append("data:image/jpeg;base64," + base64.b64encode(raw).decode("ascii"))
        elif name in ("last_image", "end_image", "image_2", "video_input", "video_path", "last_frame"):
            payload.append(None)
        elif name == "prompt":
            payload.append(prompt)
        elif name == "negative_prompt":
            payload.append(str(WAN_NEGATIVE_PROMPT))
        elif name in ("steps", "num_inference_steps"):
            payload.append(4)
        elif name in ("duration_seconds", "duration_ui"):
            payload.append(float(min(5.0, max(2.0, float(seconds)))))
        elif name in ("guidance_scale", "guidance_scale_2", "ui_guidance_scale"):
            payload.append(1.0)
        elif name in ("seed", "seed_value", "seed_ui"):
            payload.append(int(seed))
        elif name == "randomize_seed":
            payload.append(False)
        elif name == "width":
            payload.append(480)
        elif name == "height":
            payload.append(832)
        elif name == "width_ui":
            payload.append(480)
        elif name == "height_ui":
            payload.append(832)
        elif name in ("num_frames", "ui_frames_to_use"):
            payload.append(33)
        elif name == "motion_bucket_id":
            payload.append(127)
        elif name == "fps_id":
            payload.append(6)
        elif name == "video_strength":
            payload.append(1.0)
        elif name in ("scale_status", "rife_status", "safe_mode", "video_component"):
            payload.append(False)
        elif name == "quality":
            payload.append(6)
        elif name == "scheduler":
            payload.append("euler")
        elif name == "flow_shift":
            payload.append(5.0)
        elif name == "frame_multiplier":
            payload.append("1")
        elif name == "mode":
            payload.append("Image to Video")
        else:
            payload.append(p.get("default"))
    return payload


def _find_video_result(obj, host):
    if isinstance(obj, dict):
        url = obj.get("url") or obj.get("path")
        if isinstance(url, str) and any(ext in url.lower() for ext in (".mp4", ".webm", ".mov", ".gif")):
            if url.startswith("/"):
                url = host + url
            elif not url.startswith("http"):
                url = host + "/gradio_api/file=" + url
            return url
    if isinstance(obj, list):
        for item in obj:
            found = _find_video_result(item, host)
            if found:
                return found
    if isinstance(obj, dict):
        for value in obj.values():
            found = _find_video_result(value, host)
            if found:
                return found
    return ""


def _animate_on_space(host, image_path, prompt, out_mp4, seconds, free_cfg, auth, deadline):
    timeout = max(15.0, min(60.0, deadline - time.time()))
    req = urllib.request.Request(host + "/gradio_api/info", headers={"User-Agent": USER_AGENT, **auth})
    with urllib.request.urlopen(req, timeout=min(15, timeout)) as r:
        info = json.loads(r.read().decode("utf-8", "replace"))
    endpoint, ep = _pick_space_endpoint(info)
    if not endpoint:
        raise channel.ChannelError("no image-to-video endpoint")
    upload_cmd = ["curl", "-sS", "--max-time", "40"]
    if auth.get("Authorization"):
        upload_cmd += ["-H", f"Authorization: {auth['Authorization']}"]
    upload_cmd += ["-F", f"files=@{image_path}", host + "/gradio_api/upload"]
    up = subprocess.run(upload_cmd, capture_output=True, text=True, timeout=60)
    try:
        remote_path = json.loads((up.stdout or "").strip())[0]
    except Exception:
        detail = (up.stderr or up.stdout or "no reply")[:130]
        raise channel.ChannelError(f"upload failed: {detail}")
    seed = 1000 + int(time.time()) % 900000
    payload = _build_space_payload(ep, image_path, remote_path, prompt, seconds, seed)
    call_req = urllib.request.Request(
        host + f"/gradio_api/call{endpoint}",
        data=json.dumps({"data": payload}).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": USER_AGENT, **auth},
        method="POST",
    )
    try:
        with urllib.request.urlopen(call_req, timeout=min(30, max(8.0, deadline - time.time()))) as r:
            event_id = json.loads(r.read().decode("utf-8", "replace")).get("event_id")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:140]
        raise channel.ChannelError(f"start HTTP {e.code}: {body}")
    if not event_id:
        raise channel.ChannelError("no task id")
    wait = max(8.0, min(timeout, deadline - time.time()))
    poll_req = urllib.request.Request(
        host + f"/gradio_api/call{endpoint}/{urllib.parse.quote(str(event_id))}",
        headers={"User-Agent": USER_AGENT, **auth},
    )
    try:
        with urllib.request.urlopen(poll_req, timeout=wait) as r:
            event = ""
            for raw in r:
                if time.time() > deadline:
                    raise channel.ChannelError("timed out")
                line = raw.decode("utf-8", "replace").strip()
                if not line:
                    continue
                if line.startswith("event:"):
                    event = line.split(":", 1)[1].strip()
                    continue
                if not line.startswith("data:"):
                    continue
                detail = line.split(":", 1)[1].strip()
                if event == "error":
                    raise channel.ChannelError(f"space error: {str(detail)[:140]}")
                if event == "complete":
                    try:
                        result = json.loads(detail)
                    except Exception:
                        raise channel.ChannelError("bad result from video site")
                    url = _find_video_result(result, host)
                    if not url:
                        raise channel.ChannelError("video site returned no clip")
                    dl = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **auth})
                    with urllib.request.urlopen(dl, timeout=min(120, max(20.0, deadline - time.time()))) as resp, open(out_mp4, "wb") as f:
                        shutil.copyfileobj(resp, f, 1024 * 1024)
                    if not Path(out_mp4).exists() or Path(out_mp4).stat().st_size < 1000:
                        raise channel.ChannelError("clip download was empty")
                    return
    except channel.ChannelError:
        raise
    except urllib.error.HTTPError as e:
        raise channel.ChannelError(f"poll HTTP {e.code}")
    except (urllib.error.URLError, OSError, TimeoutError, ValueError) as e:
        raise channel.ChannelError(f"poll failed: {str(e)[:120]}")
    raise channel.ChannelError("stream ended without a clip")


def public_animate(image_path, prompt, out_mp4, seconds, free_cfg):
    """Disabled for safety: unknown public video demos are never used."""
    raise channel.ChannelError("Public video sites are disabled for safety; only approved API providers are used.")


def _public_animate_disabled(image_path, prompt, out_mp4, seconds, free_cfg):
    auth = hf_auth(free_cfg)
    spaces = free_cfg.get("public_video_spaces") or list(PUBLIC_VIDEO_SPACES)
    if isinstance(spaces, str):
        spaces = [s.strip() for s in spaces.split(",") if s.strip()]
    first = free_cfg.get("public_video_url")
    if first and first not in spaces:
        spaces = [first] + list(spaces)
    total_timeout = float(free_cfg.get("public_video_timeout_seconds", 150) or 150)
    deadline = time.time() + total_timeout
    errors = []
    tried = 0
    for space in spaces:
        if time.time() >= deadline:
            break
        if _public_site_is_down(space):
            errors.append(f"{space}: skipped (recent failure)")
            continue
        host = _space_host(space)
        tried += 1
        try:
            _animate_on_space(host, image_path, prompt, out_mp4, seconds, free_cfg, auth, deadline)
            _set_public_site_status(space, True, "clip made")
            channel.log(f"Public video clip made by {space}")
            return
        except Exception as e:
            msg = str(e)[:110]
            _set_public_site_status(space, False, msg)
            errors.append(f"{space}: {msg}")
            channel.log(f"Public video site {space} failed ({msg}); trying the next one.")
    if not tried and errors:
        raise channel.ChannelError("all public video sites are marked down: " + " | ".join(errors[:3]))
    raise channel.ChannelError("all public video sites failed: " + " | ".join(errors[:3]))


# --------------------------------------------------------------------------
# Narration script and voice
# --------------------------------------------------------------------------

def narration_text(style, idea):
    ctx = {"idea": idea, "Idea": idea[:1].upper() + idea[1:]}
    lines = []
    for template in style.get("narration", []):
        try:
            lines.append(template.format(**ctx))
        except (KeyError, ValueError, IndexError) as e:
            raise channel.ChannelError(f"custom_style narration has a bad placeholder: {e}")
    if not lines:
        raise channel.ChannelError("This style has no narration lines.")
    return lines


_NARRATION_CONTRACTIONS = (
    (r"\bI will not\b", "I won't"),
    (r"\bI have not\b", "I haven't"),
    (r"\bI would not\b", "I wouldn't"),
    (r"\bI am\b", "I'm"),
    (r"\bI will\b", "I'll"),
    (r"\bI have\b", "I've"),
    (r"\bI would\b", "I'd"),
    (r"\byou are\b", "you're"),
    (r"\bwe are\b", "we're"),
    (r"\bthey are\b", "they're"),
    (r"\bit is\b", "it's"),
    (r"\bthat is\b", "that's"),
    (r"\bthere is\b", "there's"),
    (r"\bwhat is\b", "what's"),
    (r"\bwho is\b", "who's"),
    (r"\bdo not\b", "don't"),
    (r"\bdoes not\b", "doesn't"),
    (r"\bdid not\b", "didn't"),
    (r"\bis not\b", "isn't"),
    (r"\bare not\b", "aren't"),
    (r"\bwas not\b", "wasn't"),
    (r"\bwere not\b", "weren't"),
    (r"\bcan not\b", "can't"),
    (r"\bcannot\b", "can't"),
    (r"\bcould not\b", "couldn't"),
    (r"\bwould not\b", "wouldn't"),
    (r"\bshould not\b", "shouldn't"),
    (r"\bhave not\b", "haven't"),
    (r"\bhas not\b", "hasn't"),
    (r"\bwill not\b", "won't"),
    (r"\blet us\b", "let's"),
)


def humanize_narration(text):
    """Use natural spoken contractions so the narrator sounds less robotic."""
    out = str(text or "")
    for pattern, replacement in _NARRATION_CONTRACTIONS:
        def _swap(match, repl=replacement):
            s = repl
            if match.group(0)[:1].isupper():
                s = s[:1].upper() + s[1:]
            return s
        out = re.sub(pattern, _swap, out, flags=re.I)
    return " ".join(out.split())


def shift_edge_rate(rate_str, delta_pct):
    """Shift an edge-tts rate string like '+16%' by delta percent."""
    text = str(rate_str or "+0%").strip()
    m = re.match(r"^([+-]?\d+)\s*%?", text)
    pct = int(m.group(1)) if m else 0
    new_pct = max(-30, min(50, pct + int(round(delta_pct))))
    return f"{new_pct:+d}%"


def _humanize_story(story):
    out = []
    for scene in story:
        item = dict(scene)
        if not item.get("voice"):
            item["line"] = humanize_narration(item.get("line"))
        out.append(item)
    return out


def build_story(style, idea, variant=0):
    """Build the scene list for a style that has a 7-scene story template.
    When the style has several templates (style["stories"]), `variant` picks one.
    Returns a list of {"image", "line", "move"} dicts, or None if the style has no story."""
    builder = style.get("story_builder")
    if callable(builder):
        built = builder(style, idea, variant)
        if built:
            return _humanize_story(built)
    stories = style.get("stories")
    story = style.get("story")
    if isinstance(stories, list) and stories:
        try:
            story = stories[int(variant) % len(stories)]
        except (TypeError, ValueError, IndexError):
            story = stories[0]
    if not story:
        return None
    ctx = {"idea": idea, "Idea": idea[:1].upper() + idea[1:]}
    out = []
    for i, scene in enumerate(story):
        try:
            image = str(scene["image"]).format(**ctx)
            line = str(scene["line"]).format(**ctx)
            move = str(scene.get("move") or "").format(**ctx)
        except (KeyError, ValueError, IndexError) as e:
            raise channel.ChannelError(f"custom_style story scene {i + 1} has a bad placeholder: {e}")
        out.append({"image": image, "line": line, "move": move, "voice": scene.get("voice")})
    return _humanize_story(out)


def planned_script(cfg, style, idea):
    """Script for dry runs (no network). Returns (lines, note)."""
    story = build_story(style, idea)
    if story:
        return [s["line"] for s in story], f"{len(story)}-scene story"
    if cfg["free"].get("use_ai_script", True) and style.get("script_prompt"):
        return narration_text(style, idea), "built-in sample; a real run asks the free AI text service first"
    return narration_text(style, idea), "built-in"


def make_script(cfg, style, idea):
    """Try the free AI text service first, then fall back to built-in lines."""
    fallback = narration_text(style, idea)
    free_cfg = cfg["free"]
    if not free_cfg.get("use_ai_script", True) or not style.get("script_prompt"):
        return fallback
    try:
        prompt = style["script_prompt"].format(idea=idea, Idea=idea[:1].upper() + idea[1:])
    except (KeyError, ValueError, IndexError) as e:
        raise channel.ChannelError(f"custom_style script_prompt has a bad placeholder: {e}")
    try:
        text = fetch_script(prompt)
    except channel.ChannelError as e:
        channel.log(f"AI script failed ({e}); using the built-in script.")
        return fallback
    lines = parse_script(text)
    if not lines:
        channel.log("AI script was not usable; using the built-in script.")
        return fallback
    return [l.replace("<", "").replace(">", "") for l in lines]


def is_edge_voice(voice):
    """True for free Microsoft Edge online voices like en-US-GuyNeural."""
    return "-" in voice and voice.endswith("Neural")


def edge_voice(text, out_wav, voice, rate_str, pitch_str, ffmpeg):
    """Free online voice from edge-tts (no key, works on Mac and Linux)."""
    if str(VENDOR_DIR) not in sys.path:
        sys.path.insert(0, str(VENDOR_DIR))
    try:
        import asyncio
        import edge_tts
    except ImportError:
        raise channel.ChannelError("edge-tts is not installed in .vendor")
    mp3 = Path(str(out_wav) + ".mp3")

    async def run():
        comm = edge_tts.Communicate(text, voice, rate=rate_str, pitch=pitch_str)
        await comm.save(str(mp3))

    last_error = None
    for attempt in range(3):
        try:
            asyncio.run(run())
            if mp3.exists() and mp3.stat().st_size >= 500:
                break
            last_error = "edge-tts returned an empty file"
        except Exception as e:
            last_error = f"edge-tts failed: {e}"
        try:
            mp3.unlink()
        except OSError:
            pass
        if attempt < 2:
            time.sleep(1.5 * (attempt + 1))
    else:
        raise channel.ChannelError(str(last_error))
    if not mp3.exists() or mp3.stat().st_size < 500:
        raise channel.ChannelError(str(last_error))
    proc = subprocess.run(
        [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(mp3),
         "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le", str(out_wav)],
        capture_output=True, text=True,
    )
    try:
        mp3.unlink()
    except OSError:
        pass
    if proc.returncode != 0 or not out_wav.exists() or out_wav.stat().st_size < 100:
        raise channel.ChannelError(f"edge-tts audio convert failed: {(proc.stderr or '')[:200]}")


def gtts_voice(text, out_wav, ffmpeg):
    """Backup free online voice for Linux cloud runs when edge-tts is busy."""
    if str(VENDOR_DIR) not in sys.path:
        sys.path.insert(0, str(VENDOR_DIR))
    try:
        from gtts import gTTS
    except ImportError:
        raise channel.ChannelError("gTTS is not installed in .vendor")
    mp3 = Path(str(out_wav) + ".gtts.mp3")
    try:
        gTTS(text=text, lang="en", slow=False).save(str(mp3))
    except Exception as e:
        try:
            mp3.unlink()
        except OSError:
            pass
        raise channel.ChannelError(f"gTTS failed: {e}")
    if not mp3.exists() or mp3.stat().st_size < 500:
        raise channel.ChannelError("gTTS returned an empty file")
    proc = subprocess.run(
        [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(mp3),
         "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le", str(out_wav)],
        capture_output=True, text=True,
    )
    try:
        mp3.unlink()
    except OSError:
        pass
    if proc.returncode != 0 or not out_wav.exists() or out_wav.stat().st_size < 100:
        raise channel.ChannelError(f"gTTS audio convert failed: {(proc.stderr or '')[:200]}")


def make_music_bed(duration, out_wav, mood="classical", sample_rate=44100, variant=0):
    """Write an original music bed (no copyright) as WAV.

    mood: horror (Roblox story), epic (football), news (trending), classical.
    variant changes key, tempo and melody so every video sounds different.
    """
    n = int(max(1.0, float(duration)) * sample_rate)
    v = int(variant or 0) % 6
    buf = array("f", [0.0]) * n
    two_pi = 2.0 * math.pi

    def add_note(freq, start, length, amp, decay=4.0, harmonics=((1, 1.0), (2, 0.3))):
        s = int(start * sample_rate)
        if s >= n or freq <= 0:
            return
        ln = min(int(length * sample_rate), n - s)
        attack = max(1, int(0.012 * sample_rate))
        for k in range(ln):
            t = k / sample_rate
            env = math.exp(-decay * t)
            if k < attack:
                env *= k / attack
            v = 0.0
            for mult, hamp in harmonics:
                v += hamp * math.sin(two_pi * freq * mult * t)
            buf[s + k] += amp * env * v

    def finish():
        peak = max((abs(x) for x in buf), default=1.0) or 1.0
        scale = 0.7 / peak
        pcm = array("h", (int(max(-1.0, min(1.0, x * scale)) * 32767) for x in buf))
        with wave.open(str(out_wav), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(sample_rate)
            w.writeframes(pcm.tobytes())

    if mood == "viral":
        # Upbeat modern pop/news bed with kick, claps, bass pulse and bright plucks.
        beat = (0.50, 0.47, 0.52, 0.45, 0.49, 0.48)[v]
        eighth = beat / 2.0
        bar_len = eighth * 8.0
        kinds = [
            (55.00, [110.00, 164.81, 220.00, 261.63, 329.63]),
            (43.65, [87.31, 130.81, 174.61, 220.00, 261.63]),
            (65.41, [130.81, 196.00, 261.63, 329.63, 392.00]),
            (49.00, [98.00, 146.83, 196.00, 246.94, 293.66]),
        ]
        trans = 2 ** ((v % 4) / 12.0)
        rot = v % len(kinds)
        chords = [(bass * trans, [x * trans for x in tones])
                  for bass, tones in (kinds[rot:] + kinds[:rot])]
        arp = ([1, 2, 3, 2, 4, 3, 2, 1], [1, 3, 2, 4, 3, 2, 4, 3], [2, 3, 4, 3, 2, 1, 2, 3])[v % 3]
        loop_len = bar_len * len(chords)
        loops = int(math.ceil((duration + 1.0) / loop_len))
        for loop in range(loops):
            t0 = loop * loop_len
            for bar, (bass, tones) in enumerate(chords):
                bs = t0 + bar * bar_len
                for k in range(4):
                    add_note(bass, bs + k * beat, beat * 0.42, 0.11, decay=7.0,
                             harmonics=((1, 1.0), (2, 0.25)))
                for tone in tones[1:4]:
                    add_note(tone, bs, bar_len, 0.038, decay=0.5,
                             harmonics=((1, 1.0), (2, 0.15)))
                for k in (0, 2):
                    add_note(48.0, bs + k * beat, 0.16, 0.28, decay=20.0,
                             harmonics=((1, 1.0), (2, 0.2)))
                for k in (1, 3):
                    add_note(190.0, bs + k * beat, 0.07, 0.05, decay=28.0,
                             harmonics=((1, 1.0), (2, 0.6), (3, 0.3)))
                for step, idx in enumerate(arp):
                    add_note(tones[idx] * 2.0, bs + step * eighth, eighth * 1.3,
                             0.085 if step % 2 == 0 else 0.055, decay=7.0,
                             harmonics=((1, 1.0), (2, 0.35), (3, 0.1)))
                for step in range(8):
                    add_note(2000.0 + 400.0 * (step % 2), bs + step * eighth, 0.025,
                             0.018 if step % 2 == 0 else 0.011, decay=45.0,
                             harmonics=((1, 1.0),))
        finish()
        return

    if mood == "playful":
        # Bouncy, light comedy bed for the Roblox "In this town" stories.
        beat = (0.40, 0.43, 0.38, 0.45, 0.41, 0.44)[v]
        eighth = beat / 2.0
        bar_len = eighth * 8.0
        base = [
            (65.41, [130.81, 164.81, 196.00, 261.63, 329.63]),
            (49.00, [98.00, 146.83, 196.00, 246.94, 293.66]),
            (55.00, [110.00, 164.81, 220.00, 261.63, 329.63]),
            (43.65, [87.31, 130.81, 174.61, 220.00, 261.63]),
        ]
        trans = 2 ** ((v % 4) / 12.0)
        rot = v % len(base)
        chords = [(bass * trans, [x * trans for x in tones])
                  for bass, tones in (base[rot:] + base[:rot])]
        arp = ([1, 2, 3, 4, 3, 2], [1, 3, 2, 4, 2, 3, 4, 2], [2, 1, 3, 2, 4, 3, 2, 1])[v % 3]
        eighth = beat / 2.0
        bar_len = eighth * 8.0
        loop_len = bar_len * len(chords)
        loops = int(math.ceil((duration + 1.0) / loop_len))
        for loop in range(loops):
            t0 = loop * loop_len
            for bar, (bass, tones) in enumerate(chords):
                bs = t0 + bar * bar_len
                add_note(bass, bs, beat * 0.85, 0.13, decay=4.5, harmonics=((1, 1.0), (2, 0.2)))
                add_note(bass, bs + beat * 2, beat * 0.7, 0.09, decay=5.5, harmonics=((1, 1.0),))
                for step, idx in enumerate(arp):
                    add_note(tones[idx], bs + step * eighth, eighth * 1.2,
                             0.075 if step % 2 == 0 else 0.05, decay=9.0,
                             harmonics=((1, 1.0), (2, 0.25)))
                for step in (1, 3, 5, 7):
                    add_note(1600.0, bs + step * eighth, 0.02, 0.012, decay=40.0, harmonics=((1, 1.0),))
        finish()
        return

    if mood == "horror":
        # Low drone, slow heartbeat and sparse eerie piano for the Roblox story.
        shift = 2 ** ((v - 1) / 12.0)
        root = 55.0 * shift
        for k in range(n):
            t = k / sample_rate
            lfo = 0.75 + 0.25 * math.sin(two_pi * (0.09 + 0.01 * v) * t)
            buf[k] += 0.16 * lfo * math.sin(two_pi * root * t)
            buf[k] += 0.05 * lfo * math.sin(two_pi * root * 1.5 * t)
        b = 0.0
        beat_step = (1.15, 1.03, 1.26, 1.09, 1.19, 1.01)[v]
        while b < duration:
            add_note(48.0 * shift, b, 0.22, 0.22, decay=16.0, harmonics=((1, 1.0), (2, 0.4)))
            add_note(44.0 * shift, b + 0.18, 0.18, 0.14, decay=18.0, harmonics=((1, 1.0),))
            b += beat_step
        eerie_base = [220.0, 261.63, 329.63, 196.0, 174.61, 220.0, 293.66, 261.63]
        rotor = v % len(eerie_base)
        eerie = [x * shift for x in eerie_base[rotor:] + eerie_base[:rotor]]
        t0 = 0.4
        i = 0
        step = (1.9, 1.7, 2.1, 1.8, 1.6, 2.0)[v]
        while t0 < duration:
            add_note(eerie[i % len(eerie)], t0, 2.4, 0.05, decay=1.1,
                     harmonics=((1, 1.0), (2, 0.25), (3, 0.1)))
            t0 += step
            i += 1
        add_note(880.0 * shift, duration * 0.55, 2.0, 0.012, decay=0.8, harmonics=((1, 1.0),))
        finish()
        return

    if mood in ("epic", "news"):
        if mood == "epic":
            # Fast, strong football pulse with kick hits and a bright lead.
            beat = (0.455, 0.48, 0.43, 0.50, 0.46, 0.47)[v]
            kinds = [
                (55.00, [110.00, 220.00, 261.63, 329.63, 440.00]),
                (43.65, [87.31, 174.61, 220.00, 261.63, 349.23]),
                (65.41, [130.81, 261.63, 329.63, 392.00, 523.25]),
                (49.00, [98.00, 196.00, 246.94, 293.66, 392.00]),
            ]
            arps = [[1, 2, 3, 4, 3, 2, 4, 2], [1, 3, 2, 4, 3, 4, 2, 3], [1, 2, 4, 3, 2, 4, 3, 2]]
            lead_amp, bass_amp, pad_amp, kick_amp = 0.085, 0.15, 0.03, 0.22
        else:
            # Clean modern news bed with soft pulses and light ticks.
            beat = (0.577, 0.55, 0.60, 0.53, 0.58, 0.56)[v]
            kinds = [
                (55.00, [110.00, 196.00, 261.63, 329.63, 392.00]),
                (49.00, [98.00, 174.61, 220.00, 293.66, 349.23]),
                (65.41, [130.81, 220.00, 261.63, 329.63, 440.00]),
                (43.65, [87.31, 164.81, 220.00, 261.63, 329.63]),
            ]
            arps = [[1, 2, 3, 4, 2, 3, 4, 3], [1, 3, 2, 4, 1, 3, 4, 2], [1, 2, 4, 2, 3, 4, 2, 3]]
            lead_amp, bass_amp, pad_amp, kick_amp = 0.045, 0.09, 0.028, 0.0
        trans = 2 ** (((v // 2) % 4) / 12.0)
        rot = v % len(kinds)
        chords = [(bass * trans, [x * trans for x in tones])
                  for bass, tones in (kinds[rot:] + kinds[:rot])]
        arp = arps[v % len(arps)]
        eighth = beat / 2.0
        bar_len = eighth * 8.0
        loop_len = bar_len * len(chords)
        loops = int(math.ceil((duration + 1.0) / loop_len))
        for loop in range(loops):
            t0 = loop * loop_len
            for bar, (bass, tones) in enumerate(chords):
                bar_start = t0 + bar * bar_len
                add_note(bass, bar_start, bar_len, bass_amp, decay=1.8,
                         harmonics=((1, 1.0), (2, 0.2)))
                for tone in tones[1:]:
                    add_note(tone, bar_start, bar_len * 1.05, pad_amp, decay=0.2,
                             harmonics=((1, 1.0),))
                for step, idx in enumerate(arp):
                    note_start = bar_start + step * eighth
                    accent = 1.0 if step in (0, 4) else 0.7
                    add_note(tones[idx], note_start, eighth * 2.2, lead_amp * accent, decay=4.2)
                if mood == "epic":
                    for k in range(int(bar_len / beat)):
                        add_note(46.0, bar_start + k * beat, 0.16, kick_amp, decay=18.0,
                                 harmonics=((1, 1.0), (2, 0.15)))
                else:
                    for step in range(8):
                        add_note(1200.0 + 300.0 * (step % 2), bar_start + step * eighth,
                                 0.03, 0.012, decay=35.0, harmonics=((1, 1.0),))
        finish()
        return

    beat = 0.62
    eighth = beat / 2.0
    bar_len = eighth * 8.0
    # chord = (bass frequency, [chord tones from low to high])
    base_chords = [
        (55.00, [110.00, 220.00, 261.63, 329.63, 440.00]),   # A minor
        (43.65, [87.31, 174.61, 220.00, 261.63, 349.23]),    # F major
        (65.41, [130.81, 261.63, 329.63, 392.00, 523.25]),   # C major
        (49.00, [98.00, 196.00, 246.94, 293.66, 392.00]),    # G major
    ]
    trans = 2 ** ((v % 4) / 12.0)
    rot = v % len(base_chords)
    chords = [(bass * trans, [x * trans for x in tones])
              for bass, tones in (base_chords[rot:] + base_chords[:rot])]
    arp = [1, 2, 3, 4, 3, 2, 4, 3]
    loop_len = bar_len * len(chords)
    loops = int(math.ceil((duration + 1.0) / loop_len))
    for loop in range(loops):
        t0 = loop * loop_len
        for bar, (bass, tones) in enumerate(chords):
            bar_start = t0 + bar * bar_len
            add_note(bass, bar_start, bar_len, 0.11, decay=1.6, harmonics=((1, 1.0),))
            for tone in tones[1:]:
                add_note(tone, bar_start, bar_len * 1.05, 0.022, decay=0.25, harmonics=((1, 1.0),))
            for step, idx in enumerate(arp):
                note_start = bar_start + step * eighth
                accent = 1.0 if step in (0, 4) else 0.72
                add_note(tones[idx], note_start, eighth * 2.4, 0.085 * accent, decay=4.6)
    finish()


def make_voice(voice, rate, text, out_wav):
    cmd = [
        "say", "-v", voice, "-r", str(rate),
        "--data-format=LEI16@44100", "-o", str(out_wav), text,
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True)
    except FileNotFoundError:
        raise channel.ChannelError(
            "The 'say' voice command was not found. The free engine needs a Mac."
        )
    if proc.returncode != 0 or not out_wav.exists() or out_wav.stat().st_size < 100:
        msg = (proc.stderr or proc.stdout or "").strip()
        raise channel.ChannelError(
            f"Voice generation failed ({msg or 'unknown error'}). "
            f"Check free.voice in settings.json; try Daniel, Samantha or Karen."
        )


def wav_duration(path):
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / float(w.getframerate())


def trim_voice_silence(ffmpeg, path, threshold="-45dB"):
    """Cut leading and trailing silence from one voice part, so speech starts fast."""
    path = Path(path)
    tmp = path.with_name(path.stem + ".trim.wav")
    af = (
        f"silenceremove=start_periods=1:start_duration=0.01:start_threshold={threshold}:detection=peak,"
        "areverse,"
        f"silenceremove=start_periods=1:start_duration=0.02:start_threshold={threshold}:detection=peak,"
        "areverse"
    )
    try:
        proc = subprocess.run(
            [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(path),
             "-af", af, "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le", str(tmp)],
            capture_output=True, text=True, timeout=60,
        )
        if proc.returncode == 0 and tmp.exists() and wav_duration(tmp) > 0.25:
            os.replace(tmp, path)
            return True
    except (OSError, subprocess.SubprocessError):
        pass
    try:
        tmp.unlink()
    except OSError:
        pass
    return False


def concat_wavs(parts, gaps, out_wav):
    """Join voice WAV files with silent pauses between them."""
    with wave.open(str(parts[0]), "rb") as w0:
        params = (w0.getnchannels(), w0.getsampwidth(), w0.getframerate())
    out = wave.open(str(out_wav), "wb")
    try:
        out.setnchannels(params[0])
        out.setsampwidth(params[1])
        out.setframerate(params[2])
        for idx, part in enumerate(parts):
            with wave.open(str(part), "rb") as w:
                if (w.getnchannels(), w.getsampwidth(), w.getframerate()) != params:
                    raise channel.ChannelError("Voice files have different formats.")
                out.writeframes(w.readframes(w.getnframes()))
            gap = gaps[idx] if idx < len(gaps) else 0.0
            if gap > 0:
                out.writeframes(b"\x00" * int(params[2] * gap) * params[0] * params[1])
    finally:
        out.close()


# --------------------------------------------------------------------------
# Render
# --------------------------------------------------------------------------

def media_duration(ffmpeg, path):
    """Length of a media file in seconds (0 when unknown)."""
    try:
        proc = subprocess.run(
            [ffmpeg, "-hide_banner", "-i", str(path)],
            capture_output=True, text=True,
        )
    except OSError:
        return 0.0
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr or "")
    if not m:
        return 0.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def render_video(ffmpeg, images, durations, audio_path, out_path, width, height, fps):
    """Join still pictures (with a slow zoom) and one voice track into an MP4."""
    entries = [("image", img) for img in images]
    render_mixed(ffmpeg, entries, durations, audio_path, out_path, width, height, fps)


def caption_font():
    """Path of a bold font for on-screen captions (macOS first, then Linux)."""
    for p in (
        "/System/Library/Fonts/Supplemental/Arial Black.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/Library/Fonts/Arial Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        if Path(p).exists():
            return p
    return ""


HOOK_LAYOUTS = (
    {"y": "h*0.15", "x": "(w-text_w)/2", "align": "C", "color": "0xFFE45C", "box": "box=1:boxcolor=black@0.45:boxborderw=20"},
    {"y": "(h-text_h)/2", "x": "60", "align": "L", "color": "white", "box": "box=1:boxcolor=black@0.60:boxborderw=24"},
    {"y": "h*0.70", "x": "w-text_w-60", "align": "R", "color": "0xFFE45C", "box": "box=1:boxcolor=black@0.52:boxborderw=20"},
    {"y": "h*0.10", "x": "(w-text_w)/2", "align": "C", "color": "white", "box": "box=1:boxcolor=black@0.40:boxborderw=18"},
)

VIDEO_LAYOUTS = (
    {"caption_y": "h-text_h-205", "caption_x": "(w-text_w)/2", "caption_align": "C", "caption_scale": 1.0,
     "caption_box": "box=1:boxcolor=black@0.42:boxborderw=18", "motion": 0},
    {"caption_y": "h*0.12", "caption_x": "55", "caption_align": "L", "caption_scale": 0.94,
     "caption_box": "box=1:boxcolor=black@0.50:boxborderw=18", "motion": 1},
    {"caption_y": "h*0.52-text_h/2", "caption_x": "(w-text_w)/2", "caption_align": "C", "caption_scale": 1.06,
     "caption_box": "box=1:boxcolor=black@0.55:boxborderw=22", "motion": 2},
    {"caption_y": "h-text_h-175", "caption_x": "w-text_w-55", "caption_align": "R", "caption_scale": 0.92,
     "caption_box": "box=1:boxcolor=black@0.46:boxborderw=16", "motion": 3},
    {"caption_y": "h*0.10", "caption_x": "(w-text_w)/2", "caption_align": "C", "caption_scale": 1.0,
     "caption_box": "box=1:boxcolor=black@0.52:boxborderw=18", "motion": 4},
    {"caption_y": "h*0.70", "caption_x": "55", "caption_align": "L", "caption_scale": 1.02,
     "caption_box": "box=1:boxcolor=black@0.55:boxborderw=18", "motion": 5},
    {"caption_y": "h*0.16", "caption_x": "w-text_w-55", "caption_align": "R", "caption_scale": 0.96,
     "caption_box": "box=1:boxcolor=black@0.50:boxborderw=18", "motion": 6},
)

THUMB_LAYOUTS = (
    {"y": "h-text_h-58", "x": "(w-text_w)/2", "align": "C", "color": "white",
     "box": "box=1:boxcolor=black@0.58:boxborderw=22", "size": 64,
     "grade": "eq=contrast=1.14:saturation=1.24:brightness=0.02"},
    {"y": "48", "x": "(w-text_w)/2", "align": "C", "color": "0xFFE45C",
     "box": "box=1:boxcolor=black@0.62:boxborderw=22", "size": 68,
     "grade": "eq=contrast=1.16:saturation=1.26:brightness=0.02"},
    {"y": "h-text_h-52", "x": "55", "align": "L", "color": "white",
     "box": "box=1:boxcolor=black@0.72:boxborderw=24", "size": 60,
     "grade": "eq=contrast=1.10:saturation=1.20:brightness=0.01"},
    {"y": "(h-text_h)/2", "x": "w-text_w-55", "align": "R", "color": "0xFFE45C",
     "box": "box=1:boxcolor=black@0.66:boxborderw=24", "size": 62,
     "grade": "eq=contrast=1.18:saturation=1.28:brightness=0.02"},
    {"y": "52", "x": "55", "align": "L", "color": "white",
     "box": "box=1:boxcolor=0x7A0000@0.72:boxborderw=20", "size": 60,
     "grade": "eq=contrast=1.12:saturation=1.22:brightness=0.01"},
    {"y": "h-text_h-56", "x": "(w-text_w)/2", "align": "C", "color": "white",
     "box": "box=1:boxcolor=black@0.40:boxborderw=14", "size": 70,
     "grade": "eq=contrast=1.20:saturation=1.30:brightness=0.03"},
)


def video_layout_for(style_name, idea, variant=0):
    seed = (
        abs(int(variant or 0))
        + sum(ord(ch) for ch in str(style_name)) * 3
        + sum(ord(ch) for ch in str(idea))
    )
    return VIDEO_LAYOUTS[seed % len(VIDEO_LAYOUTS)]


def thumb_layout_for(style_name, idea, variant=0):
    seed = (
        abs(int(variant or 0))
        + sum(ord(ch) for ch in str(style_name)) * 2
        + sum(ord(ch) for ch in str(idea))
    )
    return THUMB_LAYOUTS[seed % len(THUMB_LAYOUTS)]


def hook_text_for(idea, lines, style_name="", variant=0):
    """Use the story's varied opening line as the hook, not the same topic line."""
    opening = str(lines[0] if lines else "").strip()
    if opening:
        return opening
    return str(idea or "").strip()


def hook_layout_for(style_name, idea, variant=0):
    seed = (
        abs(int(variant or 0))
        + sum(ord(ch) for ch in str(style_name))
        + sum(ord(ch) for ch in str(idea))
    )
    return HOOK_LAYOUTS[seed % len(HOOK_LAYOUTS)]


def hook_caption_lines(text, max_lines=3):
    """Big, short, ASCII-only hook for the first two seconds of the video."""
    clean = "".join(ch if ord(ch) < 128 else " " for ch in str(text or ""))
    clean = " ".join(clean.split()).strip(" .,!?:;-")
    if not clean:
        return []
    up = clean.upper()
    for width in range(22, 31):
        lines = textwrap.wrap(up, width=width)
        if len(lines) <= max_lines:
            return lines
    words = up.split()
    while len(words) > 1 and len(textwrap.wrap(" ".join(words), width=27)) > max_lines:
        words.pop()
    lines = textwrap.wrap(" ".join(words), width=27)[:max_lines]
    if lines:
        lines[-1] = lines[-1].rstrip(" .,!?:;-") + "..."
    return lines


def wrap_caption_lines(text, width=20):
    """Wrap one caption into at most two centered lines, like short-form subtitles."""
    words = text.split()
    if len(text) <= width or len(words) < 2:
        return text
    best = None
    for cut in range(1, len(words)):
        a = " ".join(words[:cut])
        b = " ".join(words[cut:])
        score = max(len(a), len(b))
        if best is None or score < best[0]:
            best = (score, a, b)
    if not best:
        return text
    if best[0] > width + 4:
        # Still long: show it as one compact block rather than many lines.
        return best[1] + "\n" + best[2]
    return best[1] + "\n" + best[2]


def caption_chunks(lines, durations, max_chars=42, max_words=8, lowercase=False, highlight=True):
    """Split each narration line into two-line subtitle phrases timed to its voice.
    Breaks on sentence punctuation first, then balances long sentences.
    Returns a list of (start, end, upper_text, color)."""
    events = []
    t0 = 0.0
    for line, dur in zip(lines, durations):
        clean = " ".join(str(line).split())
        if not clean:
            t0 += dur
            continue
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|(?<=[:;])\s+", clean) if s.strip()]
        chunks = []
        for sentence in sentences:
            # Keep parenthetical names together, e.g. (JEAN-PHILIPPE MATETA).
            words = re.findall(r"\([^()]*\)\S*|\S+", sentence)
            if len(sentence) <= max_chars and len(words) <= max_words:
                chunks.append(sentence)
                continue
            cur = []
            made = []
            for w in words:
                cand = " ".join(cur + [w])
                if cur and (len(cand) > max_chars or len(cur) >= max_words):
                    made.append(" ".join(cur))
                    cur = [w]
                else:
                    cur.append(w)
            if cur:
                made.append(" ".join(cur))
            # Avoid a short orphan ending; borrow a word from the previous chunk.
            if len(made) > 1:
                last_words = made[-1].split(" ")
                prev_words = made[-2].split(" ")
                while len(last_words) <= 3 and len(prev_words) >= 5:
                    last_words.insert(0, prev_words.pop())
                    if len(" ".join(last_words)) > max_chars + 4:
                        last_words.pop(0)
                        break
                made[-2] = " ".join(prev_words)
                made[-1] = " ".join(last_words)
            if (len(made) > 1 and len(made[-1].split()) <= 2
                    and len(made[-1].split()) + len(made[-2].split()) <= max_words
                    and len(made[-2]) + 1 + len(made[-1]) <= max_chars + 8):
                made[-2] = made[-2] + " " + made[-1]
                made.pop()
            chunks.extend(made)
        if not chunks:
            t0 += dur
            continue
        voice = max(0.4, float(dur) - 0.15)
        weights = [max(1, len(c.replace(" ", ""))) for c in chunks]
        total_w = float(sum(weights))
        cursor = t0
        for i, (c, w) in enumerate(zip(chunks, weights)):
            length = voice * w / total_w
            color = "yellow" if highlight and i == len(chunks) - 1 and len(chunks) > 1 else "white"
            shown = wrap_caption_lines(c if lowercase else c.upper())
            events.append((cursor, cursor + length, shown, color))
            cursor += length
        t0 += float(dur)
    return events


def _make_pose_cycle(ffmpeg, poses, width, height, fps, out_path):
    """Build a short seamless looping clip from 2-3 action poses.
    The clip is rendered larger than the final frame so the main renderer can
    add a continuous moving camera crop without losing sharpness."""
    seq = list(poses) + [poses[0]]
    seg = 0.38
    fade = 0.07
    total = (len(seq) - 1) * seg + fade
    in_dur = total + 0.15
    cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error"]
    for p in seq:
        cmd += ["-loop", "1", "-framerate", str(fps), "-t", f"{in_dur:.3f}", "-i", str(p)]
    filters = []
    for k in range(len(seq)):
        filters.append(
            f"[{k}:v]scale={width}:{height}:force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop={width}:{height},trim=duration={in_dur:.3f},setpts=PTS-STARTPTS,"
            f"fps={fps},settb=AVTB,setsar=1,format=yuv420p[p{k}]"
        )
    cur = "p0"
    for k in range(1, len(seq)):
        off = k * seg
        nxt = f"x{k}"
        filters.append(
            f"[{cur}][p{k}]xfade=transition=fade:duration={fade:.3f}:offset={off:.3f}[{nxt}]"
        )
        cur = nxt
    filters.append(
        f"[{cur}]trim=duration={total:.3f},setpts=PTS-STARTPTS,format=yuv420p[v]"
    )
    cmd += [
        "-filter_complex", ";".join(filters), "-map", "[v]",
        "-r", str(fps), "-t", f"{total:.3f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "14",
        "-pix_fmt", "yuv420p", str(out_path),
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    except subprocess.TimeoutExpired:
        raise channel.ChannelError("pose cycle timed out")
    if proc.returncode != 0 or not Path(out_path).exists() or Path(out_path).stat().st_size < 1000:
        raise channel.ChannelError(f"pose cycle failed: {(proc.stderr or '').strip()[:300]}")


def _motion_crop_xy(mode, i, dur, amp_x=0.55, amp_y=0.38, width=1080, height=1920):
    """Return crop x/y expressions for this video's moving-camera style."""
    mode = abs(int(mode or 0)) % 7
    dur = max(0.6, float(dur or 0.6))
    mx = f"(iw-{int(width)})"
    my = f"(ih-{int(height)})"
    pan_x = 2.6 + (i % 4) * 0.4
    pan_y = 1.9 + (i % 5) * 0.3
    phase = 0.4 + (i % 5) * 0.7
    ramp = f"(0.5+0.5*sin(PI*t/{dur:.3f}-PI/2))"
    back = f"(0.5-0.5*sin(PI*t/{dur:.3f}-PI/2))"
    x_sway = f"{mx}/2+{mx}/2*{amp_x:.2f}*sin(2*PI*t/{pan_x:.2f})"
    y_sway = f"{my}/2+{my}/2*{amp_y:.2f}*sin(2*PI*t/{pan_y:.2f}+{phase:.2f})"
    if mode == 1:
        return f"{mx}*{ramp}", f"{my}/2+{my}/2*{min(amp_y, 0.25):.2f}*sin(2*PI*t/{pan_y:.2f})"
    if mode == 2:
        return f"{mx}*{back}", f"{my}/2+{my}/2*{min(amp_y, 0.25):.2f}*sin(2*PI*t/{pan_y:.2f})"
    if mode == 3:
        return f"{mx}/2+{mx}/2*{min(amp_x, 0.25):.2f}*sin(2*PI*t/{pan_x:.2f})", f"{my}*{ramp}"
    if mode == 4:
        return f"{mx}*{ramp}", f"{my}*{ramp}"
    if mode == 5:
        return (
            f"{mx}/2-{mx}/2*{min(amp_x + 0.10, 0.85):.2f}*sin(2*PI*t/{pan_x:.2f})",
            f"{my}/2-{my}/2*{min(amp_y + 0.10, 0.65):.2f}*sin(2*PI*t/{pan_y:.2f}+{phase:.2f})",
        )
    if mode == 6:
        return (
            f"{mx}/2+{mx}/2*{min(amp_x + 0.10, 0.80):.2f}*cos(2*PI*t/{pan_x:.2f})",
            f"{my}/2+{my}/2*{min(amp_y + 0.10, 0.60):.2f}*sin(2*PI*t/{pan_y:.2f})",
        )
    return x_sway, y_sway


def render_mixed(ffmpeg, entries, durations, audio_path, out_path, width, height, fps,
                 music_path=None, music_volume=0.16, music_twist_volume=0.26,
                 caption_events=None, caption_size=66, coded_motion=False, flicker=False,
                 hook_lines=None, hook_caption_end=2.0, hook_size_max=72,
                 hook_y="h*0.15", hook_x="(w-text_w)/2", hook_align="C",
                 hook_color="0xFFE45C",
                 hook_box="box=1:boxcolor=black@0.45:boxborderw=20",
                 caption_y="h-text_h-205", caption_x="(w-text_w)/2",
                 caption_align="C",
                 caption_box="box=1:boxcolor=black@0.35:boxborderw=16",
                 motion_variant=0):
    """Join moving scene clips ("video", path) and/or stills ("image", path) with one voice track.

    Video clips are slowed up to 1.6x and then held on the last frame so they
    exactly cover the voice line of their scene. If music_path is given, that
    music bed is mixed softly under the voice and gets a little louder near the end.
    """
    if len(entries) != len(durations):
        raise channel.ChannelError("Scene list and duration list have different lengths.")
    cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error"]
    margin = 1.30 if coded_motion else 1.16
    sw = int(math.ceil(width * margin / 2) * 2)
    sh = int(math.ceil(height * margin / 2) * 2)
    filters = []
    labels = []
    cycle_files = []
    inp = 0
    mv = abs(int(motion_variant or 0)) % 7
    for i, ((kind, path), dur) in enumerate(zip(entries, durations)):
        dur = max(0.6, float(dur))
        if kind == "video":
            # Loop any short AI clip and slow it down a little, so the motion
            # never stops before the scene ends.
            cmd += ["-stream_loop", "-1", "-i", str(path)]
            clip_len = media_duration(ffmpeg, path)
            factor = 1.0
            if 0.2 < clip_len < dur:
                factor = min(dur / clip_len, 1.8)
            filters.append(
                f"[{inp}:v]setpts={factor:.4f}*(PTS-STARTPTS),"
                f"scale={width}:{height}:force_original_aspect_ratio=increase:flags=lanczos,"
                f"crop={width}:{height},fps={fps},"
                f"trim=duration={dur:.3f},setpts=PTS-STARTPTS,setsar=1,format=yuv420p[v{i}]"
            )
            inp += 1
        elif kind in ("pair", "poses"):
            poses = [Path(p) for p in (path if isinstance(path, (list, tuple)) else [path])]
            cycle = Path(out_path).parent / f"_cycle{i}.mp4"
            cycle_ok = False
            try:
                _make_pose_cycle(ffmpeg, poses, sw, sh, fps, cycle)
                cycle_files.append(cycle)
                cycle_ok = True
            except channel.ChannelError as e:
                channel.log(f"Moving pose cycle failed for scene {i + 1} ({e}); using moving camera on a still picture.")
            if cycle_ok:
                mx_expr, my_expr = _motion_crop_xy(mv, i, dur, 0.60, 0.42, width, height)
                cmd += ["-stream_loop", "-1", "-i", str(cycle)]
                filters.append(
                    f"[{inp}:v]fps={fps},setpts=PTS-STARTPTS,"
                    f"crop={width}:{height}:x='{mx_expr}':y='{my_expr}',"
                    f"trim=duration={dur:.3f},setpts=PTS-STARTPTS,"
                    f"unsharp=5:5:0.35:3:3:0.0,setsar=1,format=yuv420p[v{i}]"
                )
                inp += 1
            else:
                fallback = poses[0]
                cmd += ["-loop", "1", "-framerate", str(fps), "-t", f"{dur:.3f}", "-i", str(fallback)]
                mx_expr, my_expr = _motion_crop_xy(mv, i, dur, 0.55, 0.38, width, height)
                filters.append(
                    f"[{inp}:v]scale={sw}:{sh}:force_original_aspect_ratio=increase:flags=lanczos,"
                    f"crop={width}:{height}:x='{mx_expr}':y='{my_expr}',"
                    f"fps={fps},unsharp=5:5:0.35:3:3:0.0,setsar=1,format=yuv420p[v{i}]"
                )
                inp += 1
        else:
            # Coded motion fallback: ffmpeg animates the picture itself with a
            # strong moving camera sway, faster rhythm and light flicker.
            cmd += ["-loop", "1", "-framerate", str(fps), "-t", f"{dur:.3f}", "-i", str(path)]
            coded = kind == "coded"
            mx_expr, my_expr = _motion_crop_xy(
                mv, i, dur,
                0.84 if coded else 0.55,
                0.64 if coded else 0.38,
                width, height,
            )
            fx = ""
            if coded:
                fx = f"eq=brightness='{(0.045 if flicker else 0.018):.3f}*sin(2*PI*t/{1.05 + (i % 3) * 0.23:.2f})':eval=frame,"
            filters.append(
                f"[{inp}:v]scale={sw}:{sh}:force_original_aspect_ratio=increase:flags=lanczos,"
                f"crop={width}:{height}:x='{mx_expr}':y='{my_expr}',"
                f"{fx}fps={fps},unsharp=5:5:0.35:3:3:0.0,setsar=1,format=yuv420p[v{i}]"
            )
            inp += 1
        labels.append(f"[v{i}]")
    audio_index = inp
    cmd += ["-i", str(audio_path)]
    filters.append(f"{''.join(labels)}concat=n={len(labels)}:v=1:a=0[vout]")
    vlabel = "vout"
    font = caption_font() if (caption_events or hook_lines) else ""
    hook_end_time = max(0.0, float(hook_caption_end or 0)) if hook_lines else 0.0
    if caption_events and font:
        cap_dir = Path(out_path).parent
        for idx, event in enumerate(caption_events):
            start, end, text, color = event
            if hook_end_time:
                if end <= hook_end_time + 0.05:
                    continue
                if start < hook_end_time:
                    start = hook_end_time
            tf = cap_dir / f"cap{idx}.txt"
            tf.write_text(text, encoding="utf-8")
            safe_font = font.replace("\\", "/").replace(":", "\\:")
            safe_tf = str(tf).replace("\\", "/").replace(":", "\\:")
            nxt = f"capv{idx}"
            filters.append(
                f"[{vlabel}]drawtext=expansion=none:fontfile='{safe_font}':textfile='{safe_tf}':"
                f"fontsize={int(caption_size)}:fontcolor={color}:borderw=4:bordercolor=black@0.9:"
                f"shadowx=2:shadowy=2:shadowcolor=black@0.5:"
                f"x={caption_x}:y={caption_y}:{caption_box}:line_spacing=5:text_align={caption_align}:"
                f"enable='between(t,{start:.2f},{end:.2f})'[{nxt}]"
            )
            vlabel = nxt
    if hook_lines and font:
        cap_dir = Path(out_path).parent
        tf = cap_dir / "hookcap.txt"
        tf.write_text("\n".join(hook_lines), encoding="utf-8")
        safe_font = font.replace("\\", "/").replace(":", "\\:")
        safe_tf = str(tf).replace("\\", "/").replace(":", "\\:")
        max_len = max(1, max(len(line) for line in hook_lines))
        hook_size = max(40, min(int(hook_size_max), int((width - 150) / max_len / 0.66)))
        nxt = "hookcapv"
        filters.append(
            f"[{vlabel}]drawtext=expansion=none:fontfile='{safe_font}':textfile='{safe_tf}':"
            f"fontsize={hook_size}:fontcolor={hook_color}:borderw=6:bordercolor=black@0.95:"
            f"shadowx=3:shadowy=3:shadowcolor=black@0.65:line_spacing=10:text_align={hook_align}:"
            f"x={hook_x}:y={hook_y}:{hook_box}:"
            f"enable='between(t,0,{hook_end_time:.2f})'[{nxt}]"
        )
        vlabel = nxt

    total = sum(durations)
    if music_path:
        music_index = audio_index + 1
        cmd += ["-i", str(music_path)]
        twist = total * 0.72
        fade_out = max(0.0, total - 2.0)
        filters.append(
            f"[{audio_index}:a]apad=pad_dur=0.5,atrim=0:{total:.3f},asetpts=PTS-STARTPTS[va]"
        )
        filters.append(
            f"[{music_index}:a]atrim=0:{total:.3f},asetpts=PTS-STARTPTS,"
            f"volume='if(gt(t,{twist:.2f}),{music_twist_volume},{music_volume})':eval=frame,"
            f"afade=t=in:st=0:d=0.25,afade=t=out:st={fade_out:.3f}:d=2[ma]"
        )
        filters.append(
            "[va][ma]amix=inputs=2:duration=first:dropout_transition=0:normalize=0[aout]"
        )
        audio_args = ["-map", f"[{vlabel}]", "-map", "[aout]"]
    else:
        audio_args = ["-map", f"[{vlabel}]", "-map", f"{audio_index}:a",
                      "-af", f"apad=pad_dur=0.5,atrim=0:{total:.3f}"]
    cmd += [
        "-filter_complex", ";".join(filters),
    ] + audio_args + [
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-r", str(fps),
        "-c:a", "aac", "-b:a", "192k",
        "-t", f"{total:.3f}",
        "-movflags", "+faststart",
        str(out_path),
    ]
    try:
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=480)
        except subprocess.TimeoutExpired:
            raise channel.ChannelError("ffmpeg timed out while rendering")
        if proc.returncode != 0 or not out_path.exists() or out_path.stat().st_size < 1000:
            raise channel.ChannelError(f"ffmpeg failed: {(proc.stderr or '').strip()[:400]}")
    finally:
        for cf in cycle_files:
            try:
                cf.unlink()
            except OSError:
                pass


# --------------------------------------------------------------------------
# Collage check
# --------------------------------------------------------------------------

def looks_like_collage(ffmpeg, path):
    """True when the free picture has stacked panels (a storyboard/collage).

    The free image model sometimes draws 2-4 panels in one picture. That shows
    up as a full-width cut between rows, or a flat separator row, inside the
    image. Real single pictures do not have that.
    """
    try:
        proc = subprocess.run(
            [ffmpeg, "-v", "error", "-i", str(path), "-vf", "scale=72:128",
             "-f", "rawvideo", "-pix_fmt", "gray", "-"],
            capture_output=True,
        )
    except OSError:
        return False
    raw = proc.stdout
    w, h = 72, 128
    if len(raw) != w * h:
        return False
    rows = [raw[r * w:(r + 1) * w] for r in range(h)]

    def std(row):
        mean = sum(row) / w
        return (sum((v - mean) ** 2 for v in row) / w) ** 0.5

    def mad(a, b):
        return sum(abs(x - y) for x, y in zip(a, b)) / w

    stds = [std(r) for r in rows]
    for r in range(int(h * 0.10), int(h * 0.90)):
        a, b = rows[r - 1], rows[r]
        diff = mad(a, b)
        if diff <= 12:
            continue
        frac = sum(1 for x, y in zip(a, b) if abs(x - y) > 18) / w
        if frac >= 0.9:
            return True
        if frac >= 0.5 and (stds[r - 1] < 5 or stds[r] < 5):
            return True
    return False


# --------------------------------------------------------------------------
# Main entry
# --------------------------------------------------------------------------

def pick_narrator(style, free_cfg, variant=0):
    """Pick the narrator for this video. styles can give a list of voices/rates
    so the narrator changes between videos instead of sounding the same."""
    voices = style.get("voices") or []
    choice = None
    if isinstance(voices, (list, tuple)) and voices:
        try:
            choice = voices[int(variant) % len(voices)]
        except (TypeError, ValueError, IndexError):
            choice = voices[0]
    voice = str(style.get("voice") or free_cfg.get("voice", "Daniel"))
    edge_rate = str(style.get("edge_rate") or free_cfg.get("edge_rate", "+25%"))
    edge_pitch = str(style.get("edge_pitch") or free_cfg.get("edge_pitch", "+5Hz"))
    if isinstance(choice, dict):
        voice = str(choice.get("voice") or voice)
        edge_rate = str(choice.get("edge_rate") or edge_rate)
        edge_pitch = str(choice.get("edge_pitch") or edge_pitch)
    elif isinstance(choice, str) and choice.strip():
        voice = choice.strip()
    return voice, edge_rate, edge_pitch


def _thumbnail_text(hook, width=33):
    """Short, ASCII-only hook text for the video thumbnail."""
    import textwrap
    text = "".join(ch if ord(ch) < 128 else " " for ch in str(hook or ""))
    text = " ".join(text.split())
    words = text.split()[:22]
    text = " ".join(words).strip(" .,!?:;-")
    if not text:
        return []
    return textwrap.wrap(text, width=width)[:3]


def make_thumbnail(ffmpeg, image_path, hook, out_path, quality=False, variant=0):
    """Make a bright 1280x720 thumbnail with the hook text and varied layout."""
    out_path = Path(out_path)
    layout = thumb_layout_for("", "", variant)
    lines = _thumbnail_text(hook, width=28 if quality else 33)
    vf = ("scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,"
          f"{layout['grade']}")
    if quality:
        vf += ",unsharp=5:5:0.8:3:3:0.4"
    font = caption_font()
    tf = None
    if font and lines:
        tf = out_path.with_name(out_path.name + ".txt")
        tf.write_text("\n".join(lines), encoding="utf-8")
        safe_font = font.replace("\\", "/").replace(":", "\\:")
        safe_tf = str(tf).replace("\\", "/").replace(":", "\\:")
        size = int(round(float(layout["size"]) * (1.0 if quality else 0.76)))
        border = 7 if quality else 5
        shadow = 3 if quality else 2
        vf += (
            f",drawtext=expansion=none:fontfile='{safe_font}':textfile='{safe_tf}':"
            f"fontsize={size}:fontcolor={layout['color']}:borderw={border}:bordercolor=black@0.98:"
            f"shadowx={shadow}:shadowy={shadow}:shadowcolor=black@0.65:line_spacing=9:"
            f"text_align={layout['align']}:x={layout['x']}:y={layout['y']}:{layout['box']}"
        )
    cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(image_path),
           "-vf", vf, "-frames:v", "1", "-q:v", "3", str(out_path)]
    try:
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
        return proc.returncode == 0 and out_path.exists() and out_path.stat().st_size > 1000
    finally:
        if tf is not None:
            try:
                tf.unlink()
            except OSError:
                pass


def _run_public_clip_jobs(indices, spaces, workers, pause_seconds, try_scene, log=None):
    """Make public video clips in parallel. If a scene fails, retry it once
    with the next free video site after a short pause, before using poses."""
    indices = list(indices)
    results = {}
    if not indices:
        return results

    def first_shift(i):
        return (i % len(spaces)) if spaces else 0

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, int(workers or 1))) as pool:
        futs = {pool.submit(try_scene, i, first_shift(i)): i for i in indices}
        for fut in concurrent.futures.as_completed(futs):
            i = futs[fut]
            try:
                clip, err = fut.result()
            except Exception as e:
                clip, err = None, str(e)
            results[i] = (clip, err)

    if spaces:
        pause = max(0.0, min(30.0, float(pause_seconds or 0)))
        for i in sorted(indices):
            clip, err = results.get(i, (None, ""))
            if clip is not None:
                continue
            nxt = (first_shift(i) + 1) % len(spaces)
            if pause:
                time.sleep(pause)
            if log:
                log(f"Public clip failed for scene {i + 1}; retrying once with {spaces[nxt]} after a short pause.")
            try:
                rclip, rerr = try_scene(i, nxt)
            except Exception as e:
                rclip, rerr = None, str(e)
            results[i] = (rclip, "") if rclip is not None else (None, rerr or err)
    return results


def create_video(cfg, style_name, style, idea, dest_path, images_dir=None, story_variant=0):
    """Make one free video and save it to dest_path. Returns info about it.

    If images_dir is given, scene pictures are read from that folder (scene1.jpg ...)
    instead of asking the free web picture service.
    """
    free_cfg = cfg["free"]
    ffmpeg = ffmpeg_exe()
    human = style.get("motion_art") == "human"
    quality_mode = bool(free_cfg.get("quality_mode") or free_cfg.get("motion_quality"))
    require_all_motion = bool(free_cfg.get("require_all_scenes_motion") or quality_mode)
    thumb_quality = bool(free_cfg.get("thumbnail_quality") or quality_mode)
    hook_layout = hook_layout_for(style_name, idea, story_variant)
    video_layout = video_layout_for(style_name, idea, story_variant)
    narration_variant = int(story_variant or 0) + time.localtime().tm_yday
    voice, edge_rate, edge_pitch = pick_narrator(style, free_cfg, narration_variant)
    rate = int(free_cfg.get("rate", 180))
    img_w = int(free_cfg.get("image_width", 720))
    img_h = int(free_cfg.get("image_height", 1280))
    out_w = int(free_cfg.get("video_width", 1080))
    out_h = int(free_cfg.get("video_height", 1920))
    fps = int(free_cfg.get("fps", 30))
    gap = max(0, int(free_cfg.get("image_gap_seconds", 46)))

    work = Path(tempfile.mkdtemp(prefix="mychannel-free-"))
    try:
        story = build_story(style, idea, story_variant)
        if story:
            lines = [s["line"] for s in story]
            descriptions = [s["image"] for s in story]
            moves = [s.get("move", "") for s in story]
            scene_voices = [s.get("voice") for s in story]
            loop_flags = [bool(s.get("loop")) for s in story]
        else:
            moves = []
            lines = make_script(cfg, style, idea)
            scenes = style.get("scenes") or []
            if scenes:
                ctx = {"idea": idea, "Idea": idea[:1].upper() + idea[1:]}
                try:
                    scenes = [s.format(**ctx) for s in scenes]
                except (KeyError, ValueError, IndexError) as e:
                    raise channel.ChannelError(f"custom_style scenes has a bad placeholder: {e}")
            descriptions = scenes if scenes else [l[:140] for l in lines]
            moves = [""] * len(descriptions)
            scene_voices = [None] * len(lines)
            loop_flags = [False] * len(descriptions)
        n_scenes = len(descriptions)
        channel.log(f"Story ({len(lines)} lines, {n_scenes} scenes): " + " ".join(lines))
        channel.log(f"Narrator: {voice} ({edge_rate}, {edge_pitch}); music: {style.get('music') or 'none'}")

        wav = work / "voice.wav"

        def speak(text, part, voice_cfg=None, allow_fallback=True):
            v, r, p = voice, edge_rate, edge_pitch
            if isinstance(voice_cfg, dict):
                v = str(voice_cfg.get("voice") or v)
                r = str(voice_cfg.get("edge_rate") or r)
                p = str(voice_cfg.get("edge_pitch") or p)
            if is_edge_voice(v):
                try:
                    edge_voice(text, part, v, r, p, ffmpeg)
                    return
                except channel.ChannelError as e:
                    if not allow_fallback:
                        raise
                    channel.log(f"Online voice failed ({e}); trying backup free voice.")
                    try:
                        gtts_voice(text, part, ffmpeg)
                        return
                    except channel.ChannelError as ge:
                        channel.log(f"Backup online voice failed ({ge}); using the Mac voice.")
            elif allow_fallback:
                try:
                    gtts_voice(text, part, ffmpeg)
                    return
                except channel.ChannelError:
                    pass
            make_voice(free_cfg.get("voice_fallback", "Daniel"), rate, text, part)

        if len(lines) == n_scenes:
            pause = max(0.0, float(free_cfg.get("scene_pause_seconds", 0.1)))
            tail = max(0.05, float(free_cfg.get("scene_tail_seconds", 0.3)))
            trim_silence = bool(free_cfg.get("trim_voice_silence", True))

            def build_voice_track(rate_delta=0, tag="", allow_fallback=True):
                parts = []
                gaps = []
                durs = []
                for i, line in enumerate(lines):
                    part = work / f"voice{i + 1}{tag}.wav"
                    vc = scene_voices[i] if i < len(scene_voices) else None
                    if rate_delta:
                        adjusted = dict(vc) if isinstance(vc, dict) else {}
                        adjusted["edge_rate"] = shift_edge_rate(adjusted.get("edge_rate") or edge_rate, rate_delta)
                        vc = adjusted
                    speak(line, part, vc, allow_fallback=allow_fallback)
                    if trim_silence:
                        trim_voice_silence(ffmpeg, part)
                    gap_i = pause if i < len(lines) - 1 else tail
                    parts.append(part)
                    gaps.append(gap_i)
                    durs.append(wav_duration(part) + gap_i)
                out_wav = work / (f"voice{tag}.wav" if tag else "voice.wav")
                concat_wavs(parts, gaps, out_wav)
                return durs, out_wav

            durations, wav = build_voice_track()
            total = sum(durations)
            min_sec = float(free_cfg.get("video_min_seconds", 25) or 25)
            max_sec = float(free_cfg.get("video_max_seconds", 35) or 35)
            target = (min_sec + max_sec) / 2.0
            if (total > max_sec or total < min_sec) and target:
                factor = total / target
                delta = max(-20, min(35, int(round((factor - 1.0) * 100))))
                if delta:
                    try:
                        adj_durs, adj_wav = build_voice_track(delta, "_adjust", allow_fallback=False)
                        adj_total = sum(adj_durs)
                        if abs(adj_total - target) < abs(total - target):
                            durations, wav, total = adj_durs, adj_wav, adj_total
                            channel.log(f"Voice speed adjusted by {delta:+d}% to keep the video near {target:.0f} seconds.")
                        else:
                            channel.log(f"Kept normal voice speed (length {total:.1f}s).")
                    except channel.ChannelError as e:
                        channel.log(f"Voice speed adjust failed ({e}); keeping normal voice speed.")
            channel.log(f"Video length: {total:.1f} seconds, {n_scenes} scenes.")
            music = work / "music.wav"
            music_path = None
            if style.get("music"):
                channel.log("Making the music bed...")
                make_music_bed(total + 0.3, music, mood=str(style["music"]), variant=narration_variant)
                music_path = music
        else:
            speak(" ".join(lines), wav)
            total = wav_duration(wav) + 0.5
            weights = [1] * n_scenes
            wsum = float(sum(weights))
            durations = [total * w / wsum for w in weights]
            music_path = None
            if style.get("music"):
                channel.log("Making the music bed...")
                music = work / "music.wav"
                make_music_bed(total + 0.3, music, mood=str(style["music"]), variant=narration_variant)
                music_path = music

        key = agnes_api_key()
        img_style = style.get("image_style", "")
        img_prefix = style.get("image_prefix") or (
            "Vertical 9:16 photorealistic live-action photo" if human
            else "Vertical 9:16 actual Roblox gameplay screenshot"
        )
        no_roblox = (
            "Real human people only, photorealistic, no Roblox, no blocky body, no cartoon."
            if human else str(style.get("no_roblox") or "Raw Roblox gameplay screenshot style.")
        )
        scene_suffix = str(style.get("scene_suffix") or (
            "Single scene, cinematic lighting, high detail, no text, no captions, no watermark."
            if human else "Single scene, raw Roblox gameplay screenshot, bright flat game lighting, crisp graphics, no text, no captions, no watermark."
        ))
        images = []
        if images_dir:
            folder = Path(images_dir)
            if not folder.is_dir():
                raise channel.ChannelError(f"Images folder not found: {folder}")

            def scene_num(p):
                m = re.search(r"(\d+)", p.stem)
                return int(m.group(1)) if m else 0

            files = sorted(
                [p for p in folder.iterdir()
                 if p.is_file() and p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")],
                key=scene_num,
            )
            if len(files) < len(descriptions):
                raise channel.ChannelError(
                    f"{folder} has {len(files)} picture(s), but this story needs {len(descriptions)}. "
                    f"Name them scene1.jpg ... scene{len(descriptions)}.jpg"
                )
            images = files[:len(descriptions)]
            if loop_flags and len(images) > 1 and loop_flags[-1]:
                images[-1] = images[0]
                channel.log(f"Scene {n_scenes} loops back to scene 1 picture.")
            channel.log(f"Using {len(images)} pictures from {folder} (no web picture service)")
        else:
            configured = free_cfg.get("image_providers") or list(SAFE_IMAGE_PROVIDERS)
            if isinstance(configured, str):
                configured = [p.strip() for p in configured.split(",") if p.strip()]
            configured = [p for p in configured if p in SAFE_IMAGE_PROVIDERS]
            providers = []
            if bool(key) and bool(free_cfg.get("use_agnes_image", True)) and "agnes" in configured:
                providers.append("agnes")
            if bool(free_cfg.get("use_pollinations_image", True)) and "pollinations" in configured:
                providers.append("pollinations")
            if bool(free_cfg.get("use_aihorde_image", True)) and "aihorde" in configured:
                providers.append("aihorde")
            if not bool(free_cfg.get("multi_site_images", True)):
                providers = providers[:1]
            provider_state = {}
            channel.log("Image websites for this video: " + (" + ".join(providers) if providers else "none"))
            base_seed = int(time.time()) % 100000
            last_fetch = [0.0]

            def wait_turn():
                if last_fetch[0] and gap:
                    remaining = gap - (time.time() - last_fetch[0])
                    if remaining > 0:
                        time.sleep(remaining)

            for i, desc in enumerate(descriptions):
                if loop_flags and i > 0 and i < len(loop_flags) and loop_flags[i] and images:
                    images.append(images[0])
                    channel.log(f"Scene {i + 1}/{n_scenes} loops back to scene 1 picture.")
                    continue
                desc = desc[:1000]
                dest = work / f"scene{i + 1}.jpg"
                full_prompt = f"{img_prefix}, {desc}. {img_style}. {no_roblox} {scene_suffix}"
                if human and key and bool(free_cfg.get("use_agnes_image", True)):
                    ref_names = player_names_in_prompt(desc)
                    ref_paths = []
                    used_names = []
                    for ref_name in ref_names[:2]:
                        slug = re.sub(r"[^a-z0-9]+", "_", ref_name.lower()).strip("_")
                        ref_path = work / f"ref_{slug}.jpg"
                        if not ref_path.exists():
                            try:
                                got = wikipedia_player_photo(ref_name, ref_path)
                                if got:
                                    channel.log(f"Using real photo of {ref_name} for face likeness.")
                            except Exception as e:
                                channel.log(f"No real photo for {ref_name} ({e}).")
                        if ref_path.exists():
                            ref_paths.append(ref_path)
                            used_names.append(ref_name)
                    if ref_paths:
                        likeness = (
                            "Keep the real player likeness from the reference photo(s): "
                            + ", ".join(used_names)
                            + ". Their faces, eyes, eyebrows, nose, mouth, skin tones, hairstyles, hair colors, "
                            "facial hair and body builds must look like the real footballers in the reference photos. "
                            "Do not change their identity. Keep the same vertical 9:16 frame and the scene below. "
                        )
                        try:
                            channel.log(f"Drawing scene {i + 1}/{len(descriptions)} with real photo reference for {', '.join(used_names)}...")
                            agnes_image_edit(likeness + full_prompt, ref_paths, dest, img_w, img_h, free_cfg)
                            if dest.exists() and dest.stat().st_size > 1000 and not looks_like_collage(ffmpeg, dest):
                                channel.log(f"Scene scene{i + 1}: picked agnes with real player reference")
                                images.append(dest)
                                continue
                            channel.log(f"Reference image for scene {i + 1} was empty or a collage; using standard image generation.")
                        except (channel.ChannelError, OSError, urllib.error.URLError) as e:
                            channel.log(f"Reference image edit failed for scene {i + 1} ({e}); using standard image generation.")
                channel.log(f"Drawing scene {i + 1}/{len(descriptions)} from multiple websites...")
                try:
                    generate_scene_image(
                        ffmpeg, full_prompt, dest, img_w, img_h,
                        base_seed + i * 17, free_cfg, providers, provider_state,
                    )
                    if dest.exists() and dest.stat().st_size > 1000:
                        images.append(dest)
                        continue
                except (channel.ChannelError, OSError, urllib.error.URLError) as e:
                    channel.log(f"All picture websites failed for scene {i + 1} ({e}); trying backup picture service...")
                variants = [
                    f"{img_style}, {desc}, {no_roblox} single scene, one picture, vertical, high detail, no text",
                    f"{desc}, {img_style}, {no_roblox} one picture, vertical",
                    f"one single illustration of {desc}, {img_style}, {no_roblox} vertical, high detail",
                ]
                for attempt, prompt in enumerate(variants):
                    wait_turn()
                    note = "" if attempt == 0 else f" (try {attempt + 1})"
                    channel.log(f"Drawing image {i + 1}/{len(descriptions)}{note}...")
                    fetch_image(prompt, dest, img_w, img_h, base_seed + i * 11 + attempt * 1000)
                    last_fetch[0] = time.time()
                    if not looks_like_collage(ffmpeg, dest):
                        break
                    if attempt < len(variants) - 1:
                        channel.log("Free picture came out as a collage. Trying again...")
                    else:
                        channel.log("Warning: free picture still looks like a collage; using it.")
                images.append(dest)

        if loop_flags and len(loop_flags) == n_scenes and loop_flags[-1] and len(images) == n_scenes:
            images[-1] = images[0]
        clips = [None] * n_scenes
        animated = 0
        max_fail = int(free_cfg.get("animation_max_failures", 2) or 0)
        max_clips = int(free_cfg.get("animation_max_scenes", 0) or 0)
        fail_streak = 0
        zhipu_key = zhipu_api_key()
        magichour_key = magichour_api_key()
        order = free_cfg.get("video_providers") or list(SAFE_VIDEO_PROVIDERS)
        if isinstance(order, str):
            order = [p.strip() for p in order.split(",") if p.strip()]
        video_providers = []
        for name in order:
            if name not in SAFE_VIDEO_PROVIDERS:
                channel.log(f"Safety mode: skipped unapproved video provider '{name}'.")
                continue
            if name == "agnes" and key and bool(free_cfg.get("use_agnes_video", True)):
                video_providers.append(name)
        provider_labels = {
            "public": "free public image-to-video",
            "zhipu": "Zhipu CogVideoX-Flash video",
            "magichour": "Magic Hour video",
            "agnes": "Agnes AI video",
        }
        agnes_video_busy = False
        if bool(free_cfg.get("animate", True)) and video_providers:
            channel.log("Video websites for this video: " + " + ".join(video_providers))
            # Try the free public video generators in parallel, spreading
            # scenes across the working spaces (not all on one site).
            if "public" in video_providers:
                check_hf_token(free_cfg, channel.log)
                spaces = free_cfg.get("public_video_spaces") or list(PUBLIC_VIDEO_SPACES)
                if isinstance(spaces, str):
                    spaces = [s.strip() for s in spaces.split(",") if s.strip()]
                spaces = [s for s in spaces if s]
                if bool(free_cfg.get("public_site_check", True)):
                    spaces = check_public_sites(
                        spaces, free_cfg, channel.log,
                        timeout=float(free_cfg.get("public_site_probe_seconds", 10) or 10),
                    )
                clip_limit = n_scenes if not max_clips else min(n_scenes, max_clips)
                if clip_limit > 0 and spaces:
                    plan = "hook scene 1 only" if clip_limit == 1 else f"scenes 1-{clip_limit}"
                    channel.log(f"Real video clip plan: {plan}.")
                workers = max(1, min(4, int(free_cfg.get("animation_workers", 3) or 3)))

                def _try_public_scene(i, shift):
                    need = durations[i] if i < len(durations) else 8.0
                    secs = max(4, min(12, int(math.ceil(need))))
                    clip = work / f"clip{i + 1}.mp4"
                    action = moves[i] if i < len(moves) else ""
                    if i == 0:
                        action = (action + " Start this action at the very first frame.").strip()
                    prompt = motion_prompt(descriptions[i], human=human, action=action, quality=quality_mode)
                    local_cfg = dict(free_cfg)
                    if spaces:
                        local_cfg["public_video_spaces"] = spaces[shift:] + spaces[:shift]
                    local_cfg["public_video_url"] = ""
                    try:
                        channel.log(f"Animating scene {i + 1}/{n_scenes} with free public image-to-video...")
                        public_animate(images[i], prompt, clip, secs, local_cfg)
                        return clip, ""
                    except channel.ChannelError as e:
                        return None, str(e)

                # Hook scene 1 goes first, alone, so no other scene can take its free site.
                results = {}
                if spaces and clip_limit > 0:
                    results.update(_run_public_clip_jobs(
                        [0], spaces, 1,
                        free_cfg.get("clip_retry_pause_seconds", 5), _try_public_scene, channel.log,
                    ))
                    if clip_limit > 1:
                        results.update(_run_public_clip_jobs(
                            list(range(1, clip_limit)), spaces, workers,
                            free_cfg.get("clip_retry_pause_seconds", 5), _try_public_scene, channel.log,
                        ))
                elif clip_limit > 0:
                    channel.log("Skipping public video clips: no checked free site is ready.")
                for i, (clip, err) in sorted(results.items()):
                    if clip is not None:
                        clips[i] = clip
                        animated += 1
                        channel.log(f"Scene {i + 1}/{n_scenes} got a public video clip.")
                    else:
                        channel.log(f"Public video failed for scene {i + 1} ({err[:120]}); using moving poses for it.")

            # Other free providers (Magic Hour free credits, Agnes free video)
            # only for scenes that did not get a public clip yet.
            fallback_providers = [p for p in video_providers if p != "public"]
            for i in range(n_scenes):
                if clips[i] is not None:
                    continue
                if max_clips and animated >= max_clips:
                    break
                if fallback_providers and max_fail and fail_streak >= max_fail:
                    channel.log("Free video services are busy; using moving poses for the rest of this video.")
                    break
                need = durations[i] if i < len(durations) else 8.0
                secs = max(4, min(12, int(math.ceil(need))))
                clip = work / f"clip{i + 1}.mp4"
                action = moves[i] if i < len(moves) else ""
                if i == 0:
                    action = (action + " Start this action at the very first frame.").strip()
                prompt = motion_prompt(descriptions[i], human=human, action=action, quality=quality_mode)
                done = False
                for provider in fallback_providers:
                    if done:
                        break
                    if provider == "agnes" and agnes_video_busy:
                        continue
                    try:
                        channel.log(f"Animating scene {i + 1}/{n_scenes} with {provider_labels[provider]}...")
                        if provider == "zhipu":
                            zhipu_animate(images[i], prompt, clip, secs, free_cfg)
                        elif provider == "magichour":
                            magichour_animate(images[i], prompt, clip, secs, free_cfg)
                        else:
                            agnes_animate(images[i], prompt, clip, secs, free_cfg)
                        done = True
                    except channel.ChannelError as e:
                        msg = str(e)
                        channel.log(f"{provider_labels[provider]} failed for scene {i + 1} ({msg}).")
                        if provider == "agnes" and ("queue_full" in msg or "busy" in msg.lower()):
                            agnes_video_busy = True
                            channel.log("Agnes video queue is full; skipping it for the rest of this video.")
                    if done:
                        break
                if done:
                    clips[i] = clip
                    animated += 1
                    fail_streak = 0
                    channel.log(f"Scene {i + 1}/{n_scenes} animated.")
                else:
                    if fallback_providers:
                        fail_streak += 1
                    channel.log(f"Scene {i + 1} video failed; using the moving pose animation for it.")

        # Moving characters for scenes that did not get a real video clip:
        # ask Agnes for full-body action keyframes. Skip scenes that already
        # have a real clip, and run the image edits in parallel so this step is
        # fast enough for 100 uploads a day.
        moved = [[] for _ in range(n_scenes)]
        quality_pose_note = (
            "Accurate natural body shape with correct arms, hands, legs and face; "
            "no extra limbs, no warping and no blur. "
            if quality_mode else ""
        )
        use_edits = bool(free_cfg.get("keyframe_motion", True)) and bool(key)
        if use_edits:
            pose_hints = (
                "Lunge forward in a big running step: one leg lifted high, the other leg stretched back, both arms pumping, the whole body leaning forward, mouth open talking",
                "Jump up in the air with both knees bent, both arms thrown high above the head, the body stretched tall, excited open-mouth face",
                "Turn the whole body to the side mid-step, one arm reaching forward and the other arm swung back, legs in a wide walking stride",
                "Crouch down in a surprised squat with both hands thrown up beside the head, elbows out, knees bent, mouth wide open",
                "Spin around with arms spread wide, one foot lifted off the ground, the body tilted with the turn, eyes wide",
                "Point forward with one arm stretched straight out while leaning forward with one leg stepping ahead and the other hand on the hip",
            )
            pose_variants = max(1, min(3, int(free_cfg.get("pose_variants", 3) or 1)))
            pose_workers = max(1, min(6, int(free_cfg.get("pose_workers", 4) or 4)))
            jobs = []
            for i in range(n_scenes):
                if clips[i] is not None:
                    continue
                action = (moves[i] if i < len(moves) else "") or (
                    "the main character makes a big full-body action movement and changes pose and facial expression"
                )
                for v_idx in range(pose_variants):
                    hint = pose_hints[(i + int(story_variant) + v_idx) % len(pose_hints)]
                    next_note = (
                        "" if v_idx == 0 else
                        "This is another moment in the same action, with the whole body in a clearly different position than before. "
                    )
                    edit_prompt = (
                        "Keep this exact picture, the exact same camera angle, exact zoom, exact background, "
                        "exact framing and every background detail. "
                        "Show the main character in a clear full-body action pose: "
                        f"{action}. {hint}. {next_note}"
                        "Move the whole body: torso, shoulders, arms, hands, head, face, legs and feet. "
                        "The character must be in a clearly different action position from the input picture. "
                        "Keep the same character identity, face, hair, clothes, other people and every background detail exactly the same. "
                        "Do not change the scene setting, do not move the camera, do not zoom, do not change clothes or add new objects. "
                        + ("Keep the same real human people and their exact faces, photorealistic live-action style, no Roblox, no cartoon, no blocky body. "
                           if human else "Keep the same raw Roblox gameplay screenshot style and the same classic blocky Roblox avatar. ")
                        + quality_pose_note
                        + "One single scene, high detail, no text, no captions, no watermark."
                    )
                    dest = work / f"move{i + 1}_{v_idx + 1}.jpg"
                    jobs.append((i, v_idx, edit_prompt, dest))

            def _make_pose(job):
                i, v_idx, edit_prompt, dest = job
                try:
                    channel.log(f"Adding action pose {v_idx + 1}/{pose_variants} to scene {i + 1}/{n_scenes} with Agnes image edit...")
                    agnes_image_edit(edit_prompt, images[i], dest, img_w, img_h, free_cfg)
                    if (dest.exists() and dest.stat().st_size > 1000
                            and not looks_like_collage(ffmpeg, dest)):
                        return i, dest, ""
                    return i, None, "bad image"
                except (channel.ChannelError, OSError, urllib.error.URLError) as e:
                    return i, None, str(e)

            if jobs:
                with concurrent.futures.ThreadPoolExecutor(max_workers=pose_workers) as pool:
                    futs = [pool.submit(_make_pose, job) for job in jobs]
                    for fut in concurrent.futures.as_completed(futs):
                        i, dest, err = fut.result()
                        if dest is not None:
                            moved[i].append(dest)
                        elif err:
                            channel.log(f"Action pose failed for scene {i + 1} ({err}).")

        coded_motion = bool(free_cfg.get("coded_motion", True))
        entries = []
        coded_scenes = 0
        for i in range(n_scenes):
            if clips[i]:
                entries.append(("video", clips[i]))
            elif moved[i]:
                # The hook scene starts on an action pose, not on the still picture.
                poses = (list(moved[i]) + [images[i]]) if i == 0 else ([images[i]] + list(moved[i]))
                entries.append(("poses", poses))
            elif coded_motion:
                entries.append(("coded", images[i]))
                coded_scenes += 1
            else:
                entries.append(("image", images[i]))
        hook_motion = "real video clip" if clips[0] else ("moving pose cycle" if moved[0] else "coded motion")
        channel.log(f"Hook scene 1 motion: {hook_motion}.")
        out = work / "video.mp4"
        caption_events = None
        caption_size = 48
        if style.get("captions"):
            cap_cfg = style["captions"] if isinstance(style["captions"], dict) else {}
            caption_size = int(round(int(cap_cfg.get("size", 48)) * float(video_layout.get("caption_scale", 1.0))))
            caption_events = caption_chunks(
                lines, durations,
                max_chars=int(cap_cfg.get("chars", 42)),
                max_words=int(cap_cfg.get("words", 8)),
                lowercase=bool(cap_cfg.get("lower", False)),
                highlight=bool(cap_cfg.get("highlight", True)),
            )
            channel.log(f"Adding {len(caption_events)} on-screen captions.")
        hook_text = hook_text_for(idea, lines, style_name, story_variant)
        hook_lines = []
        hook_caption_end = 0.0
        if bool(free_cfg.get("hook_caption", True)) and (idea or lines):
            hook_lines = hook_caption_lines(hook_text)
            if hook_lines:
                want_end = max(0.6, float(free_cfg.get("hook_caption_seconds", 2.0) or 2.0))
                if quality_mode:
                    want_end = max(3.0, want_end)
                else:
                    want_end = max(want_end, (2.0, 2.3, 2.6)[abs(int(story_variant or 0)) % 3])
                hook_caption_end = max(0.6, min(want_end, float(durations[0]) - 0.03)) if durations else want_end
                channel.log(f"Hook caption: {len(hook_lines)} big line(s) for the first {hook_caption_end:.1f}s.")
        channel.log("Rendering video with ffmpeg...")
        render_args = dict(
            music_path=music_path,
            music_volume=float(style.get("music_volume", free_cfg.get("music_volume", 0.16))),
            music_twist_volume=float(style.get("music_twist_volume", free_cfg.get("music_twist_volume", 0.26))),
            caption_events=caption_events, caption_size=caption_size,
            coded_motion=coded_motion,
            flicker=str(style.get("music") or "") == "horror",
            hook_lines=hook_lines, hook_caption_end=hook_caption_end,
            hook_size_max=86 if quality_mode else 72,
            hook_y=hook_layout["y"], hook_x=hook_layout["x"], hook_align=hook_layout["align"],
            hook_color=hook_layout["color"], hook_box=hook_layout["box"],
            caption_y=video_layout["caption_y"], caption_x=video_layout["caption_x"],
            caption_align=video_layout["caption_align"], caption_box=video_layout["caption_box"],
            motion_variant=video_layout["motion"],
        )
        try:
            render_mixed(ffmpeg, entries, durations, wav, out, out_w, out_h, fps, **render_args)
        except channel.ChannelError as e:
            if any(kind in ("pair", "poses") for kind, _ in entries):
                channel.log(f"Moving render failed ({e}); using still pictures with moving camera instead.")
                fallback_kind = "coded" if coded_motion else "image"
                safe_entries = [
                    (fallback_kind, images[i]) if entries[i][0] in ("pair", "poses") else entries[i]
                    for i in range(n_scenes)
                ]
                render_mixed(ffmpeg, safe_entries, durations, wav, out, out_w, out_h, fps, **render_args)
            else:
                raise
        # Motion gate: never upload a video where the characters stand still.
        # A scene counts as moving only when it has a real video clip or at
        # least two different full-body action poses. Moving a still picture
        # with the camera (coded motion) does not count as real motion.
        strong_moving = sum(
            1 for i in range(n_scenes)
            if clips[i] is not None or len(moved[i]) >= 2
        )
        moved_count = len([m for m in moved if m])
        if require_all_motion:
            need_moving = n_scenes
        else:
            need_moving = max(1, n_scenes - max(1, n_scenes // 5))
        if strong_moving < need_moving:
            raise channel.ChannelError(
                f"Motion check failed: only {strong_moving}/{n_scenes} scenes have real character motion "
                f"(need {need_moving}). Moving pictures alone are not enough, so the video is skipped."
            )
        min_clips = int(free_cfg.get("min_real_video_clips", 0) or 0)
        if quality_mode and animated < max(1, min_clips):
            raise channel.ChannelError(
                f"Motion check failed: only {animated} real video clip(s), need "
                f"{max(1, min_clips)}. Video skipped so moving pictures alone are not uploaded."
            )
        if coded_scenes:
            channel.log(f"Coded motion used for {coded_scenes}/{n_scenes} scene(s) where no video site worked.")
        shutil.move(str(out), str(dest_path))
        thumb_name = ""
        try:
            thumb_path = Path(str(dest_path) + ".jpg")
            thumb_hook = hook_text or (lines[0] if lines else idea)
            thumb_source = images[0]
            if clips[0] is not None:
                action_frame = work / "thumb_action.jpg"
                try:
                    proc = subprocess.run(
                        [ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                         "-ss", "0.6", "-i", str(clips[0]), "-frames:v", "1",
                         "-q:v", "2", str(action_frame)],
                        capture_output=True, timeout=30,
                    )
                    if proc.returncode == 0 and action_frame.exists() and action_frame.stat().st_size > 1000:
                        thumb_source = action_frame
                except Exception as e:
                    channel.log(f"Action thumbnail frame skipped ({e}); using scene picture.")
            elif moved[0]:
                thumb_source = moved[0][0]
            thumb_variant = (
                abs(int(story_variant or 0))
                + sum(ord(ch) for ch in str(style_name) * 2 + str(idea))
            )
            if make_thumbnail(ffmpeg, thumb_source, thumb_hook, thumb_path, quality=thumb_quality, variant=thumb_variant):
                thumb_name = thumb_path.name
                channel.log(f"Made thumbnail {thumb_name}" + (" (quality boost)" if thumb_quality else ""))
            else:
                channel.log("Thumbnail skipped (image step failed); YouTube will pick a frame.")
        except Exception as e:
            channel.log(f"Thumbnail skipped ({e}); YouTube will pick a frame.")
        return {"scenes": n_scenes, "duration": round(total, 1), "animated": animated,
                "moving_scenes": moved_count, "strong_moving_scenes": strong_moving,
                "coded_scenes": coded_scenes, "thumbnail": thumb_name,
                "quality_mode": quality_mode}
    finally:
        shutil.rmtree(work, ignore_errors=True)
