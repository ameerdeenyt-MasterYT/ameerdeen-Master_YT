#!/usr/bin/env python3
"""Legal, royalty-free phonk tracks for the Master_YT PC edits.

Every track here is Creative Commons Attribution (CC BY 3.0 or 4.0) or CC0 1.0:
- free for commercial and non-commercial use (YouTube Shorts included);
- no login, no payment, no account;
- the artist, the license and the source link go in the video description.

Sources:
- Internet Archive (Jamendo catalog): Moonwalk, palaguna, podnebo prod. and D-Forest.
- ccMixter: SkyeJordan phonk tracks (instrumental).
- Free Music Archive: HoliznaCC0 phonk tracks (CC0 1.0).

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
ALLOWED_HOSTS = ("archive.org", "ccmixter.org", "freemusicarchive.org", "files.freemusicarchive.org", "www.free-stock-music.com")
MIN_BYTES = 300 * 1024
MAX_BYTES = 16 * 1024 * 1024
TIMEOUT = 45
SEGMENT_SECONDS = 40
UA = "MasterYT-phonk-fetch/1.0 (https://github.com/ameerdeenyt-MasterYT/ameerdeen-Master_YT)"

CC_BY_3 = "https://creativecommons.org/licenses/by/3.0/"
CC_BY_4 = "https://creativecommons.org/licenses/by/4.0/"
CC0_1 = "https://creativecommons.org/publicdomain/zero/1.0/"


def _ia(item: str, filename: str) -> str:
    return f"https://archive.org/download/{item}/" + urllib.parse.quote(filename, safe="")


def _cc(user: str, filename: str) -> str:
    return f"https://ccmixter.org/content/{user}/" + urllib.parse.quote(filename, safe="")


def _fma(file_id: str) -> str:
    return f"https://files.freemusicarchive.org/storage-freemusicarchive-org/tracks/{file_id}.mp3"


def _fsm(rel: str) -> str:
    return f"https://www.free-stock-music.com/music/{rel}"


# Only CC BY 3.0 / 4.0 or CC0 1.0 tracks with a public direct MP3 download are listed.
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
    {
        "id": "moonwalk_the_drum", "title": "The Drum", "artist": "Moonwalk",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/525513",
        "url": _ia("jamendo-525513", "01-2037734-Moonwalk-The Drum _Piano Hip-Hop Beat_.mp3"),
    },
    {
        "id": "moonwalk_heartbeat", "title": "Heartbeat", "artist": "Moonwalk",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/525516",
        "url": _ia("jamendo-525516", "01-2037731-Moonwalk-Heartbeat _Piano Hip-Hop Beat_.mp3"),
    },
    {
        "id": "palaguna_nrg", "title": "nrg", "artist": "palaguna",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/302912",
        "url": _ia("jamendo-302912", "01-1471582-palaguna-palaguna - nrg _Hip Hop Beat_.mp3"),
    },
    {
        "id": "palaguna_4e5", "title": "4e5", "artist": "palaguna",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/219821",
        "url": _ia("jamendo-219821", "01-1471570-palaguna-palaguna - 4e5 _Hip Hop Beat_.mp3"),
    },
    {
        "id": "palaguna_amc", "title": "amc", "artist": "palaguna",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/265525",
        "url": _ia("jamendo-265525", "01-1471574-palaguna-palaguna - amc _Hip Hop Beat_.mp3"),
    },
    {
        "id": "palaguna_gns", "title": "gns", "artist": "palaguna",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/292039",
        "url": _ia("jamendo-292039", "01-1471579-palaguna-palaguna - gns _Hip Hop Beat_.mp3"),
    },
    {
        "id": "palaguna_afg", "title": "afg", "artist": "palaguna",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/257799",
        "url": _ia("jamendo-257799", "01-1471573-palaguna-palaguna - afg _Hip Hop Beat_.mp3"),
    },
    {
        "id": "palaguna_f0f", "title": "f0f", "artist": "palaguna",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/282994",
        "url": _ia("jamendo-282994", "01-1471577-palaguna-palaguna - f0f _Hip Hop Bea_.mp3"),
    },
    {
        "id": "podnebo_raail", "title": "Raail", "artist": "podnebo prod.",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/374259",
        "url": _ia("jamendo-374259", "01-1576129-podnebo prod.-podnebo prod. - Raail _ FREE TYPE BEAT _ 2018 _ FULL _ 141bpm.mp3"),
    },
    {
        "id": "podnebo_wonderland", "title": "Wonderland", "artist": "podnebo prod.",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/379150",
        "url": _ia("jamendo-379150", "01-1587405-podnebo prod.-podnebo prod. - Wonderland _ FREE TYPE BEAT _ 2018 _ FULL _ 100bpm.mp3"),
    },
    {
        "id": "podnebo_opportunity", "title": "OPPORTUNITY", "artist": "podnebo prod.",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/380999",
        "url": _ia("jamendo-380999", "01-1593095-podnebo prod.-podnebo prod. - OPPORTUNITY _ FREE TYPE BEAT _ 2018 _ FULL _ 170bpm.mp3"),
    },
    {
        "id": "podnebo_rumbia", "title": "RUMBIA", "artist": "podnebo prod.",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/382383",
        "url": _ia("jamendo-382383", "01-1597047-podnebo prod.-podnebo prod. - RUMBIA _ FREE TYPE BEAT _ 2018 _ FULL _ 80bpm.mp3"),
    },
    {
        "id": "podnebo_hjugo", "title": "HJUGO", "artist": "podnebo prod.",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/386480",
        "url": _ia("jamendo-386480", "01-1613470-podnebo prod.-podnebo prod. - HJUGO _ FREE TYPE BEAT _ 2019 _ FULL _ 125bpm.mp3"),
    },
    {
        "id": "podnebo_strangers", "title": "strangers", "artist": "podnebo prod.",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/393511",
        "url": _ia("jamendo-393511", "01-1636461-podnebo prod.-podnebo prod. - strangers _ FREE TYPE BEAT _ 2019 _ FULL _ 140bpm.mp3"),
    },
    {
        "id": "podnebo_overlay", "title": "OVERLAY", "artist": "podnebo prod.",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/352746",
        "url": _ia("jamendo-352746", "01-1547995-podnebo prod.-podnebo prod. - OVERLAY _ FREE BEAT _ 2018 _ FULL _ 95bpm.mp3"),
    },
    {
        "id": "podnebo_spark", "title": "spark", "artist": "podnebo prod.",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/354470",
        "url": _ia("jamendo-354470", "01-1547998-podnebo prod.-podnebo prod. - spark _ FREE BEAT _ 2018 _ FULL _ 96bpm.mp3"),
    },
    {
        "id": "podnebo_lee", "title": "Lee", "artist": "podnebo prod.",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/390511",
        "url": _ia("jamendo-390511", "01-1622377-podnebo prod.-podnebo prod. - Lee _ FREE TYPE BEAT _ 2019 _ FULL _ 112bpm.mp3"),
    },
    {
        "id": "podnebo_swan_song", "title": "a swan song", "artist": "podnebo prod.",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/391232",
        "url": _ia("jamendo-391232", "01-1623098-podnebo prod.-podnebo prod. - a swan song _ FREE TYPE BEAT _ 2019 _ FULL _ 110bpm.mp3"),
    },
    {
        "id": "podnebo_naiveer", "title": "NAIVEER", "artist": "podnebo prod.",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/393726",
        "url": _ia("jamendo-393726", "01-1640675-podnebo prod.-podnebo prod. - NAIVEER _ FREE TYPE BEAT _ 2019 _ FULL _ 125bpm.mp3"),
    },
    {
        "id": "podnebo_fantasy", "title": "fantasy", "artist": "podnebo prod.",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/398460",
        "url": _ia("jamendo-398460", "01-1688554-podnebo prod.-podnebo prod. - fantasy _ FREE TYPE BEAT _ 2019 _ FULL _ 160bpm.mp3"),
    },
    {
        "id": "podnebo_end_game", "title": "End Game", "artist": "podnebo prod.",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Internet Archive (Jamendo catalog)",
        "page": "https://www.jamendo.com/album/390753",
        "url": _ia("jamendo-390753", "01-1622652-podnebo prod.-podnebo prod. - End Game _ FREE TYPE BEAT _ 2019 _ FULL _ 120bpm.mp3"),
    },
    {
        "id": "skye_santa_fright_night", "title": "Santa's Fright Night", "artist": "SkyeJordan",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "ccMixter", "page": "https://ccmixter.org/files/SkyeJordan/65788",
        "url": _cc("SkyeJordan", "SkyeJordan_-_Santa_s_Fright_Night.mp3"),
    },
    {
        "id": "holizna_only_human", "title": "ONLY HUMAN", "artist": "HoliznaCC0",
        "license": "CC0 1.0", "license_url": CC0_1,
        "source": "Free Music Archive",
        "page": "https://freemusicarchive.org/music/holiznacc0/phonk-aura-farming/only-human/",
        "url": _fma("M6MKtfnlAnG7z5uPWmlvc2U2rWtcF1HQBp3cQcqZ"),
    },
    {
        "id": "holizna_re_adusjtment", "title": "Re Adusjtment", "artist": "HoliznaCC0",
        "license": "CC0 1.0", "license_url": CC0_1,
        "source": "Free Music Archive",
        "page": "https://freemusicarchive.org/music/holiznacc0/phonk-aura-farming/re-adusjtment/",
        "url": _fma("rx2RMiReA4ESDaVvxdzbeIPowLcyK1bxhhL2s7Pg"),
    },
    {
        "id": "holizna_pantheon", "title": "Pantheon", "artist": "HoliznaCC0",
        "license": "CC0 1.0", "license_url": CC0_1,
        "source": "Free Music Archive",
        "page": "https://freemusicarchive.org/music/holiznacc0/phonk-aura-farming/pantheon/",
        "url": _fma("15yiCDxLujj0mWw7LZHHsSxb33E1qfdAHyzoTqPB"),
    },
    {
        "id": "holizna_phonk_remix", "title": "Phonk Remix", "artist": "HoliznaCC0",
        "license": "CC0 1.0", "license_url": CC0_1,
        "source": "Free Music Archive",
        "page": "https://freemusicarchive.org/music/holiznacc0/phonk-aura-farming/phonk-remix/",
        "url": _fma("QO9oU2v7nw6P5fgYRO5ORPKLnygxqRHyqs9cKXPK"),
    },
    {
        "id": "holizna_phonk_ish", "title": "Phonk ish", "artist": "HoliznaCC0",
        "license": "CC0 1.0", "license_url": CC0_1,
        "source": "Free Music Archive",
        "page": "https://freemusicarchive.org/music/holiznacc0/phonk-aura-farming/phonk-ish/",
        "url": _fma("RLX0u2cmWIjC0KerQHMzbWSILeGhWLIkxWorpbeQ"),
    },
    {
        "id": "alex_phonk_execution", "title": "Phonk Execution", "artist": "Alex-Productions",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Free Stock Music",
        "page": "https://www.free-stock-music.com/alex-productions-phonk-execution.html",
        "url": _fsm("alex-productions/mp3/alex-productions-phonk-execution.mp3"),
    },
    {
        "id": "alex_metaphonk", "title": "Metaphonk", "artist": "Alex-Productions",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Free Stock Music",
        "page": "https://www.free-stock-music.com/alex-productions-metaphonk.html",
        "url": _fsm("alex-productions/mp3/alex-productions-metaphonk.mp3"),
    },
    {
        "id": "alex_brazilian_phonk", "title": "Brazilian Phonk", "artist": "Alex-Productions",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Free Stock Music",
        "page": "https://www.free-stock-music.com/alex-productions-brazilian-phonk.html",
        "url": _fsm("alex-productions/mp3/alex-productions-brazilian-phonk.mp3"),
    },
    {
        "id": "alex_fury", "title": "Fury", "artist": "Alex-Productions",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Free Stock Music",
        "page": "https://www.free-stock-music.com/alex-productions-fury.html",
        "url": _fsm("alex-productions/mp3/alex-productions-fury.mp3"),
    },
    {
        "id": "alex_slay", "title": "SLAY", "artist": "Alex-Productions",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Free Stock Music",
        "page": "https://www.free-stock-music.com/alex-productions-slay.html",
        "url": _fsm("alex-productions/mp3/alex-productions-slay.mp3"),
    },
    {
        "id": "alex_badly", "title": "Badly", "artist": "Alex-Productions",
        "license": "CC BY 3.0", "license_url": CC_BY_3,
        "source": "Free Stock Music",
        "page": "https://www.free-stock-music.com/alex-productions-badly.html",
        "url": _fsm("alex-productions/mp3/alex-productions-badly.mp3"),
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
    if "freemusicarchive.org" in url or "free-stock-music.com" in url:
        # These file hosts expect a normal browser request with a referer.
        headers["User-Agent"] = (
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
        )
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


def _onset_envelope(path: Path, ffmpeg: str, seconds: float = 32.0):
    """Return the positive onset strength per frame and the frames per second."""
    try:
        proc = subprocess.run(
            [ffmpeg, "-v", "error", "-t", f"{seconds:.0f}", "-i", str(path),
             "-ac", "1", "-ar", "11025", "-f", "s16le", "-"],
            capture_output=True, timeout=60,
        )
    except Exception:
        return [], 0.0
    if proc.returncode != 0 or len(proc.stdout) < 22050 * 4:
        return [], 0.0
    samples = array.array("h")
    samples.frombytes(proc.stdout[: len(proc.stdout) // 2 * 2])
    sr, win, hop = 11025, 512, 128
    env = []
    for start in range(0, len(samples) - win, hop):
        chunk = samples[start:start + win]
        env.append(float(sum(x * x for x in chunk)))
    lg = [math.log(e + 1.0) for e in env]
    on = [0.0] * len(lg)
    for i in range(1, len(lg)):
        d = lg[i] - lg[i - 1]
        if d > 0.0:
            on[i] = d
    return on, sr / hop


def _acf(on: list[float], lag: float) -> float:
    """Normalized autocorrelation of the onset envelope at a fractional lag."""
    li = int(lag)
    if li < 1 or li + 2 >= len(on):
        return 0.0
    fr = lag - li
    n = len(on) - li - 1
    num = da = db = 0.0
    for i in range(n):
        a = on[i]
        b = on[i + li] * (1.0 - fr) + on[i + li + 1] * fr
        num += a * b
        da += a * a
        db += b * b
    return num / math.sqrt(max(1e-12, da * db))


def _beat_pulse(on: list[float], fps: float, bpm: float) -> float:
    """How well the onset envelope repeats at this tempo (1, 2 and 3 beats)."""
    p = fps * 60.0 / bpm
    return _acf(on, p) + 0.5 * _acf(on, 2.0 * p) + 0.25 * _acf(on, 3.0 * p)


def _grid_fit(on: list[float], fps: float, bpm: float, nph: int = 48):
    """Best mean onset strength on a beat grid of this tempo, and its phase."""
    period = fps * 60.0 / bpm
    n = len(on)
    best_v, best_ph = -1.0, 0.0
    for k in range(nph):
        x = k * period / nph
        s = 0.0
        c = 0
        while x < n - 1:
            i = int(x)
            f = x - i
            s += on[i] * (1.0 - f) + on[i + 1] * f
            c += 1
            x += period
        if c >= 6:
            v = s / c
            if v > best_v:
                best_v, best_ph = v, k * period / nph
    return best_v, best_ph / fps


def _phase_score(on: list[float], fps: float, bpm: float, phase: float) -> float:
    period = fps * 60.0 / bpm
    n = len(on)
    x = phase * fps
    s = 0.0
    c = 0
    while x < n - 1:
        i = int(x)
        f = x - i
        s += on[i] * (1.0 - f) + on[i + 1] * f
        c += 1
        x += period
    return s / max(1, c)


def estimate_beat(path: Path, ffmpeg: str, seconds: float = 32.0) -> tuple[float, float]:
    """Find the beat tempo in BPM and the time of the first beat in seconds.

    The tempo must both repeat in the onset autocorrelation and put real
    onsets on the grid points. A doubled tempo shares the same grid, so the
    score compares them and keeps the pulse with the strongest hits. This
    stops a slow beat from being reported as 119-120 BPM.
    """
    try:
        on, fps = _onset_envelope(path, ffmpeg, seconds)
        if len(on) < 400 or fps <= 0.0:
            return 0.0, 0.0
        mean = sum(on) / len(on)
        centred = [v - mean for v in on]
        cands = []
        for k in range(1, 312):  # 45.5 to 200.0 BPM, step 0.5
            bpm = 45.0 + 0.5 * k
            cands.append((_beat_pulse(centred, fps, bpm), bpm))
        cands.sort(reverse=True)
        picked = []
        for a, bpm in cands:
            if all(abs(bpm - q[1]) > 6.0 for q in picked):
                picked.append((a, bpm))
            if len(picked) >= 6:
                break
        best_score, best_bpm, best_phase = 0.0, 0.0, 0.0
        for a0, b0 in picked:
            a, b = a0, b0
            for k in range(-15, 16):
                bb = b0 + 0.1 * k
                aa = _beat_pulse(centred, fps, bb)
                if aa > a:
                    a, b = aa, bb
            g, phase = _grid_fit(on, fps, b)
            gb = b
            for k in range(-12, 13):
                bb = b + 0.05 * k
                v, p = _grid_fit(on, fps, bb, nph=64)
                if v > g:
                    g, gb, phase = v, bb, p
            score = a * g
            if score > best_score:
                best_score, best_bpm, best_phase = score, gb, phase
        if best_score <= 0.0:
            return 0.0, 0.0
        period = 60.0 / best_bpm
        bs = _phase_score(on, fps, best_bpm, best_phase)
        for k in range(-12, 13):
            p2 = (best_phase + 0.008 * k) % period
            v = _phase_score(on, fps, best_bpm, p2)
            if v > bs:
                bs, best_phase = v, p2
        return float(best_bpm), float(best_phase)
    except Exception:
        return 0.0, 0.0


def _trim_segment(raw: Path, out: Path, ffmpeg: str, start: float) -> bool:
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


def fetch_track(work: Path, seq: int, log=print, avoid=None) -> dict | None:
    """Download and prepare one CC BY phonk track, or return None on any failure.

    Rotation: seq 1 uses track 1, seq 2 uses track 2, and so on, so back-to-back
    edits never share a track. Tracks in `avoid` (already used today) are skipped.
    Every full cycle moves the 40-second cut to a new start point, so repeat
    uses sound different.
    """
    try:
        n = int(seq)
    except (TypeError, ValueError):
        n = 0
    idx = abs(n - 1) % len(TRACKS)
    cycle = abs(n - 1) // len(TRACKS)
    avoid_ids = {str(t) for t in (avoid or ())}
    if avoid_ids:
        found = False
        for step in range(len(TRACKS)):
            cand = (idx + step) % len(TRACKS)
            if TRACKS[cand]["id"] not in avoid_ids:
                idx = cand
                found = True
                break
        if not found:
            cycle += 1  # every track was used today: move to a new cut point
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
        bpm, phase = 0.0, 0.0
        base = float((cycle * 11) % 30)
        start = base
        if ffmpeg and _trim_segment(raw, out, ffmpeg, base):
            bpm, phase = estimate_beat(out, ffmpeg)
            if bpm > 0.0:
                # Start the cut on a real beat so every scene cut is on beat.
                period = 60.0 / bpm
                if 0.02 < phase < period - 0.02:
                    shifted = round(base + phase, 3)
                    if _trim_segment(raw, out, ffmpeg, shifted):
                        start = shifted
                        b2, p2 = estimate_beat(out, ffmpeg)
                        if b2 > 0.0:
                            bpm, phase = b2, p2
        else:
            shutil.copyfile(raw, out)
            if ffmpeg:
                bpm, phase = estimate_beat(raw, ffmpeg)
        if not 45.0 <= bpm <= 205.0:
            bpm, phase = 120.0, 0.0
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
            f"from {result['source']} • cut starts at {start:g}s"
        )
        return result
    except Exception as exc:
        log(f"Legal phonk download skipped ({track['id']}: {exc}); using the made phonk beat.")
        return None
