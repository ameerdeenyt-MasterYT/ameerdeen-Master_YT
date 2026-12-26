#!/usr/bin/env python3
"""FotMob research for soccer videos.

Soccer ideas are taken from recent finished matches on FotMob. Before a video is
built, the match page is read again to confirm the score and collect real match
facts: goal scorers, venue, Player of the Match and top stats.
"""

import gzip
import json
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

import studio_content

FOTMOB_HOME = "https://www.fotmob.com"
FOTMOB_SEARCH = "https://apigw.fotmob.com/searchapi/suggest"
FOTMOB_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
# Winter break rule: soccer comes only from the top 5 leagues and the three
# UEFA club competitions. All other leagues are off, so soccer pauses until
# these competitions have recent finished matches again.
FOTMOB_LEAGUES = (
    (47, "premier-league"),
    (87, "laliga"),
    (55, "serie"),
    (54, "bundesliga"),
    (53, "ligue-1"),
    (42, "champions-league"),
    (73, "europa-league"),
    (10216, "conference-league"),
)
ALLOWED_COMPETITIONS = frozenset({
    "Premier League",
    "La Liga",
    "Serie A",
    "Bundesliga",
    "Ligue 1",
    "Champions League",
    "Europa League",
    "Conference League",
})
_SLUG_COMPETITIONS = {
    "premier-league": "Premier League",
    "laliga": "La Liga",
    "serie": "Serie A",
    "bundesliga": "Bundesliga",
    "ligue-1": "Ligue 1",
    "champions-league": "Champions League",
    "europa-league": "Europa League",
    "conference-league": "Conference League",
}
RECENT_DAYS = 14
MATCHES_TTL_SECONDS = 30 * 60
_NEXT_DATA_RE = re.compile(
    r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S
)
_CACHE = {"matches_key": "", "matches_at": 0.0, "matches": [], "details": {}}


_TRUSTED_RESEARCH_DOMAINS = ("fotmob.com", "news.google.com", "youtube.com")


def _get(url, timeout=30):
    parsed = urllib.parse.urlparse(str(url or ""))
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or not any(
        host == d or host.endswith("." + d) for d in _TRUSTED_RESEARCH_DOMAINS
    ):
        raise urllib.error.URLError("Blocked untrusted research URL")
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": FOTMOB_UA,
            "Accept": "text/html,application/json,*/*",
            "Accept-Language": "en-US,en;q=0.9",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read()
        if resp.headers.get("Content-Encoding") == "gzip":
            data = gzip.decompress(data)
    return data.decode("utf-8", "replace")


def _page_props(html):
    m = _NEXT_DATA_RE.search(html or "")
    if not m:
        return {}
    try:
        data = json.loads(m.group(1))
    except (ValueError, TypeError):
        return {}
    return (data.get("props") or {}).get("pageProps") or {}


def _norm(text):
    value = unicodedata.normalize("NFKD", str(text or ""))
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    value = value.lower().replace("&", " and ")
    value = re.sub(r"[^a-z0-9]+", " ", value)
    return " ".join(value.split())


def _topic_key(text):
    return "".join(ch for ch in str(text).lower() if ch.isalnum())


def _club_for_name(name):
    """Map a FotMob team name to the canonical club name used by the studio."""
    low = _norm(name)
    if not low:
        return None
    clubs = list(studio_content.SOCCER_CLUBS)
    # Exact name or alias first, so a name like "Milan" always maps to AC Milan.
    for info in clubs:
        for alias in [info["name"]] + list(info.get("aliases", ())):
            if _norm(alias) == low:
                return info["name"]
    tokens = low.split()
    best = None
    for info in clubs:
        for alias in [info["name"]] + list(info.get("aliases", ())):
            a = _norm(alias)
            if not a:
                continue
            # A short one-word alias (for example "inter") must not grab a
            # longer different club name (for example "Inter Club d'Escaldes").
            if len(a) < 6 and len(tokens) > 2:
                continue
            if re.search(r"(?<![a-z0-9])" + re.escape(a) + r"(?![a-z0-9])", low):
                rank = (len(a), 1 if a == low else 0)
                if best is None or rank > best[0]:
                    best = (rank, info["name"])
    return best[1] if best else None


def _competition_name(raw):
    low = _norm(raw)
    if not low:
        return ""
    for name, aliases in studio_content.SOCCER_COMPETITIONS:
        if _norm(name) in low or any(_norm(a) in low for a in aliases):
            return name
    return str(raw or "").strip()


