# Claude Code Handoff Instructions for Master_YT

This file tells Claude Code how to work on this project.
Read this file first. Then read `RULES.md`, check `git status`, and check the newest `git log`.
Keep the user's rules even when an analytics number looks low.
When the user asks for a giant handoff file for Claude Code, update this file and keep it complete.

## 1. What this project does

This project runs an automated YouTube Shorts channel named **Master_YT**.

The channel posts two main video groups:
- **PC videos**: 24 Reel Maker PC edits (`pc_reelmaker_edit`) and 16 Rig Notes GPU ranking cards (`pc_rig_notes`) each day.
- **Soccer videos**: 35 comedy skit and match recap Shorts (`soccer`) each day from real finished FotMob matches.

The daily video target is fixed:
- 24 Reel Maker PC edits
- 16 Rig Notes cards
- 35 soccer videos
- 75 posting slots each day

The channel uploads at most 75 videos in any rolling 24 hours (`daily_upload_goal` in `settings.json`). The daily plan fills 75 slots; if the rolling cap is full, extra videos stay in `queue/` until old uploads pass 24 hours.

The channel is controlled by code in this repository.
The cloud job is in `.github/workflows/studio.yml`.
The local computer also has the same files and can run scripts.

## 2. How to talk to the user

- Write in simple English, like ASD-STE100.
- Use short sentences. Use common words. Use the active voice.
- Give one idea in each sentence.
- Do not use jargon unless you explain it.
- Start the final answer with what changed, not with a verdict such as "Done" or "Fixed".
- Say what you checked and what failed.
- If you did not run something, say so.
- Do not say a user interface looks right if you did not see it.
- Do not claim a speedup without a measurement.

## 3. Non-negotiable channel rules

These rules come from `RULES.md` and the user's requests. Follow all of them.

### Video mix
- Make 24 Reel Maker PC edits and 16 Rig Notes cards each day.
- Make 35 soccer videos each day.
- Keep 75 posting slots each day in `config.json`.
- Slots use Pacific time hours 16:00-21:59 (16:01 through 21:59).
- Slots mix PC and soccer with short runs. Slots are about 5 minutes apart. Two videos never share a minute.
- The PC planner counts the saved schedule plus the queue to fill free PC slots.
- Do not switch daily counts unless the user asks.

### Styles that are off
- No trending topics.
- No "In this town" / Roblox videos.
- No other styles.

### Chrome and rendering
- Do not open Chrome on this local computer.
- Do not run local video render tests.
- All PC videos for one day are made in one batch with one shared headless Chrome in the cloud job.
- The scripts `studio.py pc-cards` and `studio.py batch` handle the cloud flow.
- Soccer videos and upload runs do not open Chrome.

### Follow handle
- Every video must say and show: `follow @Master_YT`.
- Rig Notes cards show `FOLLOW @Master_YT` and `+ FOLLOW @Master_YT`.
- Reel Maker PC edits end with `FOLLOW @Master_YT` and the description says it.
- Soccer videos say it in the last scene and in the description.

### Quality
- Keep the quality checks on:
  - `quality_mode`
  - `motion_quality`
  - `thumbnail_quality`
  - `hook_caption`
  - `require_all_scenes_motion`
- Soccer scores and facts must be checked on FotMob before making a video.
- The FotMob league page and match page must agree on teams and score.
- Soccer competition rule (user request, 2026-12-26): soccer videos come only from the top 5 leagues (Premier League, La Liga, Serie A, Bundesliga, Ligue 1) and the UEFA Champions League, Europa League and Conference League. Other leagues are off, so no random matches are made or posted. Soccer videos are made only when FotMob has a recent finished match from these competitions. Otherwise soccer is skipped until those matches come. This lives in `soccer_research.py` (`FOTMOB_LEAGUES`, `ALLOWED_COMPETITIONS`) with the competition matcher `studio_content.soccer_competition_from_text`, and is checked on the league page, the match page and the search fallback. The upload step in `channel.py` (`is_soccer_queue_item`, `queued_soccer_competition`, `soccer_competition_allowed`) removes queued soccer videos from other competitions before upload; the cloud workflow block step also removes them with the same check. The 5-day soccer duplicate window in `studio.next_idea` uses real videos only: saved schedule, soccer videos waiting in `queue/` (`_pending_soccer_window_keys`) and recent channel videos (`_remote_soccer_window_keys`). It does not read the old `studio_state.json` `soccer_fixtures`/`soccer_clubs` lists. When no allowed match is free, `next_idea` raises `studio.NoSoccerMatch` and the batch logs one `Soccer skipped: ...` line and does not mark the run failed.
- Soccer videos rotate 14 formats in `studio_content.py` (user request, 2026-12-28: keep PC videos, soccer skits and recaps):
  1. crowded locker room
  2. crowded press room
  3. stadium tunnel
  4. post-match pitch party
  5. VAR room
  6. commentary booth meltdown
  7. fan group chat
  8. post-match interview
  9. team bus ride
  10. next-day training ground
  11. dugout chaos
  12. match recap: goals
  13. match recap: tactics
  14. match recap: verdict
