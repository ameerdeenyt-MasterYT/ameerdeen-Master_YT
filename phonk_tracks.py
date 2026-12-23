#!/usr/bin/env python3
"""Legal, royalty-free phonk tracks for the Master_YT PC edits.

Every track here is Creative Commons Attribution (CC BY 3.0 or 4.0):
- free for commercial and non-commercial use (YouTube Shorts included);
- no login, no payment, no account;
- the artist, the license and the source link go in the video description.

Sources:
- Internet Archive (Jamendo catalog): Moonwalk phonk beats, D-Forest.
- ccMixter: SkyeJordan phonk tracks (instrumental).

The cloud job downloads one track per PC edit, checks the MP3, trims a fresh
40-second part (a new start point on each repeat) and estimates its BPM so the
edit cuts on the beat. If anything fails, fetch_track() returns None and the
caller falls back to the made phonk beat (write_phonk).
"""

from __future__ import annotations

import array
import math
import shutil
import subprocess
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

CACHE_DIR = Path(tempfile.gettempdir()) / "masteryt_phonk_tracks"
ALLOWED_HOSTS = ("archive.org", "ccmixter.org")
MIN_BYTES = 300 * 1024
MAX_BYTES = 16 * 1024 * 1024
TIMEOUT = 45
SEGMENT_SECONDS = 40
UA = "MasterYT-phonk-fetch/1.0 (https://github.com/ameerdeenyt-MasterYT/ameerdeen-Master_YT)"

CC_BY_3 = "https://creativecommons.org/licenses/by/3.0/"
CC_BY_4 = "https://creativecommons.org/licenses/by/4.0/"


def _ia(item: str, filename: str) -> str:
    return f"https://archive.org/download/{item}/" + urllib.parse.quote(filename, safe="")


def _cc(user: str, filename: str) -> str:
    return f"https://ccmixter.org/content/{user}/" + urllib.parse.quote(filename, safe="")


# Only CC BY 3.0 / 4.0 tracks with a public direct MP3 download are listed.
# Never add tracks that are NC (non-commercial), ND (no derivatives), unknown,
# or that look like re-uploads of commercial songs.
TRACKS = [
    {
        "id": "moonwalk_low_slow", "title": "Low & Slow", "artist": "Moonwalk",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/525521",
        "url": _ia("jamendo-525521", "01-2037724-Moonwalk-Low _amp_ Slow _Phonk Hip-Hop Beat_.mp3"),
    },
    {
        "id": "skye_binding_curse", "title": "Binding Curse", "artist": "SkyeJordan",
        "license": "CC BY 4.0", "license_url": CC_BY_4,
        "source": "ccMixter", "page": "https://ccmixter.org/files/SkyeJordan/68879",
        "url": _cc("SkyeJordan", "SkyeJordan_-_Binding_Curse.mp3"),
    },
    {
        "id": "moonwalk_tokio_drift", "title": "Tokio Drift", "artist": "Moonwalk",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/525524",
        "url": _ia("jamendo-525524", "01-2037726-Moonwalk-Tokio Drift _Phonk Hip-Hop Beat_.mp3"),
    },
    {
        "id": "moonwalk_grillz_gold", "title": "Grillz & Gold", "artist": "Moonwalk",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/525522",
        "url": _ia("jamendo-525522", "01-2037725-Moonwalk-Grillz _amp_ Gold _Phonk Hip-Hop Beat_.mp3"),
    },
    {
        "id": "skye_shadows_noise", "title": "Shadows in the Noise", "artist": "SkyeJordan",
        "license": "CC BY 4.0", "license_url": CC_BY_4,
        "source": "ccMixter", "page": "https://ccmixter.org/files/SkyeJordan/69116",
        "url": _cc("SkyeJordan", "SkyeJordan_-_Shadows_in_the_Noise.mp3"),
    },
    {
        "id": "moonwalk_808_cognac", "title": "808s & Cognac", "artist": "Moonwalk",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/525523",
        "url": _ia("jamendo-525523", "01-2037727-Moonwalk-808s _amp_ Cognac _Phonk Hip-Hop Beat_.mp3"),
    },
    {
        "id": "moonwalk_dirty_drums", "title": "Dirty Drums", "artist": "Moonwalk",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/525527",
        "url": _ia("jamendo-525527", "01-2037728-Moonwalk-Dirty Drums _Phonk Hip-Hop Beat_.mp3"),
    },
    {
        "id": "skye_masks_silence", "title": "Between the Masks and the Silence", "artist": "SkyeJordan",
        "license": "CC BY 4.0", "license_url": CC_BY_4,
        "source": "ccMixter", "page": "https://ccmixter.org/files/SkyeJordan/68891",
        "url": _cc("SkyeJordan", "SkyeJordan_-_Between_the_Masks_and_the_Silence.mp3"),
    },
    {
        "id": "moonwalk_hazy_highways", "title": "Hazy Highways", "artist": "Moonwalk",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/525525",
        "url": _ia("jamendo-525525", "01-2037730-Moonwalk-Hazy Highways _Phonk Hip-Hop Beat_.mp3"),
    },
    {
        "id": "moonwalk_leanin_meanin", "title": "Leanin' & Meanin'", "artist": "Moonwalk",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/525526",
        "url": _ia("jamendo-525526", "01-2037729-Moonwalk-Leanin_#039_ _amp_ Meanin_#039_ _Phonk Hip-Hop Beat_.mp3"),
    },
    {
        "id": "dforest_dr_livesey", "title": "Dr Livesey Phonk", "artist": "D-Forest",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/523891",
        "url": _ia("jamendo-523891", "01-2037997-D-Forest-Dr Livesey Phonk.mp3"),
    },
    {
        "id": "skye_red_eyed_beast", "title": "Red Eyed Beast", "artist": "SkyeJordan",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "ccMixter", "page": "https://ccmixter.org/files/SkyeJordan/64884",
        "url": _cc("SkyeJordan", "SkyeJordan_-_Red_Eyed_Beast_1.mp3"),
    },
]