def _allowed_competition(raw):
    """Return the competition name when soccer may use it, else ""."""
    name = _competition_name(raw)
    return name if name in ALLOWED_COMPETITIONS else ""


def _parse_score(value):
    m = re.search(r"(?<!\d)(\d{1,2})\s*[-–—]\s*(\d{1,2})(?!\d)", str(value or ""))
    if not m:
        return None
    a, b = int(m.group(1)), int(m.group(2))
    if a > 30 or b > 30:
        return None
    return a, b


def _parse_utc(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def _build_idea(home, away, home_score, away_score, competition):
    score = f"{home_score}-{away_score}"
    comp = studio_content.soccer_comp_phrase(competition)
    if home_score > away_score:
        return f"{home} beat {away} {score}{comp}"
    if away_score > home_score:
        return f"{away} beat {home} {away_score}-{home_score}{comp}"
    return f"{home} and {away} drew {score}{comp}"


def _team_side_club(name):
    return _club_for_name(name)


def _fetch_league_candidates(league_id, slug, now, timeout):
    html = _get(f"{FOTMOB_HOME}/leagues/{league_id}/matches/{slug}", timeout=timeout)
    props = _page_props(html)
    competition = _competition_name(
        (props.get("details") or {}).get("name")
        or (props.get("overview") or {}).get("leagueName")
        or _SLUG_COMPETITIONS.get(slug, slug.replace("-", " "))
    )
    if competition not in ALLOWED_COMPETITIONS:
        return []
    matches = ((props.get("fixtures") or {}).get("allMatches")) or []
    out = []
    for item in matches:
        if not isinstance(item, dict):
            continue
        status = item.get("status") or {}
        if not status.get("finished") or not status.get("started"):
            continue
        if status.get("cancelled") or status.get("awarded"):
            continue
        # Skip matches decided on penalties: the match page check refuses them.
        reason = status.get("reason") or {}
        if status.get("whoLostOnPenalties"):
            continue
        if isinstance(reason, dict):
            r_short = str(reason.get("short") or "").strip().lower()
            r_key = str(reason.get("shortKey") or "").strip().lower()
            r_long = str(reason.get("long") or "").strip().lower()
            if (r_short in ("pen", "pen.", "pens", "penalties")
                    or "penalt" in r_key or "penalt" in r_long):
                continue
        elif str(reason).strip().lower() in ("pen", "pen."):
            continue
        when = _parse_utc(status.get("utcTime"))
        if not when or when > now:
            continue
        age_days = (now - when).total_seconds() / 86400.0
        if age_days > RECENT_DAYS:
            continue
        parsed_score = _parse_score(status.get("scoreStr"))
        if not parsed_score:
            continue
        home_name = (item.get("home") or {}).get("name")
        away_name = (item.get("away") or {}).get("name")
        home_club = _club_for_name(home_name) or studio_content.register_soccer_club(home_name)
        away_club = _club_for_name(away_name) or studio_content.register_soccer_club(away_name)
        if not home_club or not away_club or home_club == away_club:
            continue
        hs, as_ = parsed_score
        idea = _build_idea(home_club, away_club, hs, as_, competition)
        parsed = studio_content.parse_soccer_match(idea)
        if not parsed:
            continue
        out.append({
            "match_id": str(item.get("id") or ""),
            "home": home_name,
            "away": away_name,
            "home_club": home_club,
            "away_club": away_club,
            "home_score": hs,
            "away_score": as_,
            "date": status.get("utcTime") or "",
            "league": competition,
            "idea": idea,
            "match_type": parsed.get("match_type") or "",
            "big_team": parsed.get("big_team") or "",
            "small_team": parsed.get("small_team") or "",
            "winner": parsed.get("winner") or "",
            "loser": parsed.get("loser") or "",
            "source_url": f"{FOTMOB_HOME}/match/{item.get('id')}",
        })
    return out


def _interleave_by_big_team(items):
    buckets = {}
    for item in sorted(items, key=lambda x: x.get("date") or "", reverse=True):
        buckets.setdefault(item.get("big_team") or item.get("home_club"), []).append(item)
    order = sorted(
        buckets,
        key=lambda k: buckets[k][0].get("date") or "",
        reverse=True,
    )
    out = []
    while any(buckets[k] for k in order):
        for key in order:
            if buckets[key]:
                out.append(buckets[key].pop(0))
    return out


def _recent_candidates(timeout=30, force=False):
    now_ts = time.time()
    if (not force and _CACHE["matches"]
            and now_ts - _CACHE["matches_at"] < MATCHES_TTL_SECONDS):
        return list(_CACHE["matches"])
    now = datetime.now(timezone.utc)
    all_items = []
    seen = set()
    for league_id, slug in FOTMOB_LEAGUES:
        try:
            items = _fetch_league_candidates(league_id, slug, now, timeout)
        except (urllib.error.URLError, urllib.error.HTTPError, OSError,
                TimeoutError, ValueError) as exc:
            print(f"FotMob league {slug} fetch failed: {exc}", flush=True)
            continue
        for item in items:
            mid = item.get("match_id")
            if not mid or mid in seen:
                continue
            seen.add(mid)
            all_items.append(item)
    if not all_items:
        return []
    big_small = [x for x in all_items if x.get("match_type") == "big_small"]
    big_big = [x for x in all_items if x.get("match_type") == "big_big"]
    small_small = [x for x in all_items if x.get("match_type") == "small_small"]
    ordered = (
        _interleave_by_big_team(big_small)
        + _interleave_by_big_team(big_big)
        + _interleave_by_big_team(small_small)
    )
    _CACHE["matches"] = ordered
    _CACHE["matches_at"] = now_ts
    return list(ordered)


def recent_match_topics(limit=400, timeout=30):
    """Recent finished FotMob matches as (idea, club_index, result) tuples."""
    out = []
    seen = set()
    for item in _recent_candidates(timeout=timeout):
        idea = item.get("idea") or ""
        key = _topic_key(idea)
        if not idea or not key or key in seen:
            continue
        seen.add(key)
        winner = item.get("winner") or ""
        if winner:
            result = "win" if winner == item.get("home_club") else "loss"
        else:
            result = "draw"
        idx = next(
            (i for i, c in enumerate(studio_content.SOCCER_CLUBS)
             if c["name"] == item.get("home_club")),
            0,
        )
        out.append((idea, idx, result))
        if len(out) >= limit:
            break
    return out


def _extract_goals(props, home_club, away_club):
    content = props.get("content") or {}
    match_facts = content.get("matchFacts") or {}
    events = (match_facts.get("events") or {}).get("events") or []
    goals = []
    for ev in events:
        if not isinstance(ev, dict) or ev.get("type") != "Goal":
            continue
        if ev.get("isPenaltyShootoutEvent"):
            continue
        player = (
            ev.get("nameStr")
            or ((ev.get("player") or {}).get("name"))
            or ev.get("fullName")
            or ""
        )
        desc = str(ev.get("goalDescription") or "")
        own_goal = bool(ev.get("ownGoal")) or "own goal" in desc.lower()
        penalty = bool(ev.get("isPenalty")) or "penalty" in desc.lower()
        side = "home" if ev.get("isHome") else "away"
        team = home_club if side == "home" else away_club
        time_val = ev.get("timeStr")
        if time_val is None:
            time_val = ev.get("time")
        minute = ""
        if time_val is not None and str(time_val).strip() != "":
            minute = f"{time_val}' "
        if own_goal:
            text = f"{minute}{team} goal ({player} own goal)"
        elif penalty:
            text = f"{minute}{team} penalty ({player})"
        else:
            text = f"{minute}{team} goal ({player})"
        goals.append({
            "time": time_val,
            "player": player,
            "team": team,
            "own_goal": own_goal,
            "penalty": penalty,
            "text": text,
        })
    return goals


def _match_page_research(match_id, timeout=30):
    url = f"{FOTMOB_HOME}/match/{match_id}"
    html = _get(url, timeout=timeout)
    props = _page_props(html)
    if not props:
        return None
    general = props.get("general") or {}
    header = props.get("header") or {}
    status = header.get("status") or {}
    teams = header.get("teams") or []
    if len(teams) < 2 or not status.get("finished"):
        return None
    if status.get("cancelled") or status.get("awarded"):
        return None
    if status.get("whoLostOnPenalties"):
        return None
    when = _parse_utc(status.get("utcTime") or general.get("matchTimeUTC"))
    if not when or when > datetime.now(timezone.utc):
        return None
    home_name = (general.get("homeTeam") or {}).get("name") or teams[0].get("name") or ""
    away_name = (general.get("awayTeam") or {}).get("name") or teams[1].get("name") or ""
    home_club = _club_for_name(home_name)
    away_club = _club_for_name(away_name)
    if not home_club or not away_club or home_club == away_club:
        return None

    def team_score(name, fallback_index):
        for team in teams:
            if _norm(team.get("name")) == _norm(name):
                return team.get("score")
        return teams[fallback_index].get("score")

    hs = team_score(home_name, 0)
    as_ = team_score(away_name, 1)
    if not isinstance(hs, int) or not isinstance(as_, int):
        parsed = _parse_score(status.get("scoreStr"))
        if not parsed:
            return None
        hs, as_ = parsed
    if status.get("scoreStr"):
        confirmed = _parse_score(status.get("scoreStr"))
        if confirmed and confirmed != (hs, as_):
            return None

    competition = _competition_name(
        general.get("leagueName")
        or ((props.get("content") or {}).get("matchFacts") or {})
        .get("infoBox", {}).get("Tournament", {}).get("leagueName")
        or ""
    )
    if competition not in ALLOWED_COMPETITIONS:
        return None
    idea = _build_idea(home_club, away_club, hs, as_, competition)
    parsed_match = studio_content.parse_soccer_match(idea)
    if not parsed_match:
        return None

    match_facts = (props.get("content") or {}).get("matchFacts") or {}
    info_box = match_facts.get("infoBox") or {}
    stadium = info_box.get("Stadium") or {}
    goals = _extract_goals(props, home_club, away_club)
    goal_sentence = ""
    if goals:
        goal_sentence = "FotMob lists the goals: " + ", ".join(
            g["text"] for g in goals
        ) + "."

    pom = match_facts.get("playerOfTheMatch") or {}
    pom_name = ""
    if isinstance(pom.get("name"), dict):
        pom_name = pom["name"].get("fullName") or ""
    elif isinstance(pom.get("name"), str):
        pom_name = pom["name"]
    pom_team = pom.get("teamName") or ""
    if pom_team:
        pom_team = _club_for_name(pom_team) or pom_team
    pom_rating = ""
    if isinstance(pom.get("rating"), dict):
        pom_rating = str(pom["rating"].get("num") or "").strip()
    pom_sentence = ""
    if pom_name:
        article = "an" if pom_rating[:1] == "8" else "a"
        rating_part = f" with {article} {pom_rating} rating" if pom_rating else ""
        pom_sentence = (
            f"FotMob named {pom_name}"
            + (f" of {pom_team}" if pom_team else "")
            + f" Player of the Match{rating_part}."
        )

    top_stats = {}
    try:
        groups = (props.get("content") or {}).get("stats", {}).get(
            "Periods", {}
        ).get("All", {}).get("stats", [])
        for group in groups:
            items = group.get("stats") if isinstance(group, dict) else None
            if not isinstance(items, list):
                continue
            for item in items:
                if not isinstance(item, dict):
                    continue
                title = item.get("title")
                vals = item.get("stats")
                if (title and isinstance(vals, list) and len(vals) >= 2
                        and vals[0] is not None and vals[1] is not None):
                    top_stats[title] = [vals[0], vals[1]]
            if top_stats:
                break
    except (AttributeError, TypeError, ValueError):
        top_stats = {}
    possession = top_stats.get("Ball possession")
    xg = top_stats.get("Expected goals (xG)")
    shots = top_stats.get("Total shots")
    stats_sentence = ""
    if possession:
        stats_sentence = (
            f"FotMob stats show {home_club} had {possession[0]}% possession "
            f"and {away_club} had {possession[1]}%."
        )
        if xg:
            stats_sentence += f" Expected goals: {xg[0]} to {xg[1]}."
    elif xg:
        stats_sentence = f"FotMob stats show expected goals of {xg[0]} to {xg[1]}."

    venue = str(stadium.get("name") or "").strip()
    city = str(stadium.get("city") or "").strip()
    date_iso = status.get("utcTime") or when.isoformat()
    research = {
        "source": "FotMob",
        "match_id": str(match_id),
        "url": url,
        "home_name": home_name,
        "away_name": away_name,
        "home_club": home_club,
        "away_club": away_club,
        "home_score": hs,
        "away_score": as_,
        "score_home_away": f"{hs}-{as_}",
        "winner": parsed_match.get("winner") or "",
        "loser": parsed_match.get("loser") or "",
        "draw": hs == as_,
        "idea": idea,
        "competition": competition,
        "league_name": general.get("leagueName") or "",
        "date": date_iso,
        "round": str(general.get("leagueRoundName") or general.get("matchRound") or ""),
        "venue": venue,
        "city": city,
        "referee": str((info_box.get("Referee") or {}).get("text") or ""),
        "goals": goals,
        "goal_sentence": goal_sentence,
        "player_of_match": pom_name,
        "player_of_match_team": pom_team,
        "player_of_match_rating": pom_rating,
        "pom_sentence": pom_sentence,
        "stats_sentence": stats_sentence,
        "possession": possession,
        "xg": xg,
        "shots": shots,
        "verified_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    return research


def _search_names(club, fotmob_name):
    names = [fotmob_name, club]
    info = studio_content.SOCCER_CLUB_INFO.get(club) or {}
    names.extend(info.get("aliases") or ())
    out = []
    for name in names:
        n = _norm(name)
        if n and n not in out:
            out.append(n)
    return out


def _mentions(text, names):
    low = _norm(text)
    return any(
        re.search(r"(?<![a-z0-9])" + re.escape(n) + r"(?![a-z0-9])", low)
        for n in names
    )


def _score_mentioned(text, hs, as_):
    return bool(re.search(
        rf"(?<!\d){hs}\s*[-–—]\s*{as_}(?!\d)", str(text or "")
    ))


def _fetch_news_context(research, timeout=20):
    query = (
        f"{research.get('home_name')} {research.get('home_club')} "
        f"{research.get('away_name')} {research.get('away_club')} "
        f"{research.get('home_score')}-{research.get('away_score')}"
    )
    url = (
        "https://news.google.com/rss/search?q="
        + urllib.parse.quote(query)
        + "&hl=en-US&gl=US&ceid=US:en"
    )
    html = _get(url, timeout=timeout)
    root = ET.fromstring(html)
    names_home = _search_names(
        research.get("home_club") or "", research.get("home_name") or ""
    )
    names_away = _search_names(
        research.get("away_club") or "", research.get("away_name") or ""
    )
    hs, as_ = research.get("home_score"), research.get("away_score")
    headlines = []
    for item in root.iter("item"):
        title = " ".join((item.findtext("title") or "").split())
        if not title:
            continue
        if " - " in title:
            title = title.rsplit(" - ", 1)[0].strip()
        if (_mentions(title, names_home) and _mentions(title, names_away)
                and _score_mentioned(title, hs, as_)):
            if title not in headlines:
                headlines.append(title)
        if len(headlines) >= 5:
            break
    return headlines


def _fetch_youtube_context(research, timeout=25):
    query = (
        f"{research.get('home_name')} {research.get('away_name')} "
        f"{research.get('home_score')}-{research.get('away_score')} highlights"
    )
    url = (
        "https://www.youtube.com/results?search_query="
        + urllib.parse.quote(query)
    )
    html = _get(url, timeout=timeout)
    names_home = _search_names(
        research.get("home_club") or "", research.get("home_name") or ""
    )
    names_away = _search_names(
        research.get("away_club") or "", research.get("away_name") or ""
    )
    hs, as_ = research.get("home_score"), research.get("away_score")
    titles = []
    for m in re.finditer(r'"title":\{"runs":\[\{"text":"([^"]{8,160})"', html):
        title = m.group(1).replace("\\u0026", "&").replace('\\"', '"')
        title = " ".join(title.split())
        if not title:
            continue
        if (_mentions(title, names_home) and _mentions(title, names_away)
                and _score_mentioned(title, hs, as_)):
            if title not in titles:
                titles.append(title)
        if len(titles) >= 5:
            break
    return titles


def _attach_public_context(research, timeout=20):
    news, youtube = [], []
    try:
        news = _fetch_news_context(research, timeout=timeout)
    except (urllib.error.URLError, urllib.error.HTTPError, OSError,
            TimeoutError, ValueError, ET.ParseError):
        news = []
    try:
        youtube = _fetch_youtube_context(research, timeout=min(timeout + 5, 30))
    except (urllib.error.URLError, urllib.error.HTTPError, OSError,
            TimeoutError, ValueError):
        youtube = []
    checked = bool(news or youtube)
    if news and youtube:
        summary = f"score confirmed by {len(news)} news headline(s) and {len(youtube)} YouTube title(s)"
    elif news:
        summary = f"score confirmed by {len(news)} news headline(s)"
    elif youtube:
        summary = f"score confirmed by {len(youtube)} YouTube title(s)"
    else:
        summary = "no extra news or YouTube confirmation found; using the FotMob match page"
    research["context"] = {
        "news_headlines": news,
        "youtube_titles": youtube,
        "score_confirmed": checked,
        "summary": summary,
    }
    return research


def _find_by_search_api(team_a, team_b, timeout=30):
    term = f"{team_a} {team_b}"
    url = f"{FOTMOB_SEARCH}?term={urllib.parse.quote(term)}&lang=en"
    try:
        data = json.loads(_get(url, timeout=timeout))
    except (urllib.error.URLError, urllib.error.HTTPError, OSError,
            TimeoutError, ValueError):
        return None
    now = datetime.now(timezone.utc)
    best = None
    for suggest in data.get("matchSuggest") or []:
        for option in suggest.get("options") or []:
            payload = option.get("payload") or {}
            if payload.get("statusId") != 6:
                continue
            when = _parse_utc(payload.get("matchDate"))
            if not when or when > now:
                continue
            if (now - when).total_seconds() / 86400.0 > RECENT_DAYS + 3:
                continue
            home_club = _club_for_name(payload.get("homeName"))
            away_club = _club_for_name(payload.get("awayName"))
            if not home_club or not away_club:
                continue
            if {home_club, away_club} != {team_a, team_b}:
                continue
            hs, as_ = payload.get("homeScore"), payload.get("awayScore")
            if not isinstance(hs, int) or not isinstance(as_, int):
                continue
            league = _allowed_competition(payload.get("leagueName") or "")
            if not league:
                continue
            if best is None or when > best["when"]:
                best = {
                    "when": when,
                    "match_id": str(payload.get("id") or ""),
                    "home_name": payload.get("homeName") or "",
                    "away_name": payload.get("awayName") or "",
                    "home_club": home_club,
                    "away_club": away_club,
                    "home_score": hs,
                    "away_score": as_,
                    "league": league,
                }
    return best


def research_idea(idea, timeout=30):
    """Check one soccer idea against FotMob and return its match research.

    Returns None when FotMob cannot confirm a recent finished match. The returned
    dict contains the corrected 'idea' string built from the FotMob score.
    """
    text = " ".join(str(idea or "").split())
    if not text:
        return None
    cache = _CACHE["details"]
    if text in cache:
        return cache[text]
    for item in _recent_candidates(timeout=timeout):
        if _topic_key(item.get("idea")) == _topic_key(text):
            mid = item.get("match_id")
            if not mid:
                continue
            try:
                research = _match_page_research(mid, timeout=timeout)
            except (urllib.error.URLError, urllib.error.HTTPError, OSError,
                    TimeoutError, ValueError) as exc:
                print(f"FotMob match {mid} research failed: {exc}", flush=True)
                research = None
            if not research:
                return None
            # The league page and match page must agree on the result.
            if (research["home_club"] != item["home_club"]
                    or research["away_club"] != item["away_club"]
                    or research["home_score"] != item["home_score"]
                    or research["away_score"] != item["away_score"]):
                print(f"FotMob result mismatch for match {mid}; skipping.", flush=True)
                return None
            research = _attach_public_context(research, timeout=timeout)
            cache[text] = research
            return research

    clubs = studio_content._soccer_find_clubs(text)
    if len(clubs) < 2:
        return None
    team_a, team_b = clubs[0][2], clubs[1][2]
    found = _find_by_search_api(team_a, team_b, timeout=timeout)
    if not found or not found.get("match_id"):
        return None
    try:
        research = _match_page_research(found["match_id"], timeout=timeout)
    except (urllib.error.URLError, urllib.error.HTTPError, OSError,
            TimeoutError, ValueError) as exc:
        print(f"FotMob match {found['match_id']} research failed: {exc}", flush=True)
        return None
    if not research:
        return None
    if (research["home_club"] != found["home_club"]
            or research["away_club"] != found["away_club"]
            or research["home_score"] != found["home_score"]
            or research["away_score"] != found["away_score"]):
        print(f"FotMob result mismatch for match {found['match_id']}; skipping.", flush=True)
        return None
    research = _attach_public_context(research, timeout=timeout)
    cache[text] = research
    return research


if __name__ == "__main__":
    items = recent_match_topics(limit=5)
    print("Recent FotMob matches:", len(items))
    for idea, _idx, _res in items:
        print(" -", idea)
    if items:
        r = research_idea(items[0][0])
        if r:
            print("Verified:", r["idea"])
            print("URL:", r["url"])
            print("Goals:", r["goal_sentence"])
            print("POTM:", r["pom_sentence"])
            print("Stats:", r["stats_sentence"])
        else:
            print("Verification failed for", items[0][0])