- The variant picks the format (`variant % 14` in `build_soccer_story`). The first 11 are skits (`SOCCER_SKIT_HOOKS`), the last 3 are recaps (`SOCCER_RECAP_HOOKS`). `SOCCER_FORMAT_HOOKS` joins both for the hook caption.
- Skit titles lead with a funny skit hook; recap titles lead with recap wording (for example `Match recap!` or `Tactics recap!`). Both include the checked teams and score, with emojis and hashtags.
- Every soccer scene must move. Use real video clips when free, action pose cycles with a moving camera, and coded motion for the rest.
- Soccer hook and thumbnail text: short format hook (skit or recap) plus checked result and league. No hashtags, emojis, or filler. Hook caption shows for the first 3 seconds.
- Thumbnails use big centered hook text, a bright grade, and a sharpened picture.
- All free videos (soccer) stay in the 25-35 second window: 5-6 scenes, repeated middle lines removed, and the longest middle scene(s) dropped if still over 35 seconds after the voice speed adjust.
- Reel Maker PC edit thumbnails: bright 1080x1920 cover card with the big hook text, topic word, #1 list item, and `FOLLOW @Master_YT`. The cover is separate from the first video card.
- Never add nudity, sexual content, ads, sponsors, promos, affiliate links, weird stories, or clickbait.
- The ad-content check must not match a bare "ad" word, because real club names include `AD Ceuta FC`.
- PC numbers must come from Tom's Hardware GPU Benchmarks Hierarchy 2026 only.

### Audio / phonk
- Every PC video gets a new phonk track.
- Reel Maker PC edits use royalty-free phonk under CC BY 3.0/4.0 or CC0 1.0 only, from `phonk_tracks.py`:
  - Moonwalk, palaguna, podnebo prod. hip-hop beats, D-Forest — Dr Livesey Phonk
  - SkyeJordan phonk tracks
  - HoliznaCC0 tracks
  - Alex-Productions tracks
- Never add NC, ND, unknown, or re-uploaded commercial tracks.
- Never use copyrighted popular songs.
- Put artist, license, and link credit in the description.
- If a download or check fails, use the made phonk beat.
- Rig Notes cards use the made slowed + reverbed phonk beat (`phonk_version` 2).

### Duplicate rules
- Never post the same title twice.
- Never post the same story twice.
- Never post the same soccer fixture (same two clubs) twice in the 5-day window.
- Never post the same soccer club twice in the 5-day window, even against a different opponent or in a one-club title.
  - Example blocked pair: "Barcelona vs Basques" and "Barcelona Down to 10".
  - The fixture key ignores title template, score, word order, and `vs`/`v`/`va`/`versus`/`-` separators.
  - Club aliases such as Basques, Athletic Bilbao, and Athletic Club map to the same club.
  - Unknown club names use fallback sides of the match title.
- The club alias list is in `studio_content.py`.
- Do not add bare words that clash with other clubs. Celta Fortuna stays separate from Celta Vigo. Eintracht Braunschweig stays separate from Eintracht Frankfurt.
- Rig Notes cards never repeat a used title. Each card has 36 title forms.
- Rig Notes card order: evening prime slots use NVIDIA cards first, then all-brand, then AMD. Other slots use all-brand and AMD first.
- Reel Maker PC edits have 2,295 topics in `reel_maker_topics.py`.
- The strong pool uses broad useful goals. Narrow goals are skipped while the strong pool has unused titles.
- Keep the area+goal fit table in `reel_maker_topics.py`. Do not make awkward area+goal pairs.
- Proven PC topics get more weight in the daily picker and evening peak slots.

### Duplicate check behavior
- Planner checks queued videos and recent schedule through:
  - `studio_state.json` `soccer_fixtures`
  - `studio_state.json` `soccer_clubs`
  - `state.json` scheduled titles
  - `channel.recent_soccer_fixture_keys`
  - `channel.recent_soccer_club_keys`
- Upload step checks real videos only:
  - saved schedule in `state.json`
  - real channel uploads (public, private, scheduled)
  - It never uses `studio_state.json` fixtures or clubs for the upload duplicate check, because those include queued-only videos.
