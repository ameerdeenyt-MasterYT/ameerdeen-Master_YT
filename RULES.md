# Master_YT rules

These rules are active for the cloud job (`Studio auto post`) and the local scripts.

## Video mix (per day)
- 50 PC videos: 30 Reel Maker PC edits (`reel_maker_edits.py`, `pc_reelmaker_edit`) and 20 Rig Notes GPU ranking cards (`rig_notes.py`, `pc_rig_notes`, `motion_version` 7, hook caption for the first 3 seconds, Rows pulse on the phonk beat like an edit).
- 50 soccer videos. Each soccer video is a football comedy skit from a real FotMob match. Soccer skits rotate 11 formats (`studio_content.py`): crowded locker room, crowded press room, stadium tunnel, post-match pitch party, VAR room, commentary booth meltdown, fan group chat, post-match interview, team bus ride, next-day training ground and dugout chaos. Match recap formats are not used. All use the same FotMob facts and quality checks. Skit titles lead with a funny skit hook and include the checked teams and score, with emojis and hashtags. The duplicate checks still block the same title, story or fixture inside the 5-day window.
- 100 posting slots per day (`config.json`), split 30 Reel Maker PC edits + 20 Rig Notes cards + 50 soccer (`settings.json` `slot_styles`). The slots alternate PC and soccer. All slots are in the best hours from the daily analytics: 06:00-06:59, 09:00-09:59 and 16:00-21:59 Pacific time. The low-view night (00:00-05:59), midday/afternoon (07:00-08:59, 10:00-15:59) and late night (22:00-23:59) hours are not used. Slots are about 5 minutes apart, so two videos never share a minute.
- The PC card planner counts today's Reel Maker edits and Rig Notes (saved schedule + queue) and fills free PC slots until both daily targets (30 edits + 20 cards) are met. If only one style's slots are left free, a free PC slot can take the other style. The two styles are mixed in each run, so a run that reaches its time limit still makes both.

## Off
- No trending topics.
- No "In this town" (Roblox) videos.
- No other styles.

## One Chrome
- All PC videos for a day (30 Reel Maker PC edits + 20 Rig Notes cards) are made in one batch (`studio.py pc-cards`) with one shared headless Chrome. Reel Maker PC edits use the Reel Maker site with the passcode from the `REEL_MAKER_PASSCODE` secret.
- Every PC video gets a new phonk track.
- Reel Maker PC edits use real royalty-free phonk tracks under Creative Commons Attribution (CC BY 3.0 or 4.0) or CC0 1.0 in `phonk_tracks.py`: Moonwalk, palaguna and podnebo prod. hip-hop beats and D-Forest — Dr Livesey Phonk (Internet Archive, Jamendo catalog), SkyeJordan phonk tracks (ccMixter), and HoliznaCC0 — ONLY HUMAN, Re Adusjtment, Pantheon, Phonk Remix and Phonk ish (Free Music Archive, CC0 1.0) and Alex-Productions — Phonk Execution, Metaphonk, Brazilian Phonk, Fury, SLAY and Badly (Free Stock Music, CC BY 3.0). On cycle one track is downloaded per edit from an allow-listed host, checked (MP3 header and decode), cut to 40 s, loudness-normalized, tempo-checked, and the cut starts on the first beat. Each scene is a whole number of beats, so every cut lands on a beat. Total 45 tracks; back-to-back edits never share a track, a track used today is skipped (state list `days[date].tracks`), and each repeat use cuts a new 40 s part. The credit line (artist, license, link) goes in the video description. If the download or check fails, the edit uses the made phonk beat. Never add NC, ND, unknown or re-uploaded commercial tracks. No copyrighted popular songs are used.
- Rig Notes cards keep the made slowed + reverbed phonk beat (`phonk_version` 2): new tempo, key, cowbell melody and drum pattern each time. The track copies a popular phonk style: drift, Brazilian house, aggressive gym, dark Memphis or chill lo-fi (`PHONK_STYLES` in `reel_maker_edits.py`). Rig Notes cards pulse on the phonk beat.
- When today's PC cards are already planned, Chrome is not opened.
- Soccer videos and upload runs do not open Chrome.

