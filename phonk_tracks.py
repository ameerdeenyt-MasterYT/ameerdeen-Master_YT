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
SR = 11025
WIN = 512
HOP = 128
FPS = SR / HOP
# The first frame that sees a hit starts WIN samples before the hit, so an
# onset time maps to a real audio time about (WIN - HOP / 2) / SR later.
ONSET_LATENCY = (WIN - HOP / 2.0) / SR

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


def _onset_envelope(path: Path, ffmpeg: str, seconds: float = 32.0, low: bool = False):
    """Return the positive onset strength per frame and the frames per second.

    low=True keeps only the bass and kick frequencies (two 150 Hz low-pass
    filters), so hats and bright plucks do not pull the tempo to double time.
    """
    cmd = [ffmpeg, "-v", "error", "-t", f"{seconds:.0f}", "-i", str(path)]
    if low:
        cmd += ["-af", "lowpass=f=150:p=2,lowpass=f=150:p=2"]
    cmd += ["-ac", "1", "-ar", str(SR), "-f", "s16le", "-"]
    try:
        proc = subprocess.run(cmd, capture_output=True, timeout=60)
    except Exception:
        return [], 0.0
    if proc.returncode != 0 or len(proc.stdout) < SR * 4:
        return [], 0.0
    samples = array.array("h")
    samples.frombytes(proc.stdout[: len(proc.stdout) // 2 * 2])
    env = []
    for start in range(0, len(samples) - WIN, HOP):
        chunk = samples[start:start + WIN]
        env.append(float(sum(x * x for x in chunk)))
    lg = [math.log(e + 1.0) for e in env]
    on = [0.0] * len(lg)
    for i in range(1, len(lg)):
        d = lg[i] - lg[i - 1]
        if d > 0.0:
            on[i] = d
    return on, float(FPS)


def scene_beats(bpm: float) -> tuple[int, int]:
    """Beats for the hook/outro scene and for each part.

    Each scene uses an even number of beats so every cut lands on the same
    accent in 4/4 music (an odd count hits a weak beat every other cut).
    Parts stay near 1.5 to 2 seconds. Very slow beats use 1 beat per part
    to keep the video at 17 to 30 seconds; fast beats get a longer hook.
    """
    beat = 60.0 / float(bpm)

    def even_beats(seconds: float) -> int:
        n = seconds / beat
        # nearest even count; exact .5 ties round down (shorter scene)
        return 2 * max(1, int(n / 2.0 + 0.5 - 1e-9))

    part_beats = even_beats(1.5)
    edge_beats = even_beats(2.0)
    while (2 * edge_beats + 10 * part_beats) * beat > 30.0 and part_beats > 1:
        part_beats = 1 if part_beats <= 2 else part_beats - 2
    while (2 * edge_beats + 10 * part_beats) * beat < 17.0 and edge_beats < 16:
        edge_beats += 2
    return edge_beats, part_beats


def _ref_level(on: list[float], q: float = 0.95) -> float:
    return max(sorted(on)[min(len(on) - 1, int(q * len(on)))], 1e-6)


def _clean_onsets(on: list[float], fps: float) -> list[float]:
    """Drop the startup transient and cap huge peaks so one hit cannot win."""
    if not on:
        return []
    lim = 3.0 * _ref_level(on, 0.92)
    skip = int(0.30 * fps)
    return [0.0 if i < skip else (v if v < lim else lim) for i, v in enumerate(on)]


def _onset_acf(on: list[float], lag: float) -> float:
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


def _pulse_score(on: list[float], fps: float, bpm: float) -> float:
    p = fps * 60.0 / bpm
    return _onset_acf(on, p) + 0.5 * _onset_acf(on, 2 * p) + 0.25 * _onset_acf(on, 3 * p)


def _grid_points(on: list[float], fps: float, bpm: float, phase: float, rad: int = 1):
    """Onset strength near each beat of a grid (local max within rad frames)."""
    period = fps * 60.0 / bpm
    n = len(on)
    x = phase * fps
    vals = []
    while x < n - 1:
        i = int(x)
        v = 0.0
        for j in range(i - rad, i + rad + 1):
            if 1 <= j < n - 1 and on[j] > v:
                v = on[j]
        vals.append(v)
        x += period
    return vals


def _grid_score(on: list[float], fps: float, bpm: float, phase: float, ref: float):
    """(mean onset, weak fraction, score) for beats at this tempo and phase."""
    vals = _grid_points(on, fps, bpm, phase)
    if len(vals) < 4:
        return None
    m = len(vals)
    mean = sum(vals) / m
    weak = sum(1 for v in vals if v < 0.25 * ref) / m
    return mean, weak, mean * (1.0 - weak)


def _best_grid(on: list[float], fps: float, bpm: float, ref: float, nph: int = 48):
    period = 60.0 / bpm
    best = None
    for k in range(nph):
        ph = k * period / nph
        r = _grid_score(on, fps, bpm, ph, ref)
        if r and (best is None or r[2] > best[2]):
            best = (r[0], r[1], r[2], ph)
    return best


def _cut_alignment(on: list[float], fps: float, bpm: float, phase: float, ref: float) -> float:
    """Score the real cut times of an edit (hook, 10 parts, outro) on beats.

    Returns 0..1: mean capped onset strength at the cuts, times
    (1 - weak fraction) squared, so a few huge hits cannot hide silent cuts.
    """
    period = 60.0 / bpm
    edge, part = scene_beats(bpm)
    offsets = [edge]
    for _ in range(10):
        offsets.append(offsets[-1] + part)
    offsets.append(offsets[-1] + edge)
    n = len(on)
    if phase + offsets[-1] * period > (n - 3) / fps:
        return 0.0
    vals = []
    for off in offsets:
        k = int(round((phase + off * period) * fps))
        v = 0.0
        for j in range(k - 3, k + 4):
            if 1 <= j < n - 1 and on[j] > v:
                v = on[j]
        vals.append(v)
    m = len(vals)
    norm = sum(min(v / ref, 1.0) for v in vals) / m
    weak = sum(1 for v in vals if v < 0.25 * ref) / m
    return norm * (1.0 - weak) ** 2


def _best_cut_window(on: list[float], fps: float, bpm: float, phase: float, ref: float):
    """Best edit start among beat-aligned shifts by one scene.

    Returns (cut score, shift count). Shifting by a whole hook keeps the beat
    phase and the cuts on the same accent, but can skip a quiet intro.
    """
    period = 60.0 / bpm
    edge, part = scene_beats(bpm)
    n = len(on)
    best = (0.0, 0)
    for m in range(6):
        p2 = phase + m * part * period
        if p2 + (2 * edge + 10 * part) * period > (n - 3) / fps:
            break
        c = _cut_alignment(on, fps, bpm, p2, ref)
        if c > best[0]:
            best = (c, m)
    return best


def estimate_beat(path: Path, ffmpeg: str, seconds: float = 40.0) -> tuple[float, float]:
    """Find the beat tempo in BPM and the time of a real beat in seconds.

    Candidates come from both the full band and the bass/kick band, so hats
    do not hide the beat. Each candidate is scored by how well every beat
    hits an onset, plus a periodicity (autocorrelation) term, and half-time
    tempos are rejected when a normal dance tempo (100-160 BPM) is close.
    The beat phase and the edit start are then chosen so the 12 real scene
    cuts of an edit (hook, 10 parts, outro) hit strong onsets, and a fine
    tempo pass keeps all 12 cuts tight over the whole edit. The returned
    beat time is the audio time, corrected for the onset delay.
    """
    try:
        on_full, fps = _onset_envelope(path, ffmpeg, seconds, low=False)
        on_low, fps_low = _onset_envelope(path, ffmpeg, seconds, low=True)
        if len(on_full) < 400 or fps <= 0.0:
            return 0.0, 0.0
        on = _clean_onsets(on_full, fps)
        if len(on_low) < 400 or fps_low <= 0.0:
            onl = on
        else:
            onl = _clean_onsets(on_low, fps)
        ref_full = _ref_level(on, 0.95)
        ref_low = _ref_level(onl, 0.95)
        cut_ref = _ref_level(on, 0.97)

        # 1. coarse scan: grid score of the full band and the bass/kick band
        rows = []
        bpm = 45.0
        while bpm <= 205.0:
            g = _best_grid(on, fps, bpm, ref_full, nph=24)
            gl = _best_grid(onl, fps, bpm, ref_low, nph=24)
            if g and gl:
                rows.append((g[2] + 0.6 * gl[2], bpm))
            bpm += 0.5
        rows.sort(reverse=True)
        cands = []
        for _sc, b in rows:
            if all(abs(b - q) > 3.0 for q in cands):
                cands.append(b)
            if len(cands) >= 12:
                break

        # 2. refine each candidate, then add the periodicity (ACF) term
        refined = []
        for b0 in cands:
            best = None
            for k in range(-10, 11):
                b = b0 + 0.05 * k
                if not 45.0 <= b <= 205.0:
                    continue
                g = _best_grid(on, fps, b, ref_full, nph=24)
                gl = _best_grid(onl, fps, b, ref_low, nph=24)
                if not (g and gl):
                    continue
                sc = g[2] + 0.6 * gl[2]
                if best is None or sc > best[0]:
                    best = (sc, b)
            if not best:
                continue
            s0, b = best
            for k in range(-5, 6):
                bb = b + 0.01 * k
                if not 45.0 <= bb <= 205.0:
                    continue
                g = _best_grid(on, fps, bb, ref_full, nph=48)
                gl = _best_grid(onl, fps, bb, ref_low, nph=48)
                if not (g and gl):
                    continue
                sc = g[2] + 0.6 * gl[2]
                if sc > s0:
                    s0, b = sc, bb
            g = _best_grid(on, fps, b, ref_full, nph=48)
            gl = _best_grid(onl, fps, b, ref_low, nph=48)
            if not (g and gl):
                continue
            P = max(0.0, _pulse_score(on, fps, b))
            Pl = max(0.0, _pulse_score(onl, fps, b))
            refined.append((g[2] + 0.6 * gl[2] + 0.25 * P + 0.20 * Pl, b))
        if not refined:
            return 0.0, 0.0
        refined.sort(reverse=True)
        best_total = refined[0][0]
        # Half/double-time tempos tie on beats. Prefer the normal dance range
        # when one of its candidates is close to the top score.
        near = [r for r in refined
                if r[0] >= 0.70 * best_total and 100.0 <= r[1] <= 160.0]
        bpm = (max(near) if near else refined[0])[1]

        # 3. phase and start: cut alignment picks the beat, grid breaks ties
        period = 60.0 / bpm
        best = None
        for k in range(96):
            ph = k * period / 96.0
            rg = _grid_score(on, fps, bpm, ph, ref_full)
            rgl = _grid_score(onl, fps, bpm, ph, ref_low)
            if not (rg and rgl):
                continue
            gs = rg[2] + 0.6 * rgl[2]
            cn, m = _best_cut_window(on, fps, bpm, ph, cut_ref)
            sc = 0.3 * gs + cn
            if best is None or sc > best[0]:
                best = (sc, ph, m, gs, cn)
        if best is None:
            return 0.0, 0.0
        sc, ph, m, gs, cn = best

        # 4. fine tempo pass: keep the 12 cuts tight over the whole edit
        def eval_at(b: float, p0: float):
            rg = _grid_score(on, fps, b, p0, ref_full)
            rgl = _grid_score(onl, fps, b, p0, ref_low)
            if not (rg and rgl):
                return None
            gval = rg[2] + 0.6 * rgl[2]
            cnv, mv = _best_cut_window(on, fps, b, p0, cut_ref)
            return 0.3 * gval + cnv, mv, gval, cnv

        for step, span in ((0.02, 6), (0.005, 2)):
            base = (bpm, ph, m)
            for k in range(-span, span + 1):
                if step == 0.02 and k == 0:
                    continue
                b = base[0] + step * k
                if not 45.0 <= b <= 205.0:
                    continue
                t = 60.0 / b
                for j in (0, -1, 1):
                    p0 = (base[1] + j * 0.011) % t
                    r = eval_at(b, p0)
                    if r and r[0] > sc:
                        sc, bpm, ph, m, gs, cn = r[0], b, p0, r[1], r[2], r[3]
        part_beats = scene_beats(bpm)[1]
        first_beat = ph + m * part_beats * 60.0 / bpm + ONSET_LATENCY
        return float(bpm), float(first_beat)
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
            if bpm > 0.0 and phase > 0.02:
                # Start the cut on a real, strong beat so every scene cut is
                # on beat. Keep the same tempo: a second estimate can flip
                # to half/double time and slide the cuts off the beat.
                shifted = round(base + phase, 3)
                if _trim_segment(raw, out, ffmpeg, shifted):
                    start = shifted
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