- Upload plan skips a queued video when its planned minute already has the same title, story, soccer fixture, or soccer club.
- Uploader also checks clubs in queue metadata `research.home_club` / `research.away_club`.
- After the 5-day window, a fixture or club can return. The exact same title is still blocked.

## 4. Upload limit rules and recent upload behavior

YouTube accepts about 100 uploads per day per channel.
The channel caps itself at 75 uploads in any rolling 24-hour window (`settings.json` `daily_upload_goal`). The count uses `uploaded_at` times, not the local calendar day. Extra videos stay in `queue/` until old uploads pass 24 hours.
In practice the YouTube limit also acts like a rolling 24-hour window and can hit before the 75 cap. For example, the channel reached the YouTube limit at 48 uploads on 2026-12-25.

The upload cap works like this:
- `channel.daily_upload_goal(cfg)` reads `daily_upload_goal` (default 75).
- `channel.channel_upload_times(token=None, since=None, now=None)` reads the uploads playlist newest first and returns `{video_id: time}` for uploads in the last 24 hours. In the uploads playlist `snippet.publishedAt` is the upload time while a video is private/scheduled and the publish time once it is public, so manual uploads (for example the fixed 7-a-day batch) count too. Paging stops at the first upload older than the cutoff.
- `channel.uploads_last_24h(state, cfg, now=None, channel_uploads=None, token=None)` counts all uploads on the channel in the last 24 hours. It uses the exact `uploaded_at` from `state.json` when the video id is saved there, else the channel time. Each video id counts once. Videos in `state.json` that are no longer on the channel do not count. An upload at or before `now - 24 hours` does not count. A future time does not count. If `channel_uploads` is None the channel is read here; if that read fails, only `state.json` counts and the log says `Upload count check skipped: ...`.
- `channel.channel_scan(token)` also returns `upload_times` (`{video_id: time}` for every channel video). `studio._remote_channel_data()` caches it once per process and `studio.channel_uploaded_times()` returns the cached map, or None when the channel read failed so the cap falls back safely.
- `channel._cmd_run_unlocked` returns `"goal"` when the cap is met, and cuts the upload plans to the remaining slots in the 24-hour window.
- `studio.uploads_last_24h()` and `studio.log_run_status` use the same all-channel count (with the cached channel scan when available). `studio.cmd_batch` slows queue building after the cap and prints the cap message.
- The content mix stays 24 Reel Maker edits + 16 Rig Notes + 35 soccer so the daily plan and the upload cap both equal 75.

Upload order in `channel._cmd_run_unlocked`:
1. Proven Reel Maker PC topics first, highest proven 48-hour views first from the dynamic list.
2. Big-club soccer: two big clubs first (`big_big`), then one big club (`big_small`).
3. Other PC videos.
4. Small-club soccer last.

How "proven" works:
- There is no fixed proven list in `reel_maker_edits.py`. `reel_maker_edits.proven_topic_views()` reads `video_age_views.json` and keeps bot `pc_reelmaker_edit` entries with numeric `views_48h > 0` (manual batch entries are skipped).
- Each video maps to its topic by `edit_id` or by the `state.json` filename `pc_reeledit-<edit_id>-<date>-<time>-<n>.mp4`. The best 48-hour sample per topic counts, and the top 24 topics are kept, sorted by 48-hour views.
- The result is cached by file mtime and refreshes when `video_age_views.json` or `state.json` changes. `channel._age_entry` and `update_age_view_tracking` now save `edit_id` on tracked PC videos.
- Queue metadata includes `edit_id`. Old queue files also match by filename `pc_reeledit-<edit_id>-...mp4` or by a proven title variant.
- Functions: `reel_maker_edits.proven_topic_views()`, `channel.proven_pc_topic_views(path, meta)`.

How big-club soccer works:
- Uses `meta["research"]["match_type"]` when present.
- Falls back to `studio_content.parse_soccer_match` and known big clubs in `studio_content.SOCCER_CLUB_INFO`.
- Function: `channel.soccer_big_club_level(path, meta)`.

Priority key:
- Function: `channel.upload_priority_key(path, meta)`.
- Group 0 = proven PC or big-club soccer.
- Group 1 = other PC videos.
- Group 2 = small-club soccer or unknown.

Hold behavior when YouTube returns `UploadLimitReached`:
- Set `state.json["low_value_hold_until"]` to tomorrow's date in channel timezone.
- Set `hold_until` in low-value queue sidecar JSON files through `channel.set_queue_hold`.
- Low-value videos are skipped until `hold_until` day ends.
- Proven PC and big-club soccer are never held by this rule. They stay ready for the next free upload slot.
- `channel.is_upload_held(meta, today)` checks a single video.
- `channel.hold_low_value_queue(items, hold_day)` holds low-value items.
- `channel.load_video_meta` includes `idea`, `edit_id`, `research`, and `hold_until`.
- Held videos become eligible the next day and still sort after high-value videos.

