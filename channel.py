#!/usr/bin/env python3
"""mychannel - schedule videos from ./queue to YouTube automatically.

Commands:
  auth            Connect your YouTube channel (one time).
  run             Upload queued videos and schedule them at the next free slots.
                  Use --dry-run to see the plan without uploading.
  status          Show config, next slots and the queue.
  install-cron    Run "run" every 30 minutes with cron.
  uninstall-cron  Remove that cron job.

Uses only the Python standard library.
"""

import argparse
import fcntl
import http.client
import http.server
import json
import mimetypes
import os
import re
import shlex
import shutil
import secrets
import ssl
import subprocess
import sys
import threading
import time
import unicodedata
from contextlib import contextmanager
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import studio_content

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "config.json"
SETTINGS_PATH = ROOT / "settings.json"
CLIENT_SECRET_PATH = ROOT / "client_secret.json"
TOKEN_PATH = ROOT / "token.json"
STATE_PATH = ROOT / "state.json"
ANALYTICS_PATH = ROOT / "analytics_history.json"
MONTHLY_ANALYTICS_PATH = ROOT / "analytics_monthly.md"
ANALYTICS_LAST100_PATH = ROOT / "analytics_last100.json"
ANALYTICS_REPORT_PATH = ROOT / "analytics_last100.md"
LOG_PATH = ROOT / "upload_log.txt"
UPLOAD_LOCK_PATH = ROOT / ".upload.lock"
QUEUE_DIR = ROOT / "queue"
_LOG_LOCK = threading.Lock()
_UPLOAD_THREAD_LOCK = threading.Lock()

SCOPES = ["https://www.googleapis.com/auth/youtube"]
AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
API_URL = "https://www.googleapis.com/youtube/v3"
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3"
VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".webm", ".mkv", ".avi", ".flv"}
DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
CRON_MARKER = "# mychannel-auto"


class ChannelError(Exception):
    pass


class UploadLimitReached(ChannelError):
    """YouTube says no more uploads are allowed right now."""


UPLOAD_LIMIT_MARKERS = (
    "exceeded the number of videos they may upload",
    "upload limit",
    "uploadlimitexceeded",
    "dailylimitexceeded",
    "quotaexceeded",
    "quota exceeded",
)


# --------------------------------------------------------------------------
# Config, state, logging
# --------------------------------------------------------------------------

def load_config():
    if not CONFIG_PATH.exists():
        raise ChannelError(f"Missing {CONFIG_PATH.name}. Create it first.")
    try:
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ChannelError(f"{CONFIG_PATH.name} is not valid JSON: {e}")

    cfg.setdefault("timezone", "")
    cfg.setdefault("post_days", [])
    cfg.setdefault("post_times", [])
    cfg.setdefault("min_lead_minutes", 15)
    cfg.setdefault("category_id", "22")
    cfg.setdefault("tags", [])
    cfg.setdefault("made_for_kids", False)
    cfg.setdefault("playlist_id", "")

    bad_days = [d for d in cfg["post_days"] if d not in DAY_NAMES]
    if bad_days:
        raise ChannelError(f"config.json: bad day names {bad_days}. Use {DAY_NAMES}.")
    if not cfg["post_days"]:
        raise ChannelError("config.json: post_days is empty.")
    if not cfg["post_times"]:
        raise ChannelError("config.json: post_times is empty.")
    for t in cfg["post_times"]:
        try:
            parse_hhmm(t)
        except Exception:
            raise ChannelError(f"config.json: bad time '{t}'. Use HH:MM like 18:00.")
    if cfg["timezone"]:
        try:
            ZoneInfo(cfg["timezone"])
        except Exception:
            raise ChannelError(f"config.json: unknown timezone '{cfg['timezone']}'.")
    return cfg


def parse_hhmm(text):
    parts = text.split(":")
    if len(parts) != 2:
        raise ValueError(text)
    h, m = int(parts[0]), int(parts[1])
    if not (0 <= h <= 23 and 0 <= m <= 59):
        raise ValueError(text)
    return h, m


def get_tz(cfg):
    if cfg["timezone"]:
        return ZoneInfo(cfg["timezone"])
    return datetime.now().astimezone().tzinfo


def load_state():
    if not STATE_PATH.exists():
        return {"scheduled": {}}
    try:
        state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ChannelError(f"state.json is damaged ({e}). Fix or restore it before running.")
    state.setdefault("scheduled", {})
    return state


def save_state(state):
    tmp = STATE_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, STATE_PATH)


def daily_upload_goal(cfg=None):
    """Maximum uploads allowed in any rolling 24-hour window."""
    value = None
    if isinstance(cfg, dict) and cfg.get("daily_upload_goal") is not None:
        value = cfg.get("daily_upload_goal")
    else:
        try:
            settings = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
            if isinstance(settings, dict):
                value = settings.get("daily_upload_goal")
        except (OSError, json.JSONDecodeError):
            value = None
    try:
        return max(1, int(value or 75))
    except (TypeError, ValueError):
        return 75


def uploads_last_24h(state=None, cfg=None, now=None):
    """Count videos uploaded in the last 24 hours."""
    if cfg is None:
        cfg = load_config()
    if state is None:
        state = load_state()
    tz = get_tz(cfg)
    if now is None:
        now = datetime.now(tz)
    elif now.tzinfo is None:
        now = now.replace(tzinfo=tz)
    now = now.astimezone(tz)
    cutoff = now - timedelta(hours=24)
    count = 0
    for entry in (state.get("scheduled") or {}).values():
        if not isinstance(entry, dict):
            continue
        raw = entry.get("uploaded_at")
        if not raw:
            continue
        try:
            when = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        except ValueError:
            continue
        if when.tzinfo is None:
            when = when.replace(tzinfo=tz)
        when = when.astimezone(tz)
        if cutoff < when <= now:
            count += 1
    return count


def log(msg):
    line = f"[{datetime.now().astimezone().isoformat(timespec='seconds')}] {msg}"
    with _LOG_LOCK:
        print(line, flush=True)
        try:
            with open(LOG_PATH, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except OSError:
            pass


@contextmanager
def upload_lock(timeout=900):
    """One upload lock for the whole process and other processes."""
    with _UPLOAD_THREAD_LOCK:
        fd = None
        try:
            fd = os.open(str(UPLOAD_LOCK_PATH), os.O_CREAT | os.O_RDWR, 0o600)
            deadline = time.time() + max(1.0, float(timeout))
            while True:
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.time() >= deadline:
                        raise ChannelError("Another upload is still using the upload lock.")
                    time.sleep(0.25)
            yield
        finally:
            if fd is not None:
                try:
                    fcntl.flock(fd, fcntl.LOCK_UN)
                except OSError:
                    pass
                try:
                    os.close(fd)
                except OSError:
                    pass


# --------------------------------------------------------------------------
# Scheduling
# --------------------------------------------------------------------------

def next_slots(cfg, start, count):
    """Return the next `count` slot datetimes at or after `start`."""
    tz = get_tz(cfg)
    days = set(cfg["post_days"])
    times = sorted(datetime.strptime(t, "%H:%M").time() for t in cfg["post_times"])
    local_start = start.astimezone(tz)
    cur = local_start.date()
    out = []
    for _ in range(366 * 3):
        if DAY_NAMES[cur.weekday()] in days:
            for t in times:
                dt = datetime(cur.year, cur.month, cur.day, t.hour, t.minute, tzinfo=tz)
                if dt >= local_start:
                    out.append(dt)
                    if len(out) == count:
                        return out
        cur += timedelta(days=1)
    raise ChannelError("Could not find enough posting slots in the next 3 years.")


def plan_slots(cfg, state, count, now=None):
    """Return the next `count` free slot datetimes after now (+ lead time)."""
    if count <= 0:
        return []
    now = now or datetime.now().astimezone()
    after = now + timedelta(minutes=int(cfg["min_lead_minutes"]))
    taken = set()
    taken_minutes = set()
    for entry in state["scheduled"].values():
        try:
            slot = datetime.fromisoformat(entry["publish_at"])
        except Exception:
            continue
        taken.add(slot)
        taken_minutes.add(_slot_minute(slot))
    out = []
    cursor = after
    for _ in range(20):
        want = count - len(out) + len(taken) + 2
        candidates = next_slots(cfg, cursor, want)
        for slot in candidates:
            if slot in taken or _slot_minute(slot) in taken_minutes:
                continue
            out.append(slot)
            taken.add(slot)
            taken_minutes.add(_slot_minute(slot))
            if len(out) == count:
                return out
        cursor = candidates[-1] + timedelta(seconds=1)
    raise ChannelError("Could not find enough free posting slots.")


# --------------------------------------------------------------------------
# Queue
# --------------------------------------------------------------------------

def scan_queue():
    """Return video files in queue/, sorted by name. Hidden and temp files are ignored."""
    QUEUE_DIR.mkdir(exist_ok=True)
    files = []
    for p in sorted(QUEUE_DIR.iterdir(), key=lambda x: x.name.lower()):
        if p.name.startswith(".") or not p.is_file():
            continue
        if p.suffix.lower() in VIDEO_EXTS:
            files.append(p)
    return files


def load_video_meta(cfg, path):
    """Read optional sidecar JSON (<file>.json or <stem>.json) and merge with config."""
    meta = {}
    for cand in (path.with_name(path.name + ".json"), path.with_suffix(".json")):
        if cand.exists():
            try:
                meta = json.loads(cand.read_text(encoding="utf-8"))
            except json.JSONDecodeError as e:
                raise ChannelError(f"{cand.name} is not valid JSON: {e}")
            break

    title = str(meta.get("title") or path.stem).replace("<", "").replace(">", "").strip()
    if not title:
        raise ChannelError(f"{path.name}: title is empty.")
    if len(title) > 100:
        raise ChannelError(f"{path.name}: title is longer than 100 characters.")

    description = str(meta.get("description", ""))
    if len(description) > 5000:
        raise ChannelError(f"{path.name}: description is longer than 5000 characters.")

    tags = meta.get("tags", cfg["tags"])
    if isinstance(tags, str):
        tags = [t.strip() for t in tags.split(",") if t.strip()]
    tags = [str(t) for t in tags]
    if sum(len(t) for t in tags) > 500:
        raise ChannelError(f"{path.name}: tags are longer than 500 characters in total.")

    category_id = str(meta.get("category_id", cfg["category_id"]))
    made_for_kids = bool(meta.get("made_for_kids", cfg["made_for_kids"]))
    playlist_id = str(meta.get("playlist_id", cfg["playlist_id"]) or "")

    thumbnail = None
    if meta.get("thumbnail"):
        tp = Path(meta["thumbnail"])
        thumbnail = tp if tp.is_absolute() else (QUEUE_DIR / tp)
        if not thumbnail.exists():
            raise ChannelError(f"{path.name}: thumbnail not found: {thumbnail}")

    return {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": category_id,
        },
        "selfDeclaredMadeForKids": made_for_kids,
        "playlist_id": playlist_id,
        "thumbnail": thumbnail,
        "slot": str(meta.get("slot") or ""),
        "style": str(meta.get("style") or ""),
        "idea": str(meta.get("idea") or ""),
        "edit_id": str(meta.get("edit_id") or ""),
        "research": meta.get("research") if isinstance(meta.get("research"), dict) else None,
        "hold_until": str(meta.get("hold_until") or ""),
    }