## Follow handle
- Every video says and shows: follow @Master_YT.
- Rig Notes cards show FOLLOW @Master_YT and + FOLLOW @Master_YT.
- Reel Maker PC edits end with FOLLOW @Master_YT and the description says it too.
- Soccer videos say it in the last scene and in the description.

## Quality
- Use 5 video makers (workers) at the same time: `batch_workers` 5, `queue_build_workers` 5.
- Motion, accuracy, thumbnail and hook checks are always on:
  `quality_mode`, `motion_quality`, `thumbnail_quality`, `hook_caption`, `require_all_scenes_motion`. This applies to soccer skits and PC videos.
- Soccer scores and facts must be checked on FotMob before a video is made. The league page and the match page must agree on the teams and the score.
- Soccer skits: every scene must move. Use real video clips when free, action pose cycles with a moving camera, and coded motion for the rest. `animation_max_scenes` 3, `montage_pose_scenes` 4, and the motion check must pass.
- Soccer hook and thumbnail text use a short skit hook plus the checked result (teams, score and league), with no hashtags, emojis or filler. The hook caption shows for the first 3 seconds.
- Thumbnails use big centered hook text, a bright grade and a sharpened picture.
- Reel Maker PC edit thumbnails are a bright 1080x1920 cover card with the big hook text, the topic word, the #1 list item and FOLLOW @Master_YT. The cover is separate from the first video card, so hook captions never overlap the cover text.
- Daily analytics save the last 100 videos to `analytics_last100.md` and `analytics_last100.json`: the number of videos posted today, views by video type, views by post hour (Pacific), the top 10 and all 100 videos. `analytics_history.json` keeps the daily totals for `analytics_monthly.md`. Low views still switch on the quality boost.
- PC numbers must come from Tom's Hardware GPU Benchmarks Hierarchy 2026 only.
- No nudity, no sexual content, no ads, no weird stories.
- The ad-content check blocks ads, sponsors, promos, affiliate links and clickbait, but it does not match a bare "ad" word. This stops club names like AD Ceuta FC from causing false ad blocks in soccer videos. `test_ad_content.py` covers both cases.