Do not weaken the priority order or hold rule unless the user explicitly asks.

## 5. Daily target check behavior

`studio.daily_target_check(cfg=None, now=None)` runs at the start of `cmd_batch`.

What it counts:
- **Posted today**: uploaded and scheduled videos in `state.json["scheduled"]` whose `publish_at` local date is today and whose `publish_at` time is at or before `now`.
- **Scheduled today**: uploaded and scheduled videos in `state.json["scheduled"]` whose `publish_at` local date is today and whose `publish_at` time is after `now`.
- **Queue videos never count** in posted today or scheduled today.
- Videos scheduled on the channel but missing from `state.json` (for example the fixed manual batch) count too, read through `studio.channel_scheduled_videos()` and classified by title with `channel._analytics_style("", title)`. Entries already in `state.json` are matched by UTC publish minute and title key, so they never count twice. Videos of no target type go to `other_today` (`posted`, `scheduled`).

Targets:
- PC edits 24
- Rig Notes 16
- Soccer 35

Large gap rule:
- Flag `LARGE GAP` when a type is short by at least 20% of its target and by at least 5 videos.
- PC edits threshold: 5
- Rig Notes threshold: 5
- Soccer threshold: 7

Log format:
- `Daily target check for YYYY-MM-DD: posted today: PC edits X/24, Rig Notes Y/16, soccer Z/35. Scheduled today: PC edits A, Rig Notes B, soccer C.` Then, when other videos are scheduled today, `Other videos today: P posted, Q scheduled.` Then `LARGE GAP: ...` or `No large gaps.`

Return dict includes:
- `day`
- `counts` (posted today; kept for compatibility)
- `posted_today`
- `scheduled_today`
- `scheduled_counts`
- `other_today` (`posted`, `scheduled`; videos of no target type, including channel-scheduled ones)
- `targets`

Run status block (`studio.log_run_status`, called once per `studio.py batch` run after the upload attempt):
- `Run status: queue N waiting (PC edits A, Rig Notes B, soccer C, other D).` — waiting videos in `queue/` by meta style (not yet uploaded).
- `Run status: uploads last 24h X/75. Soccer pool: T allowed match(es), F free.` — uploads from `channel.uploads_last_24h`; free = allowed FotMob matches unused, not used by other styles, and no club or fixture inside the real-video 5-day window.
- `Run status: posted today (YYYY-MM-DD): PC edits X/24, Rig Notes Y/16, soccer Z/35.` — includes channel-scheduled videos from the daily target check.
- `Run status: other videos today (YYYY-MM-DD): X posted, Y scheduled.` — logged only when other videos are posted or scheduled today.
- `Soccer pool low: F free top-5 league or UEFA match(es) for L soccer video(s) still needed today.` — logged only when `F` is smaller than the soccer videos still needed today (target minus posted today and scheduled later today). No warning when `L` is 0.
- Errors in the block log `Run status skipped: ...` and do not fail the run.
- `gaps`
- `flagged`

Do not count queue files as posted today. Do not use `_pc_day_counts` inside `daily_target_check`; `_pc_day_counts` is for planning and includes queue videos as well as channel-scheduled PC videos.

The slot planner (`studio.planned_free_slots`) reserves every minute in `studio.channel_scheduled_videos()` as well as the saved schedule and queued videos. `studio._pc_day_counts` counts channel-scheduled PC videos for the day, so `pc_cards_plan` makes fewer PC videos on days when a manual batch already has PC videos. One channel scan per process is shared by `_remote_channel_data` (used by `channel_scheduled_videos` and `_remote_soccer_window_keys`) and cached for 20 minutes.

## Daily alert

`studio.maybe_send_daily_alert(cfg)` runs in `studio.py batch` right after `log_run_status` and sends one short email per Pacific day. Conditions:
- **Daily target failed**: only checked after 22:00 Pacific (after the last 21:59 slot), when posted plus scheduled today is below 24 PC edits, 16 Rig Notes or 35 soccer (`_today_style_counts`).
- **Free soccer pool empty**: `studio.soccer_pool_status()['free'] <= 0`.
- **Upload cap hit**: `uploads_last_24h() >= daily_upload_goal(cfg)` (75).