# --------------------------------------------------------------------------
# OAuth
# --------------------------------------------------------------------------

def load_client():
    if not CLIENT_SECRET_PATH.exists():
        raise ChannelError(
            "Missing client_secret.json. In Google Cloud Console, enable 'YouTube Data API v3', "
            "create an OAuth client of type 'Desktop app', download its JSON, and save it as "
            f"{CLIENT_SECRET_PATH}."
        )
    try:
        data = json.loads(CLIENT_SECRET_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ChannelError(f"client_secret.json is not valid JSON: {e}")
    info = data.get("installed") or data.get("web") or data
    if "client_id" not in info or "client_secret" not in info:
        raise ChannelError("client_secret.json does not contain client_id and client_secret.")
    return info["client_id"], info["client_secret"]


def http_json(req_or_url, data=None, headers=None, method=None):
    if isinstance(req_or_url, str):
        req = urllib.request.Request(req_or_url, data=data, headers=headers or {}, method=method)
    else:
        req = req_or_url
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            body = resp.read()
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        try:
            msg = json.loads(body)["error"]["message"]
        except Exception:
            msg = body or str(e)
        raise ChannelError(f"Google API error (HTTP {e.code}): {msg}")
    except urllib.error.URLError as e:
        raise ChannelError(f"Network error: {e.reason}")
    try:
        return json.loads(body)
    except json.JSONDecodeError:
        raise ChannelError("Google returned an unexpected response.")


def do_auth():
    client_id, client_secret = load_client()
    oauth_state = secrets.token_urlsafe(24)
    result = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if q.get("state") != [oauth_state]:
                self.send_response(400)
                self.end_headers()
                return
            result["code"] = q.get("code", [None])[0]
            result["error"] = q.get("error", [None])[0]
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(
                b"<html><body><h2>mychannel is connected.</h2>"
                b"<p>You can close this tab and go back to the terminal.</p></body></html>"
            )

        def log_message(self, *args):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    server.timeout = 1
    port = server.server_address[1]
    redirect_uri = f"http://127.0.0.1:{port}"

    params = urllib.parse.urlencode({
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": " ".join(SCOPES),
        "access_type": "offline",
        "prompt": "consent",
        "state": oauth_state,
    })
    url = f"{AUTH_URL}?{params}"

    print("Open this URL in a browser and approve access to your YouTube channel:\n")
    print(url + "\n")
    try:
        webbrowser.open(url)
    except Exception:
        pass
    print("Waiting for the Google sign-in to finish...")

    deadline = time.time() + 300
    while "code" not in result and "error" not in result and time.time() < deadline:
        server.handle_request()
    server.server_close()

    if result.get("error"):
        raise ChannelError(f"Google sign-in failed: {result['error']}")
    if not result.get("code"):
        raise ChannelError("Timed out waiting for Google sign-in. Run 'auth' again.")

    data = urllib.parse.urlencode({
        "code": result["code"],
        "client_id": client_id,
        "client_secret": client_secret,
        "redirect_uri": redirect_uri,
        "grant_type": "authorization_code",
    }).encode()
    tok = http_json(TOKEN_URL, data=data, headers={
        "Content-Type": "application/x-www-form-urlencoded",
    })
    if not tok.get("refresh_token"):
        raise ChannelError("Google did not return a refresh token. Remove the app's access at "
                           "myaccount.google.com/permissions and run 'auth' again.")

    saved = {
        "client_id": client_id,
        "client_secret": client_secret,
        "refresh_token": tok["refresh_token"],
        "access_token": tok.get("access_token", ""),
        "expires_at": time.time() + int(tok.get("expires_in", 3600)) - 60,
    }
    TOKEN_PATH.write_text(json.dumps(saved, indent=2), encoding="utf-8")
    os.chmod(TOKEN_PATH, 0o600)
    print(f"Connected. Token saved to {TOKEN_PATH.name}.")
    print("Note: if your Google Cloud OAuth app is in 'Testing' mode, the token expires in 7 days. "
          "Set the app's publishing status to 'In production' to avoid that.")


def access_token():
    if not TOKEN_PATH.exists():
        raise ChannelError("Not connected to YouTube. Run: python3 channel.py auth")
    try:
        tok = json.loads(TOKEN_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        raise ChannelError("token.json is damaged. Run: python3 channel.py auth")
    if tok.get("access_token") and tok.get("expires_at", 0) > time.time() + 30:
        return tok["access_token"]
    if not tok.get("refresh_token"):
        raise ChannelError("token.json has no refresh token. Run: python3 channel.py auth")

    data = urllib.parse.urlencode({
        "client_id": tok["client_id"],
        "client_secret": tok["client_secret"],
        "refresh_token": tok["refresh_token"],
        "grant_type": "refresh_token",
    }).encode()
    try:
        new = http_json(TOKEN_URL, data=data, headers={
            "Content-Type": "application/x-www-form-urlencoded",
        })
    except ChannelError as e:
        if "invalid_grant" in str(e):
            raise ChannelError("The saved YouTube login expired or was revoked. "
                               "Run: python3 channel.py auth")
        raise
    tok["access_token"] = new["access_token"]
    tok["expires_at"] = time.time() + int(new.get("expires_in", 3600)) - 60
    TOKEN_PATH.write_text(json.dumps(tok, indent=2), encoding="utf-8")
    os.chmod(TOKEN_PATH, 0o600)
    return tok["access_token"]


# --------------------------------------------------------------------------
# YouTube uploads
# --------------------------------------------------------------------------

def _api_error(resp, body):
    text = body.decode("utf-8", "replace")
    reason = ""
    try:
        err = json.loads(text)["error"]
        msg = err["message"]
        errors = err.get("errors") or []
        if errors:
            reason = str(errors[0].get("reason") or "")
    except Exception:
        msg = text
    low = f"{msg} {reason}".lower()
    if any(marker in low for marker in UPLOAD_LIMIT_MARKERS):
        return UploadLimitReached(f"YouTube API error (HTTP {resp.status}): {msg}")
    return ChannelError(f"YouTube API error (HTTP {resp.status}): {msg}")


def upload_video(token, path, snippet, status):
    """Resumable upload. Returns the new video ID."""
    size = path.stat().st_size
    mime = mimetypes.guess_type(path.name)[0] or "video/*"
    ctx = ssl.create_default_context()
    meta = json.dumps({"snippet": snippet, "status": status}).encode("utf-8")

    conn = http.client.HTTPSConnection("www.googleapis.com", timeout=120, context=ctx)
    try:
        conn.request(
            "POST",
            "/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
            body=meta,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json; charset=UTF-8",
                "Content-Length": str(len(meta)),
                "X-Upload-Content-Length": str(size),
                "X-Upload-Content-Type": mime,
            },
        )
        resp = conn.getresponse()
        body = resp.read()
    except OSError as e:
        raise ChannelError(f"Network error while starting upload: {e}")
    finally:
        conn.close()

    if resp.status != 200:
        raise _api_error(resp, body)
    location = resp.getheader("Location")
    if not location:
        raise ChannelError("YouTube did not return an upload URL.")

    u = urllib.parse.urlparse(location)
    target = u.path + ("?" + u.query if u.query else "")
    conn = http.client.HTTPSConnection(u.netloc, timeout=600, context=ctx)
    try:
        conn.putrequest("PUT", target)
        conn.putheader("Authorization", f"Bearer {token}")
        conn.putheader("Content-Type", mime)
        conn.putheader("Content-Length", str(size))
        conn.endheaders()
        with open(path, "rb") as f:
            while True:
                chunk = f.read(1024 * 1024)
                if not chunk:
                    break
                conn.send(chunk)
        resp = conn.getresponse()
        body = resp.read()
    except OSError as e:
        raise ChannelError(f"Network error during upload of {path.name}: {e}")
    finally:
        conn.close()

    if resp.status not in (200, 201):
        raise _api_error(resp, body)
    return json.loads(body)["id"]


def set_thumbnail(token, video_id, thumb_path):
    mime = mimetypes.guess_type(thumb_path.name)[0] or "image/jpeg"
    data = thumb_path.read_bytes()
    url = f"{UPLOAD_URL}/thumbnails/set?videoId={urllib.parse.quote(video_id)}&uploadType=media"
    http_json(url, data=data, headers={
        "Authorization": f"Bearer {token}",
        "Content-Type": mime,
    }, method="POST")


def add_to_playlist(token, video_id, playlist_id):
    payload = json.dumps({
        "snippet": {
            "playlistId": playlist_id,
            "resourceId": {"kind": "youtube#video", "videoId": video_id},
        }
    }).encode()
    http_json(f"{API_URL}/playlistItems?part=snippet", data=payload, headers={
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }, method="POST")


def remove_from_queue(path):
    """Remove a video and its metadata after it is safely on YouTube."""
    for cand in (path, path.with_name(path.name + ".json"), path.with_suffix(".json"),
                 path.with_name(path.name + ".jpg")):
        try:
            cand.unlink()
        except OSError:
            pass


def _queue_meta_path(path):
    for cand in (path.with_name(path.name + ".json"), path.with_suffix(".json")):
        if cand.exists():
            return cand
    return path.with_name(path.name + ".json")


def _parse_day(value):
    try:
        return datetime.fromisoformat(str(value or "").strip()).date()
    except ValueError:
        return None


def is_upload_held(meta, today=None):
    """True when a queued video is held until a later day."""
    today = today or datetime.now().astimezone().date()
    hold_day = _parse_day((meta or {}).get("hold_until"))
    return bool(hold_day and today < hold_day)


def set_queue_hold(path, hold_day):
    """Write hold_until (YYYY-MM-DD) into a queued video sidecar file."""
    hold_text = str(hold_day or "").strip()
    if not hold_text or not path.exists():
        return False
    meta_path = _queue_meta_path(path)
    try:
        data = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    except (OSError, json.JSONDecodeError):
        return False
    if not isinstance(data, dict):
        return False
    if str(data.get("hold_until") or "") == hold_text:
        return True
    data["hold_until"] = hold_text
    tmp = meta_path.with_name(meta_path.name + ".tmp")
    try:
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, meta_path)
    except OSError:
        return False
    return True