def credit_line(track: dict) -> str:
    return (
        f'Music: "{track["title"]}" by {track["artist"]} '
        f'({track["license"]}) — {track["license_url"]} — {track["page"]}'
    )


def _ffmpeg() -> str:
    try:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe and Path(exe).exists():
            return exe
    except Exception:
        pass
    return shutil.which("ffmpeg") or ""


def _is_mp3(path: Path) -> bool:
    try:
        if path.stat().st_size < MIN_BYTES:
            return False
        with path.open("rb") as fh:
            head = fh.read(3)
    except OSError:
        return False
    return head == b"ID3" or (len(head) >= 2 and head[0] == 0xFF and (head[1] & 0xE0) == 0xE0)


def _allowed_url(url: str) -> bool:
    try:
        parts = urllib.parse.urlsplit(url)
    except ValueError:
        return False
    return parts.scheme == "https" and parts.hostname in ALLOWED_HOSTS


def _download(track: dict, dest: Path) -> None:
    url = str(track["url"])
    if not _allowed_url(url):
        raise RuntimeError(f"host is not on the allow list: {url}")
    headers = {"User-Agent": UA}
    if "ccmixter.org" in url:
        headers["Referer"] = str(track["page"])
    req = urllib.request.Request(url, headers=headers)
    tmp = dest.with_suffix(".part")
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        if getattr(resp, "status", 200) != 200:
            raise RuntimeError(f"download status {resp.status}")
        chunks = []
        total = 0
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_BYTES:
                raise RuntimeError("file is too large")
            chunks.append(chunk)
    data = b"".join(chunks)
    if len(data) < MIN_BYTES:
        raise RuntimeError(f"file is too small ({len(data)} bytes)")
    if not (data[:3] == b"ID3" or (data[0] == 0xFF and (data[1] & 0xE0) == 0xE0)):
        raise RuntimeError("file is not an MP3")
    tmp.write_bytes(data)
    tmp.replace(dest)


def _decode_ok(path: Path, ffmpeg: str) -> bool:
    try:
        proc = subprocess.run(
            [ffmpeg, "-v", "error", "-t", "3", "-i", str(path), "-f", "null", "-"],
            capture_output=True, timeout=60,
        )
        return proc.returncode == 0
    except Exception:
        return False