All true conditions go into one email. `daily_alert_state.json` stores `last_sent_date` (at most one email per day) and `last_skip_date` (one log line per day when email secrets are missing). A send error logs `Daily alert failed: ...` and never fails the batch. Email uses `studio.send_daily_alert_email` (Python `smtplib`): GitHub secrets `ALERT_SMTP_USER` and `ALERT_SMTP_PASS` are required; `ALERT_EMAIL_TO` defaults to the sender; `ALERT_SMTP_HOST` defaults to `smtp.gmail.com`; `ALERT_SMTP_PORT` defaults to 465 (SSL; other ports use STARTTLS when offered). The workflow passes these secrets to the batch step and commits `daily_alert_state.json`.

## 6. Analytics report behavior

Files:
- `analytics_last100.json` holds the latest 100-video detail plus summary fields.
- `analytics_last100.md` is the readable report.
- `analytics_history.json` holds daily snapshots.
- `analytics_monthly.md` is the monthly table.
- `video_age_views.json` holds per-video view samples at 24h and 48h after publish.
- `video_age_views.md` is the readable 24h/48h table by type, with soccer skits and recaps split. Manual-batch videos are shown as Other (manual batch) and left out of type averages.

24-hour and 48-hour view tracking (`channel.update_age_view_tracking`, called on every `studio.py batch` run after daily analytics):
- Adds every scheduled video on the channel by video id and publish time: videos from `channel_scan(token)['scheduled_videos']` passed by `studio.channel_scheduled_details()` (includes the fixed manual batch, which is not in `state.json`) plus recent `state.json` entries (within 4 days of publish).
- Once a video is public, it saves its real view count once at 24 hours (window 24–30 hours after publish) and once at 48 hours (window 48–54 hours after publish), with the real sample age (`age_24h_hours`, `age_48h_hours`). Videos still private at that age wait for the next run inside the window.
- Types: `pc_reelmaker_edit`, `pc_rig_notes`, `soccer_skit`, `soccer_recap`, `other`. `channel.analytics_type_label(style, title)` splits soccer: titles with recap wording (`Match recap!`, `Full-time recap!`, `Tactics recap!`, `Match verdict!`, `Fan verdict!`, `Recap and verdict!`) are `soccer_recap`; other soccer titles are `soccer_skit`.
- Videos scheduled on the channel but not in `state.json` are tagged `source: manual_batch`, style `manual_batch`, type `other`. `channel.is_manual_age_entry()` finds them. The report shows them as Other (manual batch) in the recent table, lists their tracked and sample counts in a note, and leaves them out of all type averages (including soccer skits and recaps). Existing tracked videos outside `state.json` get the tag on the next update.
- `channel.age_view_summary()` returns per-type `v24` and `v48` counts, view totals and averages. Entries are kept for 7 days after publish (`AGE_VIEW_KEEP_DAYS`).
- `channel.channel_scan(token)` is the shared channel read behind `channel_title_and_scheduled`; it also returns `scheduled_videos` with video ids. `studio._remote_channel_data()` caches it once per process.
- These numbers are report-only. Do not change content rules, slot styles or the mix from one early snapshot; wait for several days of samples first. The existing `apply_low_views_quality_tuning` behavior is not changed.

Important behavior in `channel.py`:
- `analytics_due_today()` allows one snapshot per day.
- `fetch_youtube_analytics()` dedupes video IDs from the uploads playlist before fetching video details.
  - The uploads playlist can list the same video twice.
  - It keeps first occurrence order.
  - It also defensively dedupes the final `videos` list by video ID before making `latest = videos[:100]`.
- `_analytics_style(fname, title)` maps videos to `pc_reelmaker_edit`, `pc_rig_notes`, `soccer`, or `other`.
  - It checks filename and title.
  - Old soccer titles without hashtags are labeled `soccer` when they name known clubs, using `soccer_club_keys(title)`.
- `write_last100_report(snapshot, videos)` writes the JSON detail and MD report.
- `save_analytics_snapshot` updates history and report files.
- If today's snapshot is wrong and the user wants the current report repaired, you can refresh the snapshot with the live API only when the token is available and the user expects a refresh. Do not fake historical data.
- The latest refreshed snapshot on 2026-12-25 had 100 unique rows and three types: `pc_reelmaker_edit`, `soccer`, `pc_rig_notes`. It had no `other` rows.

Latest analytics context (2026-12-25 snapshot captured at 09:40 PT):
- Videos posted today: 51
- Latest 100: 69 views, average 0.7
- Public: 59, scheduled/private: 41
- Channel total views: 477,703; subscribers: 355
- By type:
  - `pc_reelmaker_edit`: 36 videos, 42 views, avg 1.2
  - `soccer`: 41 videos, 22 views, avg 0.5
  - `pc_rig_notes`: 23 videos, 5 views, avg 0.2