_PROVEN_PC_TITLE_CACHE = None


def _proven_pc_title_map():
    """Map proven Reel Maker title forms to their latest public views."""
    global _PROVEN_PC_TITLE_CACHE
    if _PROVEN_PC_TITLE_CACHE is not None:
        return _PROVEN_PC_TITLE_CACHE
    titles = {}
    try:
        import reel_maker_edits
        proven = {str(k): int(v) for k, v in (reel_maker_edits._PROVEN_VIEWS or {}).items()}
        for edit in getattr(reel_maker_edits, "EDITS", []) or []:
            eid = str(edit.get("id") or "")
            if eid not in proven:
                continue
            base = " ".join(str(edit.get("title") or "").split()).lower()
            if base:
                titles.setdefault(base, proven[eid])
            try:
                variants = reel_maker_edits._title_variants(edit)
            except Exception:
                variants = []
            for variant in variants:
                key = " ".join(str(variant or "").split()).lower()
                if key:
                    titles.setdefault(key, proven[eid])
    except Exception:
        titles = {}
    _PROVEN_PC_TITLE_CACHE = titles
    return titles


def proven_pc_topic_views(path, meta):
    """Return latest public views for a proven Reel Maker topic, else 0."""
    meta = meta or {}
    style = str(meta.get("style") or "")
    if style and style != "pc_reelmaker_edit":
        return 0
    try:
        import reel_maker_edits
        proven = {str(k): int(v) for k, v in (reel_maker_edits._PROVEN_VIEWS or {}).items()}
    except Exception:
        return 0
    if not proven:
        return 0
    eid = str(meta.get("edit_id") or "").strip()
    if not eid and path is not None:
        name = getattr(path, "name", str(path))
        match = re.match(r"^pc_reeledit-(.+?)-\d{8}-\d{6}-\d+\.", name)
        if match:
            eid = match.group(1)
    if eid in proven:
        return int(proven[eid])
    title = str((meta.get("snippet") or {}).get("title") or meta.get("title") or meta.get("idea") or "")
    title = " ".join(title.split()).lower()
    if title:
        return int(_proven_pc_title_map().get(title, 0))
    return 0


def soccer_big_club_level(path, meta):
    """Return 2 for two big clubs, 1 for one big club, 0 for small or unknown."""
    meta = meta or {}
    research = meta.get("research") if isinstance(meta.get("research"), dict) else {}
    match_type = str(research.get("match_type") or "").strip().lower()
    if match_type == "big_big":
        return 2
    if match_type == "big_small":
        return 1
    if match_type == "small_small":
        return 0
    idea = str(meta.get("idea") or "")
    title = str((meta.get("snippet") or {}).get("title") or meta.get("title") or "")
    try:
        import studio_content
        for text in (idea, title):
            if not text:
                continue
            parsed = studio_content.parse_soccer_match(text) or {}
            kind = str(parsed.get("match_type") or "")
            if kind == "big_big":
                return 2
            if kind == "big_small":
                return 1
        clubs = studio_content._soccer_find_clubs(f"{idea} {title}")
        info = studio_content.SOCCER_CLUB_INFO
        big_names = set()
        for item in clubs:
            name = item[2]
            if info.get(name, {}).get("big"):
                big_names.add(name)
        return 2 if len(big_names) >= 2 else (1 if big_names else 0)
    except Exception:
        return 0


def upload_priority_key(path, meta):
    """Upload order: proven PC topics and big-club soccer first.
    Highest proven PC views lead, then big-big soccer, then big-small soccer.
    Other PC videos come next, and small-club soccer waits last."""
    meta = meta or {}
    style = str(meta.get("style") or "")
    title = str((meta.get("snippet") or {}).get("title") or meta.get("title") or "")
    slot = str(meta.get("slot") or "")
    name = getattr(path, "name", str(path))
    if style == "pc_reelmaker_edit" or (not style and name.startswith("pc_reeledit-")):
        views = proven_pc_topic_views(path, meta)
        if views > 0:
            return (0, 0, -views, slot or "9999", name)
    if style == "soccer" or _is_soccer_title(title):
        level = soccer_big_club_level(path, meta)
        if level >= 2:
            return (0, 1, -2, slot or "9999", name)
        if level == 1:
            return (0, 1, -1, slot or "9999", name)
        return (2, 0, 0, slot or "9999", name)
    if style.startswith("pc_"):
        return (1, 0, 0, slot or "9999", name)
    return (2, 1, 0, slot or "9999", name)


def is_soccer_queue_item(path, meta):
    """True when a queued video is a soccer video."""
    meta = meta or {}
    style = str(meta.get("style") or "")
    if style:
        return style == "soccer"
    name = getattr(path, "name", "")
    if name.startswith("soccer-"):
        return True
    title = str((meta.get("snippet") or {}).get("title") or meta.get("title") or "")
    return _is_soccer_title(title)


def queued_soccer_competition(meta):
    """Competition name for a queued soccer video, or '' when unknown."""
    meta = meta or {}
    idea = str(meta.get("idea") or "")
    title = str((meta.get("snippet") or {}).get("title") or meta.get("title") or "")
    for text in (idea, title):
        comp = studio_content.soccer_competition_from_text(text)
        if comp:
            return comp
    research = meta.get("research") if isinstance(meta.get("research"), dict) else {}
    raw = str(research.get("competition") or research.get("league") or "").strip()
    return studio_content.soccer_competition_from_text(raw) or raw


def soccer_competition_allowed(meta):
    """True when a queued soccer video comes from the top 5 leagues or a UEFA
    club competition. Unknown competitions are not allowed."""
    comp = studio_content.soccer_competition_from_text(queued_soccer_competition(meta))
    return comp in studio_content.SOCCER_ALLOWED_COMPETITIONS


def filter_off_rule_soccer(items, dry_run=False):
    """Upload filter: drop queued soccer videos that are not from the top 5
    leagues or a UEFA club competition. Returns the kept (path, meta) items.
    Unless dry_run is set, each dropped video and its metadata leave queue/."""
    kept = []
    for p, meta in items:
        if is_soccer_queue_item(p, meta) and not soccer_competition_allowed(meta):
            log(f"Off-rule soccer video skipped ({queued_soccer_competition(meta) or 'unknown competition'}): {p.name}")
            if not dry_run:
                remove_from_queue(p)
            continue
        kept.append((p, meta))
    return kept