def estimate_bpm(path: Path, ffmpeg: str, seconds: float = 35.0) -> float:
    """Rough tempo from the audio onset envelope (folded to 95 to 190 BPM)."""
    try:
        proc = subprocess.run(
            [ffmpeg, "-v", "error", "-t", f"{seconds:.0f}", "-i", str(path),
             "-ac", "1", "-ar", "11025", "-f", "s16le", "-"],
            capture_output=True, timeout=60,
        )
        if proc.returncode != 0 or len(proc.stdout) < 22050:
            return 0.0
        samples = array.array("h")
        samples.frombytes(proc.stdout[: len(proc.stdout) // 2 * 2])
        sr = 11025
        win, hop = 512, 128
        env = []
        for start in range(0, len(samples) - win, hop):
            chunk = samples[start:start + win]
            env.append(float(sum(x * x for x in chunk)))
        if len(env) < 200:
            return 0.0
        # Onset strength: positive change of log energy, mean removed.
        onset = [0.0] * len(env)
        for i in range(1, len(env)):
            d = math.log(env[i] + 1.0) - math.log(env[i - 1] + 1.0)
            if d > 0.0:
                onset[i] = d
        mean_on = sum(onset) / len(onset)
        onset = [v - mean_on for v in onset]
        fps = sr / hop
        n = len(onset)
        best_bpm, best_corr = 0.0, 0.0
        for k in range(251):  # 55.0 to 180.0 BPM, step 0.5
            bpm = 55.0 + 0.5 * k
            lag = fps * 60.0 / bpm
            li = int(lag)
            if li < 1 or li >= n - 10:
                continue
            frac = lag - li
            m = n - li - 1
            sxy = sx = sy = sxx = syy = 0.0
            for i in range(m):
                a = onset[i]
                b = onset[i + li] * (1.0 - frac) + onset[i + li + 1] * frac
                sxy += a * b
                sx += a
                sy += b
                sxx += a * a
                syy += b * b
            den = math.sqrt(max(1e-9, (m * sxx - sx * sx) * (m * syy - sy * sy)))
            corr = (m * sxy - sx * sy) / den if den > 0.0 else 0.0
            if corr > best_corr:
                best_bpm, best_corr = bpm, corr
        if best_corr < 0.03:
            return 0.0
        # Fold slow tempos up so the edit keeps a fast Shorts pace; the cuts
        # still land on the beat because the doubled tempo shares the grid.
        while best_bpm < 95.0:
            best_bpm *= 2.0
        return float(best_bpm)
    except Exception:
        return 0.0


def _trim_segment(raw: Path, out: Path, ffmpeg: str, start: int) -> bool:
    attempts = [
        [ffmpeg, "-y", "-loglevel", "error", "-ss", str(start), "-t", str(SEGMENT_SECONDS),
         "-i", str(raw), "-af", "loudnorm=I=-12:TP=-1.5:LRA=11",
         "-c:a", "libmp3lame", "-b:a", "192k", "-ar", "44100", str(out)],
        [ffmpeg, "-y", "-loglevel", "error", "-ss", str(start), "-t", str(SEGMENT_SECONDS),
         "-i", str(raw), "-c:a", "libmp3lame", "-b:a", "192k", "-ar", "44100", str(out)],
    ]
    for cmd in attempts:
        try:
            proc = subprocess.run(cmd, capture_output=True, timeout=120)
        except Exception:
            continue
        if proc.returncode == 0 and out.exists() and out.stat().st_size >= 100 * 1024:
            return True
    return False


def fetch_track(work: Path, seq: int, log=print) -> dict | None:
    """Download and prepare one CC BY phonk track, or return None on any failure.

    Rotation: seq 1 uses track 1, seq 2 uses track 2, and so on, so back-to-back
    edits never share a track. Every full cycle moves the 40-second cut to a
    new start point, so repeat uses sound different.
    """
    try:
        n = int(seq)
    except (TypeError, ValueError):
        n = 0
    idx = abs(n - 1) % len(TRACKS)
    cycle = abs(n - 1) // len(TRACKS)
    track = TRACKS[idx]
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        raw = CACHE_DIR / f"{track['id']}.mp3"
        if not _is_mp3(raw):
            _download(track, raw)
        if not _is_mp3(raw):
            raise RuntimeError("cached file is not a valid MP3")
        ffmpeg = _ffmpeg()
        if ffmpeg and not _decode_ok(raw, ffmpeg):
            raw.unlink(missing_ok=True)
            raise RuntimeError("download did not decode")
        out = Path(work) / f"phonk_{track['id']}.mp3"
        bpm = 0.0
        start = (cycle * 11) % 30
        if ffmpeg and _trim_segment(raw, out, ffmpeg, start):
            bpm = estimate_bpm(out, ffmpeg)
        else:
            shutil.copyfile(raw, out)
            if ffmpeg:
                bpm = estimate_bpm(raw, ffmpeg, seconds=35.0 + start)
        if not 70.0 <= bpm <= 185.0:
            bpm = 120.0
        result = {
            "id": track["id"],
            "path": out,
            "title": track["title"],
            "artist": track["artist"],
            "license": track["license"],
            "license_url": track["license_url"],
            "source": track["source"],
            "page": track["page"],
            "bpm": round(float(bpm), 1),
            "start": start,
            "credit": credit_line(track),
            "label": f'"{track["title"]}" by {track["artist"]} ({track["license"]})',
        }
        log(
            f"Legal phonk track: {result['label']} • {result['bpm']:g} BPM • "
            f"from {result['source']} • cut starts at {start}s"
        )
        return result
    except Exception as exc:
        log(f"Legal phonk download skipped ({track['id']}: {exc}); using the made phonk beat.")
        return None