- Public views by post hour (PT):
  - 18:00: 4.3 avg
  - 19:00: 2.8 avg
  - 20:00: 1.4 avg
  - 21:00: 1.3 avg
  - 06:00: 0.2 avg
  - 09:00: 0.2 avg
- Top videos:
  - 10 views: "Top 10 CPU Tips for Hot Rooms Edit #shorts"
  - 9 views: "Top 10 Free PC Upgrades Edit / More FPS (2026) #shorts"
  - 8 views: "Barcelona vs Basques  Five Changes as Barça Chase an 11 Point Lead"
  - 8 views: "Best Budget Gaming PC Edit / Under $700 (2026) #shorts"
- Treat fresh zero views with care. Many new videos are only a few hours old. Use 24-hour and 48-hour views before changing content rules.

## 7. Main files and what they own

- `RULES.md`: canonical channel rules. Read it before every task.
- `CLAUDE.md`: this handoff file. Keep it current when big work changes behavior.
- `channel.py`: YouTube auth, uploads, queue, schedule, duplicate checks, soccer fixture/club keys, upload priority/holds, analytics fetch and report.
- `studio.py`: main batch flow, `cmd_batch`, `daily_target_check`, `next_idea`, `generate_one`, soccer title and research wiring, PC card planning.
- `studio_content.py`: soccer club list/aliases, `_soccer_find_clubs`, `parse_soccer_match`, skit content and formats.
- `reel_maker_edits.py`: 2,295 Reel Maker PC edit topics, dynamic 48-hour proven topics, topic weighting, title forms, phonk edit video queueing, `edit_id` in queue metadata.
- `reel_maker_topics.py`: generated PC topic pool and area+goal fit table.
- `rig_notes.py`: GPU ranking cards, Rig Notes queueing and rendering.
- `free_engine.py`: video generation engine, safety checks, ad-content regex, soccer hooks, captions, motion and thumbnail checks.
- `soccer_research.py`: FotMob match checking and match ideas.
- `phonk_tracks.py`: allowed CC phonk tracks, download/check/cut/normalize logic.
- `reel_maker.py`: Reel Maker browser automation. Do not open Chrome locally.
- `pc_parts_videos.py`, `intown_live.py`, `pc_pipeline.py`: older/off-style code. Do not enable off styles.
- `config.json`: timezone, post days, 75 post times, channel config.
- `settings.json`: model/engine settings, fixed daily rules, slot styles, worker counts, quality settings, repo limits, `daily_upload_goal` (75 uploads per day).
- `state.json`: saved uploaded/scheduled entries (`scheduled`), optional `low_value_hold_until`. Each scheduled entry has `video_id`, `title`, `publish_at`, `uploaded_at`, and optional `soccer_clubs` list.
- `studio_state.json`: planner state: `used`, `generated`, `used_custom`, `soccer_fixtures`, `soccer_clubs`.
- `queue/`: waiting video files with sidecar `.json` metadata.
- `analytics_last100.json`, `analytics_last100.md`, `analytics_history.json`, `analytics_monthly.md`: analytics outputs.
- `video_age_views.json`, `video_age_views.md`: 24h and 48h view tracking per video type (soccer skits and recaps split). Committed by the workflow.
- `daily_alert_state.json`: last daily alert date and delivery result. Committed by the workflow.
- `test_daily_alert.py`: unit tests for the daily alert rules and one-email-per-day state.
- `test_ad_content.py`: existing unit test for the ad-content regex.
- `test_soccer_competition.py`: unit tests for the soccer competition rule and the upload filter. It covers the 8 allowed competitions and aliases, tricky off-rule names (Championship, LaLiga 2, 2. Bundesliga, Liga Portugal and more), and `channel.filter_off_rule_soccer` removing off-rule soccer from a temporary queue while keeping allowed soccer and PC videos.
- `run.log`: cloud run log, useful for checking real upload errors and limit messages.
- `.github/workflows/studio.yml`: cloud workflow. It restores queue cache, blocks bad queue videos, uploads waiting videos, makes PC cards, runs batch, saves queue, commits state/analytics/log files.

## 8. Developer environment and commands

The local project root is the current working folder when Claude Code starts in this repo.
Set `R` to the repo root if needed:

```bash
R="$(pwd)"
PYTHONPATH="$R/.vendor:$R" python3 ...
```

Use the local `.vendor` folder before site packages. Do not assume packages are installed globally.

Compile check:

```bash
python3 -m py_compile channel.py studio.py reel_maker_edits.py
```

Existing focused tests:

```bash
PYTHONPATH="$R/.vendor:$R" python3 -m unittest test_ad_content -v
PYTHONPATH="$R/.vendor:$R" python3 -m unittest test_soccer_competition -v
```

Use `PYTHONPATH="$R/.vendor:$R"` for local imports that need vendored libraries.
Use `python3 - <<'EOF' ... EOF` for small inline checks.
For checks that touch queue or state, use a temporary folder and monkeypatch:
- `channel.QUEUE_DIR`
- `channel.STATE_PATH`
- `channel.log`
- `channel.access_token`
- `channel.api_get`
- `channel.upload_video`
This keeps the real queue, real state, and real `run.log` clean.

Do not run broad test suites or browser tests unless the user asks.
Do not open Chrome locally.
Do not render videos locally.

## 9. Editing, testing, commit, and push rules

- Use the file edit tools for source edits. Do not use `sed`, `cat`, `grep`, or `find` for code edits.
- Make small focused edits. Do not refactor unrelated code.
- Do all independent searches and reads in one batch.
- Delete temporary files after tests.
- Do not add extra features the user did not ask for.
- Do not add a README or tests for a routine change unless the project asks for it.
- Update `RULES.md` when a rule or behavior changes.
- Update `CLAUDE.md` when a big behavior change or handoff detail changes.
- Run at least one compile check after Python edits.
- Run focused checks for changed logic.
- If a check fails, fix the cause. Do not hide errors or weaken tests.
- Check `git status --short` before committing.
- Keep these out of commits:
  - `audit_files/*.jpg` (untracked review images)
  - `.env`
  - `token.json`
  - `client_secret.json`
  - cache/temp files
- Never print secrets or tokens in chat or logs.
- Commit only the files needed for the task.
- Use a short commit message that says why. Avoid apostrophes in shell commit strings if they cause quoting errors; use multiple `-m` flags.
- The repo uses a footer in recent commits:
  `🤖 Generated with Freebuff`
  `Co-Authored-By: Freebuff <noreply@freebuff.com>`
  Keep the existing commit style. Do not push unless the user expects it for the task; in this channel project, completed fixes have normally been committed and pushed to `origin/main`.
- Before push, fetch and rebase on `origin/main` because cloud runs also commit state/analytics:
  ```bash
  git fetch origin
  git rebase origin/main
  git push origin HEAD:main
  ```
- Never force push or reset hard unless the user asks.
- Do not run commands that are hard to undo unless the user asks.

## 10. Common task playbook

### A. User reports analytics duplicates, wrong type labels, or wrong averages
1. Read `channel.py`: `fetch_youtube_analytics`, `_analytics_style`, `write_last100_report`, `save_analytics_snapshot`.
2. Inspect `analytics_last100.json` rows and IDs.
3. Check duplicate IDs in upload playlist handling.
4. Check old soccer titles without hashtags; use `soccer_club_keys`.
5. Fix code and test with a fake API playlist that repeats IDs.
6. Refresh the saved snapshot only if needed and the token works, so the report files are correct now.
7. Check counts by style sum to the deduped row count, and type averages use distinct rows.
8. Update `RULES.md` analytics bullet.

### B. User reports duplicate soccer title, story, fixture, or club
1. Read `channel.py` functions:
   - `soccer_club_keys`
   - `soccer_title_club_keys`
   - `soccer_fixture_key`
   - `recent_soccer_fixture_keys`
   - `recent_soccer_club_keys`
   - `real_soccer_fixture_keys`
   - `real_soccer_club_keys`
   - `is_duplicate_title`
   - `channel_title_and_scheduled`
   - `_cmd_run_unlocked`
2. Read `studio.py` `next_idea` soccer branch and `generate_one` state update.
3. Read `studio_content.py` `_soccer_find_clubs`, `SOCCER_CLUBS`, `SOCCER_CLUB_INFO`, `parse_soccer_match`.
4. The 5-day window is `SOCCER_FIXTURE_WINDOW_DAYS = 5`.
5. Planner checks both fixtures and clubs inside the window and within the current batch.
6. Uploader checks both against saved schedule and real channel uploads, never queued-only studio state.
7. Test with the examples:
   - "Barcelona vs Basques  Five Changes as Barça Chase an 11 Point Lead"
   - "Barcelona Down to 10"
   - "Barcelona vs Real Sociedad  Missed Chances and a Yellow Card"
   - PC title must not match as soccer club.
8. Test old dates outside 5 days do not block.
9. Test channel API playlist with one recent title and one old title.