def hold_low_value_queue(items, hold_day):
    """Mark queued videos that are not proven PC or big-club soccer to wait."""
    held = 0
    for path, meta in items:
        if not path.exists():
            continue
        if upload_priority_key(path, meta)[0] == 0:
            continue
        if set_queue_hold(path, hold_day):
            held += 1
    return held


def title_key(text):
    """Normalize a video title for duplicate checks."""
    return " ".join(str(text or "").lower().split())


def topic_key(text):
    """Story key for duplicate checks: drop title wrappers, emojis and hashtags.
    Two videos with different title templates but the same story share a key."""
    t = str(text or "").lower()
    t = re.sub(r"#\w+", " ", t)
    t = re.sub(r"^[^a-z0-9]+\s*", "", t)
    for pat in (
        r"^(pov:\s*)?in this town[,:]?\s*",
        r"^you won'?t believe this town rule:\s*",
        r"^(wait\.{2,}|look at this result:|final score:|full-time:|"
        r"today'?s top story:|in the news today:|everyone is talking about this:)\s*",
    ):
        t = re.sub(pat, "", t)
    t = re.sub(r"[^a-z0-9]+\s*", " ", t)
    return " ".join(t.split())


def soccer_club_keys(text):
    """Normalized club names found in a soccer title."""
    try:
        import studio_content
        clubs = studio_content._soccer_find_clubs(str(text or ""))
    except Exception:
        return set()
    names = set()
    for item in clubs:
        if len(item) < 3:
            continue
        name = _team_key(item[2])
        if name:
            names.add(name)
    return names


_MATCH_SPLIT_RE = re.compile(r"^(?P<a>.+?)\s+(?:vs\.?|v\.?|va|versus|against)\s+(?P<b>.+)$", re.I)
_SCORE_SPLIT_RE = re.compile(r"^(?P<a>.+?)\s+\d{1,2}\s*[-–—:]\s*\d{1,2}\s+(?P<b>.+)$", re.I)
_RESULT_SPLIT_RE = re.compile(
    r"^(?P<a>.+?)\s+(?:beat|beats|defeated|defeat|draw with|drew with|held|hold|"
    r"stuns?|edges?|downs?|thrash(?:es)?|routs?|sinks?|sees off|knocks out)\s+(?P<b>.+)$",
    re.I,
)
_TEAM_STOP_RE = re.compile(
    r"(?:as|after|before|with|five|four|three|two|one|six|seven|eight|nine|ten|"
    r"team|match|preview|report|confirmed|lineup|line-up|changes|chase|chases|"
    r"ahead|live|watch|highlights|odds|prediction|news|in|at|for|to|from|and|but|on|the|can|could|will|make|makes)",
    re.I,
)


def _team_key(text):
    """Normalize one team name for fixture keys (ASCII lower-case words)."""
    raw = unicodedata.normalize("NFKD", str(text or ""))
    raw = "".join(ch for ch in raw if not unicodedata.combining(ch)).lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", raw).split())


def _fallback_team_side(side):
    """Read one team name from a title side when the club list has no match."""
    text = " ".join(str(side or "").split())
    # Drop a subtitle after two spaces or sentence punctuation.
    text = re.split(r"\s{2,}", text)[0]
    text = re.split(r"(?<=[.!?])\s+|\s*[|;:]\s*", text)[0]
    text = text.split(" #", 1)[0].strip(" \t\n-–—:|,.;!?\"'()[]")
    words = []
    for raw in text.split():
        word = raw.strip(" \t\n-–—:|,.;!?\"'()[]")
        if not word:
            continue
        if _TEAM_STOP_RE.fullmatch(word) or re.search(r"\d", word):
            break
        words.append(word)
        if len(words) >= 4:
            break
    return _team_key(" ".join(words))


def _fixture_side_key(side):
    """Use the known club name for one side, else the unknown team words."""
    try:
        import studio_content
        clubs = studio_content._soccer_find_clubs(str(side or ""))
    except Exception:
        clubs = []
    if clubs:
        return _team_key(clubs[0][2])
    return _fallback_team_side(side)


def soccer_fixture_key(text):
    """Key for the two clubs in a soccer story, in any order.
    A new score, title template, spelling (vs/va) or word order for the same
    match keeps the same key. Unknown club names still get a key from the
    two sides around the match separator."""
    title = str(text or "")
    try:
        import studio_content
        clubs = studio_content._soccer_find_clubs(title)
    except Exception:
        clubs = []
    names = []
    for item in clubs:
        if len(item) < 3:
            continue
        name = _team_key(item[2])
        if name and name not in names:
            names.append(name)
        if len(names) == 2:
            break
    if len(names) == 2:
        return "|".join(sorted(names))
    # Fallback for a title with one unknown club or two unregistered clubs,
    # for example "Barcelona vs Basques" and "Barcelona va Basques".
    for pattern in (_MATCH_SPLIT_RE, _SCORE_SPLIT_RE, _RESULT_SPLIT_RE):
        match = pattern.match(title.strip())
        if not match:
            continue
        left = _fixture_side_key(match.group("a"))
        right = _fixture_side_key(match.group("b"))
        if left and right and left != right:
            return "|".join(sorted((left, right)))
    return ""


def _is_soccer_title(text):
    """True when a title looks like a soccer video."""
    low = str(text or "").lower()
    if any(word in low for word in ("#soccer", "#football", "soccer", "football")):
        return True
    title = str(text or "").strip()
    if soccer_club_keys(title):
        return True
    return bool(_SCORE_SPLIT_RE.match(title) or _RESULT_SPLIT_RE.match(title))


def soccer_title_club_keys(text):
    """Club keys for a soccer title. Known clubs and fallback fixture sides
    count, so a one-club title like 'Barcelona Down to 10' still blocks Barcelona."""
    title = str(text or "")
    keys = set(soccer_club_keys(title))
    if len(keys) >= 2:
        return keys
    fx = soccer_fixture_key(title)
    if fx:
        for part in fx.split("|"):
            part = part.strip()
            if part:
                keys.add(part)
    return keys


# FotMob lists about 350 recent finished matches for the 26 leagues. At 50
# soccer videos a day, a 5-day no-repeat window uses about 250 matches and
# leaves enough fresh matches for every full 24-video batch.
SOCCER_FIXTURE_WINDOW_DAYS = 5


def _fixture_date_in_window(value, today, days):
    text = str(value or "").strip()
    if not text:
        return False
    try:
        day = datetime.fromisoformat(text.replace("Z", "+00:00")).date()
    except ValueError:
        return False
    # Recent days plus any future scheduled videos.
    delta = (today - day).days
    return delta < int(days)


def recent_soccer_fixture_keys(scheduled=None, studio_state=None,
                               days=SOCCER_FIXTURE_WINDOW_DAYS, today=None):
    """Soccer fixtures used inside the recent window (default 5 days).
    The same two clubs do not get two videos inside this window. After the
    window, the fixture can return when the teams play again."""
    today = today or datetime.now().astimezone().date()
    keys = set()
    for entry in (scheduled or {}).values():
        if not isinstance(entry, dict):
            continue
        if not _fixture_date_in_window(entry.get("publish_at"), today, days):
            continue
        fx = soccer_fixture_key(entry.get("title") or "")
        if fx:
            keys.add(fx)
    fixtures = (studio_state or {}).get("soccer_fixtures")
    if isinstance(fixtures, dict):
        for fx, when in fixtures.items():
            if fx and _fixture_date_in_window(when, today, days):
                keys.add(str(fx))
    return keys


def real_soccer_fixture_keys(scheduled=None, channel_fixtures=None,
                             days=SOCCER_FIXTURE_WINDOW_DAYS, today=None):
    """Soccer fixtures from real videos only: the saved schedule and real
    channel uploads (public, private and scheduled). It never reads the
    studio_state soccer_fixtures list, which also holds matches only made
    today in the queue."""
    keys = recent_soccer_fixture_keys(scheduled or {}, None, days=days, today=today)
    for fx in channel_fixtures or ():
        if fx:
            keys.add(str(fx))
    return keys


def recent_soccer_club_keys(scheduled=None, studio_state=None,
                            days=SOCCER_FIXTURE_WINDOW_DAYS, today=None):
    """Soccer clubs used inside the recent window (default 5 days).
    A club can appear in only one soccer video inside this window, even with
    a different opponent or a one-club title like 'Barcelona Down to 10'."""
    today = today or datetime.now().astimezone().date()
    keys = set()
    for entry in (scheduled or {}).values():
        if not isinstance(entry, dict):
            continue
        if not _fixture_date_in_window(entry.get("publish_at"), today, days):
            continue
        title = entry.get("title") or ""
        keys.update(soccer_title_club_keys(title))
        for club in entry.get("soccer_clubs") or ():
            if club:
                keys.add(str(club))
    clubs = (studio_state or {}).get("soccer_clubs")
    if isinstance(clubs, dict):
        for club, when in clubs.items():
            if club and _fixture_date_in_window(when, today, days):
                keys.add(str(club))
    fixtures = (studio_state or {}).get("soccer_fixtures")
    if isinstance(fixtures, dict):
        for fx, when in fixtures.items():
            if not fx or not _fixture_date_in_window(when, today, days):
                continue
            for part in str(fx).split("|"):
                part = part.strip()
                if part:
                    keys.add(part)
    return keys