## No duplicates
- Never post the same title twice.
- Soccer titles use a funny skit hook plus the checked teams and score (for example: "Locker room chaos! Real Madrid 2-1 Barcelona 😂⚽ #soccer #shorts"). Do not use match recap wording or score-only news titles.
- Never post the same story twice.
- Never post the same soccer fixture (same two clubs) twice in the recent window (5 days). The fixture key ignores title template, score, word order and vs/v/va/versus/- separators, and treats alias spellings (for example Basques, Athletic Bilbao and Athletic Club) as the same club. Unknown club names still get a key from the two sides of the match title.
- The club alias list in `studio_content.py` maps common names, short names and nicknames to the right club (for example Los Blancos to Real Madrid, BVB to Borussia Dortmund, Internazionale to Inter Milan, Al-Nassr to Al Nassr, Atlético Madrid without the accent, FC Köln to FC Koln, and Stade Rennais to Rennes). Reserve and other clubs that share a word are kept apart (Celta Fortuna stays separate from Celta Vigo, and Eintracht Braunschweig stays separate from Eintracht Frankfurt).
- Soccer planner: big-club matches (at least one big club) go to the evening soccer slots first (17:00 to 24:00 local time). Small-league matches fill the other slots.
- Rig Notes cards never repeat a used title. The card picker tries every (card, title) pair, so all unused titles can be reached. Each card has 36 title forms (648 titles).
- Rig Notes card order by slot: evening prime slots (16:00-21:59 local) use NVIDIA ranking cards first, then all-brand cards, then AMD cards. NVIDIA GPU lists got the most views in the daily analytics. Other slots use all-brand and AMD cards first, so NVIDIA cards stay for peak hours.
- Reel Maker PC edits have 2,295 topics (27 base + 60 hand-written + 2,208 generated in `reel_maker_topics.py`). The daily analytics show that broad, useful topics get the most views: mouse settings for better aim, PC terms every gamer should know, cheap upgrades under $50, Windows 11 speed settings, monitor settings and game settings for more FPS. Each day 30 topics are used. The picker puts a strong pool first: the 87 hand-written topics plus generated topics with broad goals (gamers, beginners, faster PCs, old PCs, small budgets, slower Wi-Fi/lag fixes, quiet PCs and similar). Narrow audience goals (pet homes, renters, dorms, small rooms, night use and similar) stay in the topic file but are skipped while the strong pool has unused titles. A daily seeded weighted shuffle gives extra slots to the public topics that got the most views in the latest analytics (mouse settings, PC terms, cheap upgrades, Windows 11 speed settings, monitor settings and the other public winners), then the rest of the hand-written topics. Generated topics use one area+goal per day in the first 30 picks. Awkward area+goal pairs are not generated: one shared fit table in `reel_maker_topics.py` lists the goals that fit each PC area, and the strong pool uses the same table. Evening peak slots (16:00-21:59 local) try that day's proven analytics winners first, in view order, and try the strongest unused title form first. Morning off-peak slots use the other strong topics first and the plainer unused title forms first, so proven topics and strongest titles stay for peak hours. Each topic has 18 title forms (more than 56,000 titles). Generated title forms start with the benefit-led hook text. Each topic has a hook benefit line, for example "LESS LAG - MORE SPEED", not only a goal name. Generated topics combine 25 PC areas, 4 list formats and 53 goals; they share each area's 14-15 tip pool, so some tips repeat across topics. Each generated hook benefit line fits its PC area, for example a Power Supply edit says "SAFE POWER - NO SHUTDOWNS", not a screen or noise line.
- Each cloud run checks out the latest `main`, so it sees the newest schedule and does not remake videos from an older state.
- Every real upload run removes deleted channel videos from the saved schedule, even when the queue is empty. Deleted videos never keep a posting slot or count toward the daily PC and soccer targets.
- The upload step checks the saved schedule and all channel titles before upload. A duplicate video is removed from the queue.
- The upload plan checks planned slot times and titles. It reads scheduled publish times from the channel as well as the saved schedule, so a missing local state entry still counts. A queued video is skipped when its planned slot minute already has a video with the same title, story or soccer club. Two different videos never share a minute: the second moves to the next free slot. The slot planner also skips any minute already used by the saved schedule or a queued video.
- The upload step checks soccer fixtures against real videos only: the saved schedule and real channel uploads (public, private and scheduled). It never reads the `soccer_fixtures` list in `studio_state.json`, because that list also holds matches only made today in the queue. A future scheduled match counts as used.

## Limits
- Each cloud run is short so uploads never wait long: the job limit is 150 min. Uploads run first, before PC cards. PC cards stop after 50 min (`pc_cards_time_budget_minutes`), and the soccer batch stops after 45 min (`batch_time_budget_minutes`). When the batch reaches its time budget, it starts no new videos, lets active workers finish, logs a clean stop and exits with code 0 even if an earlier video failed. A run ends cleanly and the next run continues.
- The wait for the shared Agnes motion slot is capped: 180 s per montage and 300 s per video (`agnes_montage_wait_seconds`, `montage_total_wait_seconds`).
- YouTube accepts about 100 uploads per day per channel. Extra videos wait in `queue/` and post when the limit resets.
- Soccer matches come from FotMob: 26 leagues (top 5 leagues, Champions League, Europa League, Conference League, Championship, Eredivisie, Liga Portugal, Süper Lig, Scottish Premiership, Superligaen, Eliteserien, MLS, Saudi Pro League, Coppa Italia, 2. Bundesliga, LaLiga 2, Serie B, Ligue 2, Super League 1, Ekstraklasa, Eerste Divisie, J. League), last 14 days. Small-club matches also count, and new FotMob clubs are added automatically. A fixture does not repeat inside the 5-day window. The topic pool has about 350 matches, so 50 videos a day for 5 days (250 matches) leaves enough fresh matches for every full 24-video batch each day. After the window a fixture can return, and the picker cycles through the matches used longest ago first. Matches decided on penalties are skipped because the match page cannot verify them.