### C. User reports upload limit or wrong queue order
1. Read `channel.py`:
   - `_cmd_run_unlocked`
   - `upload_priority_key`
   - `proven_pc_topic_views`
   - `soccer_big_club_level`
   - `set_queue_hold`, `hold_low_value_queue`, `is_upload_held`
   - `UploadLimitReached`, `_api_error`, `upload_video`
2. Read `reel_maker_edits.py` `proven_topic_views()`, `_queue_edit`.
3. Read `studio.py` `cmd_batch` around `upload_blocked`, `done_today`, `daily_upload_goal`, `slow_queue`, `waiting_cap`.
4. Priority must be:
   - proven Reel Maker PC edits (highest public views first)
   - big-club soccer (two big clubs before one big club)
   - other PC videos
   - small-club soccer
5. On `UploadLimitReached`, low-value queued videos get held until next day. High-value videos are not held.
6. Test with a temporary queue and fake `upload_video` that raises `UploadLimitReached` on a chosen call.
7. Confirm held video stays in queue on a same-day run and becomes eligible on the next day.

### D. User asks about daily target check
1. Read `studio.daily_target_check`.
2. Posted today counts only entries in `state.json["scheduled"]` with local publish date today and publish time <= now.
3. Scheduled today counts entries in `state.json["scheduled"]` with local publish date today and publish time > now.
4. Queue videos never count in posted today.
5. Gaps and `LARGE GAP` use posted today counts.
6. Test with fake state containing past today, exact now, future today, yesterday, and a monkeypatched `scan_queue` that fails if called.

### E. User asks for new content or topic changes
1. Read `RULES.md`, `reel_maker_topics.py`, `reel_maker_edits.py`, `studio_content.py`, `soccer_research.py`, and `settings.json` before changing.
2. Keep the fixed type counts and off styles.
3. Keep all duplicate checks.
4. Do not use trending topics or Roblox.
5. Do not add copyrighted music.
6. Check topic counts and generated examples after generation changes.
7. Do not run local render tests.

### F. User asks to create or update a giant handoff file for Claude Code
- Use `CLAUDE.md` in the repo root. Claude Code reads this file automatically.
- Keep it complete enough that a new Claude Code session can continue safely:
  - rules, commands, file map, recent behavior, pitfalls, current analytics, open follow-ups, commit/push steps.
- Update the current state and recent changes before finishing.
- Do not put secrets, tokens, or credentials in the file.
- Commit and push it so the user can get it from the repo.

## 11. Bash and commit pitfalls from earlier sessions

- A commit message with an apostrophe inside a double-quoted `-m` string caused a shell quote error. Use multiple `-m` flags or avoid apostrophes in that command.
- Do not put `git add .` blindly. It can add untracked `audit_files/*.jpg` or other files.
- Untracked review images in `audit_files/` are not part of source commits.
- `token.json`, `client_secret.json`, and `.env` exist locally; treat them as secrets.
- Local `state.json` may have many scheduled entries. Do not overwrite them with fake test data.
- `analytics_due_today()` returns false after today's snapshot exists. A manual snapshot refresh is a deliberate data update, not a normal code change.
- `run.log` can show old errors from earlier code; check timestamps before assuming a bug is current.
- The cloud workflow commits state/analytics/log files after runs. Always fetch/rebase before pushing code.
- Work in the connected project folder. Do not read outside it unless the user gives a path.
- Do not use sudo.
- Do not use terminal `ls/cat/grep/find` for exploration when file search tools are available.

## 12. Current open follow-up ideas (do not start without user request)

Ranked ideas discussed with the user:
1. Move more posting slots to the stronger evening hours (18:00-21:00 PT showed higher average views than 06:00/09:00).
2. Track 24-hour and 48-hour views per video instead of judging fresh videos from one early snapshot.
3. Automatically update proven PC topics from analytics instead of the fixed list (done: top 24 48-hour winners from `video_age_views.json`).
4. Expand the soccer match/club pool for the strict 5-day club block.
5. Rework Rig Notes titles/cards because Rig Notes averaged 0.2 views in the latest report.
6. Add a simple title/hook A/B test and compare 48-hour views.
7. Archive daily top-100 rows and clean old queue files.

Do not implement these unless the user asks.

## 13. Quick final checklist before finishing a task

1. Did I follow `RULES.md` and this file?
2. Did I keep fixed daily counts and off styles?
3. Did I keep duplicate checks and 5-day soccer club/fixture blocks?
4. Did I avoid opening Chrome or rendering locally?
5. Did I avoid printing or committing secrets?
6. Did I keep `audit_files/*.jpg` out of the commit?
7. Did I run the smallest compile/test check for the edit?
8. Did I report what I checked and what I did not check?
9. Did I commit and push only if the task expects it?
10. Did I write the final answer in simple English?