def real_soccer_club_keys(scheduled=None, channel_clubs=None,
                          days=SOCCER_FIXTURE_WINDOW_DAYS, today=None):
    """Soccer clubs from real videos only: the saved schedule and real
    channel uploads (public, private and scheduled)."""
    keys = recent_soccer_club_keys(scheduled or {}, None, days=days, today=today)
    for club in channel_clubs or ():
        if club:
            keys.add(str(club))
    return keys


def is_duplicate_title(title, seen_titles, seen_topics, seen_fixtures=None,
                       seen_clubs=None):
    """True when the exact title, the same story, the same soccer fixture or
    the same soccer club is already used."""
    k = title_key(title)
    tk = topic_key(title)
    if k and k in seen_titles:
        return True
    if tk and tk in seen_topics:
        return True
    fx = soccer_fixture_key(title)
    if fx and seen_fixtures and fx in seen_fixtures:
        return True
    if seen_clubs and _is_soccer_title(title):
        clubs = soccer_title_club_keys(title)
        if clubs & set(seen_clubs):
            return True
    return False


def channel_title_and_scheduled(token, days=SOCCER_FIXTURE_WINDOW_DAYS, today=None):
    """Return (normalized titles, recent soccer fixture keys, recent soccer
    club keys, scheduled) for every real video on the channel (public, private
    and scheduled). Fixture and club keys use the channel upload date, so old
    matches outside the window can return. `scheduled` maps the whole publish
    minute to the titles of videos the channel has scheduled, so a missing
    local state entry is still seen."""
    keys = set()
    fixtures = set()
    clubs = set()
    scheduled = {}
    video_titles = {}
    today = today or datetime.now().astimezone().date()
    try:
        data = api_get(token, "channels", {"part": "contentDetails", "mine": "true"})
        items = data.get("items") or []
        if not items:
            log("Duplicate check: channel uploads playlist not found; using local state only.")
            return keys, fixtures, clubs, scheduled
        uploads = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
        page_token = ""
        pages = 0
        while True:
            params = {"part": "snippet,contentDetails", "playlistId": uploads, "maxResults": 50}
            if page_token:
                params["pageToken"] = page_token
            page = api_get(token, "playlistItems", params)
            for item in page.get("items") or []:
                snippet = item.get("snippet") or {}
                title = snippet.get("title")
                details = item.get("contentDetails") or {}
                vid = str(details.get("videoId") or (snippet.get("resourceId") or {}).get("videoId") or "")
                if vid and title:
                    video_titles[vid] = title
                k = title_key(title)
                if k:
                    keys.add(k)
                fx = soccer_fixture_key(title)
                title_clubs = set(soccer_club_keys(title))
                if fx:
                    for part in fx.split("|"):
                        part = part.strip()
                        if part:
                            title_clubs.add(part)
                if fx or title_clubs:
                    published = str(snippet.get("publishedAt") or "").strip()
                    if not published or _fixture_date_in_window(published, today, days):
                        if fx:
                            fixtures.add(fx)
                        clubs.update(title_clubs)
            page_token = page.get("nextPageToken") or ""
            pages += 1
            if not page_token or pages >= 60:
                break
        ids = list(video_titles)
        for i in range(0, len(ids), 50):
            chunk = ids[i:i + 50]
            vdata = api_get(token, "videos", {"part": "status", "id": ",".join(chunk)})
            for item in vdata.get("items") or []:
                status = item.get("status") or {}
                publish_at = str(status.get("publishAt") or "").strip()
                if not publish_at or str(status.get("privacyStatus") or "") != "private":
                    continue
                try:
                    when = datetime.fromisoformat(publish_at.replace("Z", "+00:00"))
                except ValueError:
                    continue
                title = video_titles.get(str(item.get("id") or ""), "")
                if title:
                    scheduled.setdefault(_slot_minute(when), []).append(title)
        log(f"Duplicate check: {len(keys)} existing title(s) on the channel, "
            f"{len(fixtures)} recent soccer fixture(s), {len(clubs)} recent soccer club(s), "
            f"{sum(len(v) for v in scheduled.values())} scheduled video(s).")
    except Exception as e:
        log(f"Duplicate check could not read channel titles: {e}")
    return keys, fixtures, clubs, scheduled


def channel_title_and_fixture_keys(token, days=SOCCER_FIXTURE_WINDOW_DAYS, today=None):
    """Return (normalized titles, recent soccer fixture keys) for every real
    video on the channel (public, private and scheduled). Fixture keys use the
    channel upload date, so old matches outside the window can return."""
    keys, fixtures, _clubs, _ = channel_title_and_scheduled(token, days=days, today=today)
    return keys, fixtures


def channel_title_keys(token):
    """Return normalized titles of every video already on the channel
    (public, private and scheduled), read from the uploads playlist."""
    return channel_title_and_fixture_keys(token)[0]


def prune_missing_scheduled(token, state):
    """Drop saved schedule entries whose video no longer exists on YouTube,
    so deleted videos never hold a posting slot."""
    sched = state.get("scheduled") or {}
    ids = []
    for entry in sched.values():
        vid = str(entry.get("video_id") or "")
        if vid and vid not in ids:
            ids.append(vid)
    if not ids:
        return 0
    alive = set()
    try:
        for i in range(0, len(ids), 50):
            chunk = ids[i:i + 50]
            data = api_get(token, "videos", {"part": "status", "id": ",".join(chunk)})
            for item in data.get("items") or []:
                st = item.get("status") or {}
                if st.get("uploadStatus") != "deleted":
                    alive.add(item.get("id"))
    except Exception as e:
        log(f"Schedule check skipped: {e}")
        return 0
    removed = 0
    for name in list(sched):
        vid = str(sched[name].get("video_id") or "")
        if vid and vid not in alive:
            del sched[name]
            removed += 1
    if removed:
        save_state(state)
        log(f"Removed {removed} deleted video(s) from the saved schedule.")
    return removed


def _slot_minute(slot):
    """Slot time cut to the minute, so two uploads never share one minute."""
    return slot.replace(second=0, microsecond=0)


def _next_free_slot(cfg, taken, after):
    """First slot at or after `after` that is not in `taken` and not in a
    minute already used. Prefer daytime and evening hours (11:00-23:00 local)
    for better views."""
    tz = get_tz(cfg)
    taken_minutes = {_slot_minute(slot) for slot in taken}
    cursor = after
    for _ in range(50):
        candidates = next_slots(cfg, cursor, 30)
        free = [slot for slot in candidates
                if slot not in taken and _slot_minute(slot) not in taken_minutes]
        if free:
            peak = [s for s in free if 11 <= s.astimezone(tz).hour < 23]
            return (peak or free)[0]
        cursor = candidates[-1] + timedelta(seconds=1)
    raise ChannelError("Could not find a free posting slot.")


def cmd_run(dry_run=False, limit=None):
    with upload_lock():
        return _cmd_run_unlocked(dry_run=dry_run, limit=limit)


def _cmd_run_unlocked(dry_run=False, limit=None):
    cfg = load_config()
    state = load_state()
    tz = get_tz(cfg)

    # Clean the saved schedule before the empty-queue return. Deleted videos
    # must not keep holding slots or count toward the daily targets, even when
    # there is nothing to upload in this run.
    token = None
    if not dry_run:
        token = access_token()
        prune_missing_scheduled(token, state)

    pending = [p for p in scan_queue() if p.name not in state["scheduled"]]
    if not pending:
        print("Queue is empty. Nothing to upload.")
        return

    daily_goal = daily_upload_goal(cfg)
    done_recent = uploads_last_24h(state, cfg)
    remaining_recent = max(0, daily_goal - done_recent)
    if remaining_recent <= 0:
        msg = (f"24-hour upload cap reached ({done_recent}/{daily_goal} uploads in the last "
               f"24 hours). Nothing uploaded.")
        log(msg)
        print(msg)
        return "goal"

    after = datetime.now().astimezone() + timedelta(minutes=int(cfg["min_lead_minutes"]))
    taken = set()
    planned_titles_by_minute = {}
    for entry in state["scheduled"].values():
        title_text = str(entry.get("title") or "")
        try:
            slot = datetime.fromisoformat(entry["publish_at"])
        except Exception:
            continue
        taken.add(slot)
        planned_titles_by_minute.setdefault(_slot_minute(slot), []).append(title_text)
    taken_minutes = {_slot_minute(slot) for slot in taken}
    today = datetime.now(tz).date()
    state_hold = _parse_day(state.get("low_value_hold_until"))
    loaded_items = [(p, load_video_meta(cfg, p)) for p in pending]
    # Soccer rule: skip and remove queued soccer videos from the top 5 leagues
    # and UEFA competitions only. No random lower-league matches are uploaded.
    loaded_items = filter_off_rule_soccer(loaded_items, dry_run=dry_run)
    items = []
    held_count = 0
    for p, meta in loaded_items:
        key = upload_priority_key(p, meta)
        held_meta = is_upload_held(meta, today)
        held_state = bool(state_hold and today < state_hold and key[0] > 0)
        if held_meta or held_state:
            held_count += 1
            continue
        items.append((p, meta))
    if held_count:
        log(f"Upload queue: holding {held_count} low-value video(s) for a later day.")
    if not items:
        print("Waiting videos are held for the next day. Nothing to upload.")
        return "held"
    # Upload proven PC topics and big-club soccer first. Other PC videos come
    # next, and small-club soccer waits last. A limit stop leaves low-value
    # videos held for the next day.
    items.sort(key=lambda pm: upload_priority_key(pm[0], pm[1]))
    # Never upload the same title twice: check the saved state and every title
    # already on the channel (public, private and scheduled). This also catches
    # repeats after a cancelled run lost its local state.
    remote_titles = set()
    remote_fixtures = set()
    remote_clubs = set()
    remote_scheduled = {}
    if not dry_run:
        if token is None:
            token = access_token()
        remote_titles, remote_fixtures, remote_clubs, remote_scheduled = channel_title_and_scheduled(token)
        # Read scheduled publish times from the channel too. If local state is
        # missing a scheduled video, its minute and title still block a
        # same-minute duplicate and keep other videos out of that minute.
        for minute, titles in remote_scheduled.items():
            taken.add(minute)
            taken_minutes.add(minute)
            planned_titles_by_minute.setdefault(minute, []).extend(titles)
    # Soccer fixture and club checks use only real videos: the saved schedule
    # and real channel uploads. studio_state.json soccer_fixtures and
    # soccer_clubs are made-video lists for the planner (they include matches
    # only made today in the queue), so the upload check never reads them.
    # Otherwise a new soccer video is skipped as a duplicate of itself.
    seen_fixtures = real_soccer_fixture_keys(
        state.get("scheduled") or {}, remote_fixtures
    )
    seen_clubs = real_soccer_club_keys(
        state.get("scheduled") or {}, remote_clubs
    )
    seen_titles = set()
    seen_topics = set()

    def _seen_story(text):
        tk = topic_key(text)
        if not tk:
            return
        if _is_soccer_title(text):
            fx = soccer_fixture_key(text)
            clubs = soccer_title_club_keys(text)
            # An old soccer match outside the recent window can be used again.
            # The exact title check still blocks an identical title.
            if fx or clubs:
                if not (fx and fx in seen_fixtures) and not (clubs & seen_clubs):
                    return
        seen_topics.add(tk)

    for entry in state["scheduled"].values():
        t = entry.get("title")
        seen_titles.add(title_key(t))
        _seen_story(t)
    for t in remote_titles:
        seen_titles.add(title_key(t))
        _seen_story(t)
    unique_items = []
    def _same_planned_title(a, b):
        """Two titles are the same planned video when the title, story or a
        soccer club matches. The planned slot minute is checked separately."""
        if title_key(a) == title_key(b):
            return True
        if topic_key(a) and topic_key(a) == topic_key(b):
            return True
        if _is_soccer_title(a) and _is_soccer_title(b):
            return bool(soccer_title_club_keys(a) & soccer_title_club_keys(b))
        return False

    def _item_soccer_club_keys(text, meta):
        """Club keys for a queued soccer video, including its verified research."""
        keys = soccer_title_club_keys(text)
        research = meta.get("research") if isinstance(meta, dict) else None
        if isinstance(research, dict):
            for field in ("home_club", "away_club"):
                name = research.get(field)
                if name:
                    side = _fixture_side_key(str(name))
                    if side:
                        keys.add(side)
        return keys

    for path, meta in items:
        title = meta["snippet"]["title"]
        is_soccer = str(meta.get("style") or "") == "soccer"
        item_clubs = _item_soccer_club_keys(title, meta) if is_soccer else set()
        duplicate = is_duplicate_title(title, seen_titles, seen_topics,
                                       seen_fixtures, seen_clubs)
        if item_clubs & seen_clubs:
            duplicate = True
        if duplicate:
            log(f"Skipping duplicate upload {path.name}: same title, story, soccer fixture or soccer club is already scheduled or on the channel.")
            if not dry_run:
                remove_from_queue(path)
            continue
        seen_titles.add(title_key(title))
        if topic_key(title):
            seen_topics.add(topic_key(title))
        fx = soccer_fixture_key(title)
        if fx:
            seen_fixtures.add(fx)
        if item_clubs:
            seen_clubs.update(item_clubs)
        unique_items.append((path, meta))
    items = unique_items
    plans = []
    for path, meta in items:
        slot = None
        want = None
        title = meta["snippet"]["title"]
        want_text = meta.get("slot") or ""
        if want_text:
            try:
                want = datetime.fromisoformat(want_text)
                if want.tzinfo is None:
                    want = want.replace(tzinfo=tz)
            except ValueError:
                want = None
        if want is not None and want >= after:
            minute = _slot_minute(want)
            existing_titles = planned_titles_by_minute.get(minute, [])
            if any(_same_planned_title(title, other) for other in existing_titles):
                minute_text = minute.strftime("%Y-%m-%d %H:%M")
                log(f"Skipping duplicate upload {path.name}: same title, story or soccer club is already planned in the {minute_text} slot.")
                if not dry_run:
                    remove_from_queue(path)
                continue
            if want not in taken and minute not in taken_minutes:
                slot = want
        if slot is None:
            slot = _next_free_slot(cfg, taken, after)
        taken.add(slot)
        taken_minutes.add(_slot_minute(slot))
        planned_titles_by_minute.setdefault(_slot_minute(slot), []).append(title)
        plans.append((path, slot, meta))

    if limit is not None:
        plans = plans[:max(1, int(limit))]
    if len(plans) > remaining_recent:
        kept = len(plans) - remaining_recent
        log(f"24-hour upload cap {daily_goal}: {done_recent} uploaded in the last 24 hours. "
            f"Keeping {kept} video(s) in queue for later.")
        plans = plans[:remaining_recent]

    if dry_run:
        print("Dry run. Nothing will be uploaded.\n")
        for path, slot, meta in plans:
            print(f"  {path.name}\n    title:  {meta['snippet']['title']}\n"
                  f"    publish: {slot.isoformat(timespec='seconds')} ({slot.tzname()})")
        return

    for path, slot, meta in plans:
        if token is None:
            token = access_token()
        publish_at = slot.isoformat(timespec="seconds")
        status = {
            "privacyStatus": "private",
            "publishAt": publish_at,
            "selfDeclaredMadeForKids": meta["selfDeclaredMadeForKids"],
        }
        log(f"Uploading {path.name} -> publish at {publish_at} ({tz})")
        try:
            video_id = upload_video(token, path, meta["snippet"], status)
        except UploadLimitReached as e:
            next_day = (today + timedelta(days=1)).isoformat()
            prior_hold = _parse_day(state.get("low_value_hold_until"))
            if not prior_hold or prior_hold < _parse_day(next_day):
                state["low_value_hold_until"] = next_day
                save_state(state)
            held_now = hold_low_value_queue(items, next_day)
            log(f"Upload limit reached. Stopped cleanly. {path.name} stays in queue. "
                f"{held_now} low-value video(s) held for {next_day}. ({e})")
            return "limit"

        warnings = []
        if meta["playlist_id"]:
            try:
                add_to_playlist(token, video_id, meta["playlist_id"])
            except ChannelError as e:
                warnings.append(f"playlist: {e}")
        if meta["thumbnail"]:
            try:
                set_thumbnail(token, video_id, meta["thumbnail"])
            except ChannelError as e:
                warnings.append(f"thumbnail: {e}")

        entry = {
            "video_id": video_id,
            "title": meta["snippet"]["title"],
            "publish_at": publish_at,
            "uploaded_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        }
        saved_clubs = _item_soccer_club_keys(meta["snippet"]["title"], meta)
        if saved_clubs:
            entry["soccer_clubs"] = sorted(saved_clubs)
        state["scheduled"][path.name] = entry
        save_state(state)
        log(f"Scheduled {path.name} as https://youtu.be/{video_id} at {publish_at}")
        remove_from_queue(path)
        log(f"Removed {path.name} from queue to free repository space")
        for w in warnings:
            log(f"Warning for {path.name}: {w}")
    return "done"


def api_get(token, resource, params):
    url = f"{API_URL}/{resource}?{urllib.parse.urlencode(params)}"
    return http_json(url, headers={"Authorization": f"Bearer {token}"})


def load_analytics_history():
    if not ANALYTICS_PATH.exists():
        return {"snapshots": []}
    try:
        data = json.loads(ANALYTICS_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"snapshots": []}
    if not isinstance(data, dict) or not isinstance(data.get("snapshots"), list):
        return {"snapshots": []}
    return data


def analytics_tz():
    """Timezone for daily analytics dates: the upload-day timezone (Pacific)."""
    try:
        cfg = load_config()
    except ChannelError:
        cfg = None
    name = str((cfg or {}).get("timezone") or "America/Los_Angeles").strip()
    try:
        return ZoneInfo(name)
    except Exception:
        return ZoneInfo("America/Los_Angeles")


def analytics_date(now=None):
    """Return the YYYY-MM-DD upload day for an analytics snapshot."""
    if now is None:
        now = datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    return now.astimezone(analytics_tz()).strftime("%Y-%m-%d")


def analytics_due_today():
    today = analytics_date()
    snaps = load_analytics_history().get("snapshots", [])
    return not any(str(s.get("date")) == today for s in snaps if isinstance(s, dict))


def write_analytics_monthly_summary(data=None):
    """Write a simple month-by-month table of daily latest-100 views."""
    data = data if isinstance(data, dict) else load_analytics_history()
    snaps = [s for s in data.get("snapshots", []) if isinstance(s, dict)]
    by_month = {}
    by_date = {}
    for snap in snaps:
        date = str(snap.get("date") or "")[:10]
        if len(date) < 7:
            continue
        by_month.setdefault(date[:7], []).append((date, snap))
        by_date[date] = snap
    daily_change = {}
    prev_views = None
    for date in sorted(by_date):
        views = int(by_date[date].get("latest_100_views") or 0)
        daily_change[date] = None if prev_views is None else views - prev_views
        prev_views = views
    lines = [
        "# Monthly Analytics Summary",
        "",
        "Daily views of the latest 100 videos and videos posted today.",
        "",
        "Daily Change is the latest-100 views minus the day before.",
        "",
    ]
    if not by_month:
        lines.append("No analytics yet.")
    else:
        for month in sorted(by_month, reverse=True):
            lines.append(f"## {month}")
            lines.append("")
            lines.append("| Date | Videos Posted | Latest 100 Views | Daily Change | Average Views | Public | Scheduled |")
            lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
            for date, snap in sorted(by_month[month], key=lambda item: item[0]):
                views = int(snap.get("latest_100_views") or 0)
                posted = snap.get("videos_posted_today")
                posted_text = "—" if posted is None else str(int(posted or 0))
                change = daily_change.get(date)
                if change is None:
                    change_text = "—"
                elif change > 0:
                    change_text = f"+{change}"
                else:
                    change_text = str(change)
                try:
                    avg = float(snap.get("latest_100_avg_views") or 0)
                except (TypeError, ValueError):
                    avg = 0.0
                public = int(snap.get("latest_100_public") or 0)
                scheduled = int(snap.get("latest_100_scheduled") or 0)
                lines.append(
                    f"| {date} | {posted_text} | {views} | {change_text} | {avg:.1f} | {public} | {scheduled} |"
                )
            lines.append("")
    text = "\n".join(lines).rstrip() + "\n"
    tmp = MONTHLY_ANALYTICS_PATH.with_name(MONTHLY_ANALYTICS_PATH.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, MONTHLY_ANALYTICS_PATH)
    return text


def _md_cell(text):
    return str(text or "").replace("|", "/").replace("\n", " ").strip()


def write_last100_report(snapshot, videos):
    """Write the last-100-videos detail file (JSON) and a short readable report (MD)."""
    detail = {
        "date": snapshot.get("date"),
        "captured_at_utc": snapshot.get("captured_at_utc"),
        "captured_at_pst": snapshot.get("captured_at_pst"),
        "total_views": snapshot.get("latest_100_views"),
        "avg_views": snapshot.get("latest_100_avg_views"),
        "videos_posted_today": snapshot.get("videos_posted_today"),
        "videos": videos,
    }
    tmp = ANALYTICS_LAST100_PATH.with_name(ANALYTICS_LAST100_PATH.name + ".tmp")
    tmp.write_text(json.dumps(detail, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, ANALYTICS_LAST100_PATH)

    lines = [
        "# Last 100 Videos Analytics",
        "",
        f"Captured: {snapshot.get('captured_at_pst') or snapshot.get('captured_at_utc')} (Pacific)",
        "",
        "## Summary",
        "",
        f"- Videos posted today: {snapshot.get('videos_posted_today', 0)}",
        f"- Total views: {snapshot.get('latest_100_views')}",
        f"- Average views per video: {snapshot.get('latest_100_avg_views')}",
        f"- Public videos: {snapshot.get('latest_100_public')}",
        f"- Scheduled (not public yet): {snapshot.get('latest_100_scheduled')}",
        f"- Channel total views: {snapshot.get('channel_views')}",
        f"- Subscribers: {snapshot.get('subscribers')}",
        "",
        "## By video type",
        "",
        "| Type | Videos | Views | Avg views | Zero-view videos | Public |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    by_style = snapshot.get("latest_100_by_style") or {}
    for name, b in sorted(by_style.items(), key=lambda kv: (-int(kv[1].get("views") or 0), str(kv[0]))):
        lines.append(
            f"| {_md_cell(name)} | {b.get('count', 0)} | {b.get('views', 0)} | "
            f"{float(b.get('avg_views') or 0):.1f} | {b.get('zero_views', 0)} | {b.get('public', 0)} |"
        )
    lines += [
        "",
        "## Public views by post hour (Pacific)",
        "",
        "| Hour (PT) | Videos | Views | Avg views |",
        "| --- | ---: | ---: | ---: |",
    ]
    by_hour = snapshot.get("latest_100_by_hour_pt") or {}
    for hour in sorted(by_hour):
        b = by_hour[hour]
        lines.append(f"| {hour}:00 | {b.get('count', 0)} | {b.get('views', 0)} | {float(b.get('avg_views') or 0):.1f} |")
    lines += [
        "",
        "## Top 10 videos",
        "",
        "| # | Views | Likes | Type | Posted (PT) | Title |",
        "| ---: | ---: | ---: | --- | --- | --- |",
    ]
    top = sorted(videos, key=lambda v: -int(v.get("views") or 0))[:10]
    for i, v in enumerate(top, 1):
        lines.append(
            f"| {i} | {v.get('views', 0)} | {v.get('likes', 0)} | {_md_cell(v.get('style'))} | "
            f"{_md_cell(v.get('published_pt'))} | {_md_cell(v.get('title'))} |"
        )
    lines += [
        "",
        "## All 100 videos (newest first)",
        "",
        "| Views | Likes | Comments | Type | Posted (PT) | Status | Title |",
        "| ---: | ---: | ---: | --- | --- | --- | --- |",
    ]
    for v in videos:
        status = "public" if v.get("privacy") == "public" else str(v.get("privacy") or "scheduled")
        lines.append(
            f"| {v.get('views', 0)} | {v.get('likes', 0)} | {v.get('comments', 0)} | "
            f"{_md_cell(v.get('style'))} | {_md_cell(v.get('published_pt'))} | {_md_cell(status)} | "
            f"{_md_cell(v.get('title'))} |"
        )
    text = "\n".join(lines).rstrip() + "\n"
    tmp = ANALYTICS_REPORT_PATH.with_name(ANALYTICS_REPORT_PATH.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, ANALYTICS_REPORT_PATH)
    return text


def save_analytics_snapshot(snapshot):
    snapshot = dict(snapshot)
    videos = snapshot.pop("latest_100", None)
    data = load_analytics_history()
    snaps = data.setdefault("snapshots", [])
    replaced = False
    for i, old in enumerate(snaps):
        if isinstance(old, dict) and old.get("date") == snapshot.get("date"):
            snaps[i] = snapshot
            replaced = True
            break
    if not replaced:
        snaps.append(snapshot)
    tmp = ANALYTICS_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, ANALYTICS_PATH)
    write_analytics_monthly_summary(data)
    if isinstance(videos, list):
        write_last100_report(snapshot, videos)
    return snapshot


def _analytics_style(fname, title):
    """Guess the video type from its queue file name, else from its title."""
    name = str(fname or "").lower()
    if name.startswith(("pc_reeledit", "pc_reelmaker_edit", "pc_reelmaker")):
        return "pc_reelmaker_edit"
    if name.startswith("pc_rig"):
        return "pc_rig_notes"
    if name.startswith("soccer"):
        return "soccer"
    low = str(title or "").lower()
    if "#soccer" in low or "#football" in low:
        return "soccer"
    if name.startswith("pc_"):
        return "pc_rig_notes"
    if " edit" in low and "#shorts" in low:
        return "pc_reelmaker_edit"
    if "#shorts" in low and re.search(r"\b(gpu|gpus|fps|nvidia|amd|radeon|geforce|rtx|pc|gaming)\b", low):
        return "pc_rig_notes"
    if re.search(r"\b(beat|drew|draw|draws)\b.*\bin the\b", low) or "soccer" in low or "football" in low:
        return "soccer"
    # Older soccer titles have no hashtag, for example
    # "Barcelona vs Real Sociedad  Missed Chances and a Yellow Card".
    if soccer_club_keys(title):
        return "soccer"
    return "other"


def fetch_youtube_analytics(token=None):
    """Read channel totals and the latest 100 uploads from YouTube."""
    token = token or access_token()
    chan = api_get(token, "channels", {
        "part": "statistics,contentDetails",
        "mine": "true",
    })
    items = chan.get("items") or []
    if not items:
        raise ChannelError("YouTube did not return channel data for analytics.")
    info = items[0]
    stats = info.get("statistics") or {}
    uploads_playlist = ((info.get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads") or ""
    if not uploads_playlist:
        raise ChannelError("YouTube did not return the uploads playlist for analytics.")

    upload_ids = []
    seen_upload_ids = set()
    page_token = ""
    while True:
        params = {
            "part": "contentDetails",
            "playlistId": uploads_playlist,
            "maxResults": 50,
        }
        if page_token:
            params["pageToken"] = page_token
        page = api_get(token, "playlistItems", params)
        for item in page.get("items") or []:
            vid = ((item.get("contentDetails") or {}).get("videoId") or "").strip()
            # The uploads playlist can list the same video twice. Keep one row
            # per video so type counts and averages use distinct videos.
            if vid and vid not in seen_upload_ids:
                seen_upload_ids.add(vid)
                upload_ids.append(vid)
        page_token = str(page.get("nextPageToken") or "")
        if not page_token:
            break

    style_by_video = {}
    try:
        for fname, entry in load_state().get("scheduled", {}).items():
            if not isinstance(entry, dict):
                continue
            vid = str(entry.get("video_id") or "")
            if not vid:
                continue
            style_by_video[vid] = _analytics_style(fname, entry.get("title"))
    except ChannelError:
        pass

    tz = analytics_tz()
    videos = []
    for start in range(0, len(upload_ids), 50):
        batch = upload_ids[start:start + 50]
        data = api_get(token, "videos", {
            "part": "snippet,statistics,contentDetails,status",
            "id": ",".join(batch),
            "maxResults": 50,
        })
        by_id = {str(v.get("id")): v for v in (data.get("items") or []) if isinstance(v, dict)}
        for vid in batch:
            item = by_id.get(vid, {})
            snippet = item.get("snippet") or {}
            st = item.get("statistics") or {}
            status = item.get("status") or {}
            cd = item.get("contentDetails") or {}
            privacy = str(status.get("privacyStatus") or "")
            title = str(snippet.get("title") or "")
            published = str(snippet.get("publishedAt") or "")
            published_pt = ""
            if published:
                try:
                    when = datetime.fromisoformat(published.replace("Z", "+00:00"))
                    published_pt = when.astimezone(tz).strftime("%Y-%m-%d %H:%M")
                except ValueError:
                    published_pt = ""
            style = style_by_video.get(vid) or _analytics_style("", title)
            videos.append({
                "id": vid,
                "title": title,
                "views": int(st.get("viewCount") or 0),
                "likes": int(st.get("likeCount") or 0),
                "comments": int(st.get("commentCount") or 0),
                "privacy": privacy,
                "scheduled": privacy != "public",
                "published_at": published,
                "published_pt": published_pt,
                "duration": str(cd.get("duration") or ""),
                "style": style,
            })

    # Defensive dedupe by video id before the latest-100 cut.
    unique_videos = []
    seen_video_ids = set()
    for video in videos:
        vid = str(video.get("id") or "")
        if not vid or vid in seen_video_ids:
            continue
        seen_video_ids.add(vid)
        unique_videos.append(video)
    videos = unique_videos
    latest = videos[:100]
    latest_views = sum(v["views"] for v in latest)
    by_style = {}
    for v in latest:
        name = str(v.get("style") or "other")
        bucket = by_style.setdefault(name, {"count": 0, "views": 0, "avg_views": 0.0, "zero_views": 0, "public": 0})
        bucket["count"] += 1
        bucket["views"] += v["views"]
        if v["views"] == 0:
            bucket["zero_views"] += 1
        if v["privacy"] == "public":
            bucket["public"] += 1
    for bucket in by_style.values():
        bucket["avg_views"] = round(bucket["views"] / bucket["count"], 1) if bucket["count"] else 0.0
    by_hour = {}
    for v in latest:
        if v["privacy"] != "public" or not v["published_pt"]:
            continue
        key = v["published_pt"][11:13]
        bucket = by_hour.setdefault(key, {"count": 0, "views": 0})
        bucket["count"] += 1
        bucket["views"] += v["views"]
    for bucket in by_hour.values():
        bucket["avg_views"] = round(bucket["views"] / bucket["count"], 1) if bucket["count"] else 0.0
    now_utc = datetime.now(timezone.utc)
    local_now = now_utc.astimezone(tz)
    today = local_now.strftime("%Y-%m-%d")
    posted_today = sum(
        1 for v in videos
        if str(v.get("published_pt") or "").startswith(today)
    )
    return {
        "date": today,
        "captured_at_utc": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "captured_at_pst": local_now.isoformat(timespec="seconds"),
        "channel_views": int(stats.get("viewCount") or 0),
        "video_views_sum": sum(v["views"] for v in videos),
        "likes": sum(v["likes"] for v in videos),
        "comments": sum(v["comments"] for v in videos),
        "subscribers": int(stats.get("subscriberCount") or 0),
        "uploads_total": len(videos),
        "public_videos": sum(1 for v in videos if v["privacy"] == "public"),
        "videos_posted_today": posted_today,
        "latest_100_views": latest_views,
        "latest_100_avg_views": round(latest_views / len(latest), 1) if latest else 0.0,
        "latest_100_public": sum(1 for v in latest if v["privacy"] == "public"),
        "latest_100_scheduled": sum(1 for v in latest if v["scheduled"]),
        "latest_100_by_style": by_style,
        "latest_100_by_hour_pt": by_hour,
        "latest_100": latest,
    }


def cmd_analytics():
    snapshot = save_analytics_snapshot(fetch_youtube_analytics())
    print(json.dumps(snapshot, indent=2, ensure_ascii=False))
    return snapshot


# --------------------------------------------------------------------------
# Status and cron
# --------------------------------------------------------------------------

def cmd_status():
    cfg = load_config()
    state = load_state()
    tz = get_tz(cfg)
    print(f"Timezone: {tz}")
    print(f"Post days: {', '.join(cfg['post_days'])} at {', '.join(cfg['post_times'])}")
    print(f"Connected: {'yes' if TOKEN_PATH.exists() else 'no (run: python3 channel.py auth)'}")

    print("\nNext slots:")
    for slot in next_slots(cfg, datetime.now(tz), 5):
        print(f"  {slot.isoformat(timespec='seconds')} ({slot.tzname()})")

    videos = scan_queue()
    print(f"\nQueue ({len(videos)} video file(s) in queue/):")
    if not videos:
        print("  (empty)")
    for p in videos:
        if p.name in state["scheduled"]:
            entry = state["scheduled"][p.name]
            print(f"  [scheduled] {p.name} -> {entry['video_id']} at {entry['publish_at']}")
        else:
            print(f"  [pending]   {p.name}")

    scheduled = sorted(state["scheduled"].items(), key=lambda kv: kv[1].get("publish_at", ""))
    if scheduled:
        print("\nAll scheduled videos:")
        for name, entry in scheduled:
            print(f"  {entry.get('publish_at', '?')}  {name}  {entry.get('video_id', '')}")


def _crontab_lines():
    p = subprocess.run(["crontab", "-l"], capture_output=True, text=True)
    if p.returncode != 0:
        return []
    return p.stdout.splitlines()


def _write_crontab(lines):
    p = subprocess.run(["crontab", "-"], input="\n".join(lines) + "\n",
                       capture_output=True, text=True)
    if p.returncode != 0:
        raise ChannelError(f"crontab failed: {p.stderr.strip()}")


def cmd_install_cron():
    if not shutil.which("crontab"):
        raise ChannelError("The 'crontab' command was not found on this computer.")
    lines = [l for l in _crontab_lines() if CRON_MARKER not in l]
    root = shlex.quote(str(ROOT))
    py = shlex.quote(sys.executable)
    job = (f"*/30 * * * * cd {root} && {py} channel.py run "
           f">> {root}/cron.log 2>&1  {CRON_MARKER}")
    lines.append(job)
    _write_crontab(lines)
    print("Cron job installed. It runs 'channel.py run' every 30 minutes.")
    print("The computer must be on and awake when a new video is waiting in queue/.")
    print("A video only needs one run to be uploaded. YouTube then publishes it at its slot,")
    print("even when the computer is off.")


def cmd_uninstall_cron():
    lines = _crontab_lines()
    kept = [l for l in lines if CRON_MARKER not in l]
    if len(kept) == len(lines):
        print("No mychannel cron job found.")
        return
    _write_crontab(kept)
    print("mychannel cron job removed.")


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------

def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="channel.py",
        description="Schedule videos from ./queue to YouTube automatically.",
    )
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("auth", help="Connect your YouTube channel (one time).")
    p_run = sub.add_parser("run", help="Upload queued videos and schedule them.")
    p_run.add_argument("--dry-run", action="store_true",
                       help="Show the plan without uploading.")
    sub.add_parser("status", help="Show setup, next slots and queue.")
    sub.add_parser("analytics", help="Save a daily snapshot of the latest 100 videos.")
    sub.add_parser("install-cron", help="Run 'run' every 30 minutes with cron.")
    sub.add_parser("uninstall-cron", help="Remove the cron job.")

    args = parser.parse_args(argv)
    if not args.cmd:
        parser.print_help()
        return 0
    try:
        if args.cmd == "auth":
            do_auth()
        elif args.cmd == "run":
            cmd_run(dry_run=args.dry_run)
        elif args.cmd == "status":
            cmd_status()
        elif args.cmd == "analytics":
            cmd_analytics()
        elif args.cmd == "install-cron":
            cmd_install_cron()
        elif args.cmd == "uninstall-cron":
            cmd_uninstall_cron()
    except ChannelError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
