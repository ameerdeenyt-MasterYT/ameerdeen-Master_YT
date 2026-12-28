#!/usr/bin/env python3
"""Tests for the soccer competition rule and the upload filter.

Soccer videos are allowed only from the top 5 leagues (Premier League,
La Liga, Serie A, Bundesliga, Ligue 1) and the three UEFA club competitions
(Champions League, Europa League, Conference League). Lower leagues and cups
must not match an allowed name by accident (for example Championship,
LaLiga 2, 2. Bundesliga and Liga Portugal).
"""

import json
import tempfile
import unittest
from pathlib import Path

import channel
import studio_content


ALLOWED = {
    "Premier League",
    "La Liga",
    "Serie A",
    "Bundesliga",
    "Ligue 1",
    "Champions League",
    "Europa League",
    "Conference League",
}


class SoccerCompetitionTextTest(unittest.TestCase):
    def test_allowed_set_is_the_eight_competitions(self):
        self.assertEqual(set(studio_content.SOCCER_ALLOWED_COMPETITIONS), ALLOWED)

    def test_allowed_names_and_aliases(self):
        cases = {
            "Premier League": "Premier League",
            "EPL": "Premier League",
            "La Liga": "La Liga",
            "LaLiga": "La Liga",
            "Serie A": "Serie A",
            "Bundesliga": "Bundesliga",
            "Ligue 1": "Ligue 1",
            "Champions League": "Champions League",
            "UCL": "Champions League",
            "Europa League": "Europa League",
            "UEL": "Europa League",
            "Conference League": "Conference League",
            "UECL": "Conference League",
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                comp = studio_content.soccer_competition_from_text(text)
                self.assertEqual(comp, expected)
                self.assertIn(comp, ALLOWED)

    def test_allowed_competitions_in_full_match_text(self):
        texts = {
            "Hull and Liverpool drew 1-1 in the Premier League": "Premier League",
            "Rayo Vallecano beat Málaga 3-2 in La Liga": "La Liga",
            "AC Milan and Como drew 1-1 in Serie A": "Serie A",
            "RB Leipzig beat Borussia Dortmund 2-0 in the Bundesliga": "Bundesliga",
            "Lille beat Nice 2-1 in Ligue 1": "Ligue 1",
            "Real Madrid beat Dortmund 2-1 in the Champions League": "Champions League",
            "Braga beat Egnatia 4-2 in the Europa League": "Europa League",
            "Gent beat Brann 2-0 in the Conference League": "Conference League",
        }
        for text, expected in texts.items():
            with self.subTest(text=text):
                comp = studio_content.soccer_competition_from_text(text)
                self.assertEqual(comp, expected)
                self.assertIn(comp, ALLOWED)

    def test_tricky_names_do_not_map_to_allowed_competitions(self):
        cases = {
            "Championship": "Championship",
            "EFL Championship": "Championship",
            "Leeds beat Southampton 2-1 in the Championship": "Championship",
            "LaLiga 2": "LaLiga 2",
            "La Liga 2": "LaLiga 2",
            "Segunda Division": "LaLiga 2",
            "Segunda División": "LaLiga 2",
            "Eibar beat AD Ceuta FC 2-0 in LaLiga 2": "LaLiga 2",
            "2. Bundesliga": "2. Bundesliga",
            "2 Bundesliga": "2. Bundesliga",
            "Zweite Bundesliga": "2. Bundesliga",
            "Schalke 04 beat Hannover 96 2-1 in the 2. Bundesliga": "2. Bundesliga",
            "Liga Portugal": "Liga Portugal",
            "Primeira Liga": "Liga Portugal",
            "Liga Betclic": "Liga Portugal",
            "Nobody expected Sporting 2-1 Porto in Liga Portugal!": "Liga Portugal",
            "Süper Lig": "Süper Lig",
            "Super Lig": "Süper Lig",
            "Serie B": "Serie B",
            "Ligue 2": "Ligue 2",
            "Eerste Divisie": "Eerste Divisie",
            "Eredivisie": "Eredivisie",
            "Premiership": "Premiership",
            "Scottish Premiership": "Premiership",
            "MLS": "MLS",
            "Saudi Pro League": "Saudi Pro League",
            "FA Cup": "FA Cup",
            "Carabao Cup": "Carabao Cup",
            "Copa del Rey": "Copa del Rey",
            "DFB-Pokal": "DFB-Pokal",
            "Coppa Italia": "Coppa Italia",
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                comp = studio_content.soccer_competition_from_text(text)
                self.assertEqual(comp, expected)
                self.assertNotIn(comp, ALLOWED)

    def test_no_competition_returns_empty(self):
        for text in (
            "",
            None,
            "   ",
            "Locker room chaos! Real Madrid 2-1 Barcelona 😂⚽ #soccer #shorts",
            "POV: Hull 1-1 Liverpool and both locker rooms lose it 😂⚽ #soccer #shorts",
            "Nobody expected Braga 4-2 Egnatia! 😱⚽ #soccer #shorts",
        ):
            with self.subTest(text=text):
                self.assertEqual(studio_content.soccer_competition_from_text(text), "")


class SoccerUploadFilterTest(unittest.TestCase):
    def setUp(self):
        self.logs = []
        self._orig_log = channel.log
        channel.log = lambda msg: self.logs.append(str(msg))

    def tearDown(self):
        channel.log = self._orig_log

    def _meta(self, style="soccer", idea="", title="", research=None):
        meta = {"style": style, "idea": idea, "title": title}
        if research is not None:
            meta["research"] = research
        return meta

    def test_soccer_queue_item_detection(self):
        path = Path("soccer-20261226-010000-000001.mp4")
        pc_path = Path("pc_reeledit-20261226-010000-000001.mp4")
        self.assertTrue(channel.is_soccer_queue_item(path, self._meta(style="soccer")))
        self.assertTrue(channel.is_soccer_queue_item(path, {}))
        self.assertFalse(channel.is_soccer_queue_item(pc_path, self._meta(style="pc_reelmaker_edit")))
        self.assertFalse(channel.is_soccer_queue_item(pc_path, self._meta(style="pc_rig_notes")))
        # No style: a legacy soccer- file name still counts as soccer.
        self.assertTrue(channel.is_soccer_queue_item(Path("soccer-old.mp4"), {}))
        # No style and a PC name: only a soccer-looking title counts.
        self.assertFalse(channel.is_soccer_queue_item(Path("clip.mp4"), {"title": "Best NVIDIA GPUs 2026"}))
        self.assertTrue(channel.is_soccer_queue_item(Path("clip.mp4"), {"title": "Real Madrid 2-1 Barcelona"}))

    def test_queued_soccer_competition_sources(self):
        # The idea text wins over the title and research.
        meta = self._meta(
            idea="Hull and Liverpool drew 1-1 in the Premier League",
            title="POV: Hull 1-1 Liverpool 😂⚽ #soccer #shorts",
            research={"competition": "Championship"},
        )
        self.assertEqual(channel.queued_soccer_competition(meta), "Premier League")
        # The title is used when the idea names no competition.
        meta = self._meta(
            idea="Locker room chaos! Leeds 2-1 Southampton",
            title="Locker room chaos! Leeds 2-1 Southampton 😂⚽ #soccer #shorts",
            research={"competition": "Championship"},
        )
        self.assertEqual(channel.queued_soccer_competition(meta), "Championship")
        # Research competition and league fallbacks.
        meta = self._meta(idea="Locker room chaos!", title="Locker room chaos!", research={"competition": "Liga Portugal"})
        self.assertEqual(channel.queued_soccer_competition(meta), "Liga Portugal")
        meta = self._meta(idea="Locker room chaos!", title="Locker room chaos!", research={"league": "2. Bundesliga"})
        self.assertEqual(channel.queued_soccer_competition(meta), "2. Bundesliga")
        # Unknown competition text is returned as-is.
        meta = self._meta(idea="Locker room chaos!", title="Locker room chaos!", research={"competition": "Regionalliga"})
        self.assertEqual(channel.queued_soccer_competition(meta), "Regionalliga")
        # No source at all.
        self.assertEqual(channel.queued_soccer_competition(self._meta()), "")
        self.assertEqual(channel.queued_soccer_competition({}), "")

    def test_soccer_competition_allowed(self):
        for comp in sorted(ALLOWED):
            with self.subTest(allowed=comp):
                meta = self._meta(idea=f"Rayo Vallecano beat Málaga 3-2 in {comp}")
                self.assertTrue(channel.soccer_competition_allowed(meta))
        for comp in ("Championship", "LaLiga 2", "2. Bundesliga", "Liga Portugal", "Süper Lig", "Serie B", "MLS"):
            with self.subTest(off_rule=comp):
                meta = self._meta(idea=f"Leeds beat Southampton 2-1 in {comp}")
                self.assertFalse(channel.soccer_competition_allowed(meta))
        # Competition only in research data.
        meta = self._meta(idea="Locker room chaos!", title="Locker room chaos!", research={"competition": "Champions League"})
        self.assertTrue(channel.soccer_competition_allowed(meta))
        meta = self._meta(idea="Locker room chaos!", title="Locker room chaos!", research={"competition": "Liga Portugal"})
        self.assertFalse(channel.soccer_competition_allowed(meta))
        # Unknown competitions are not allowed.
        self.assertFalse(channel.soccer_competition_allowed(self._meta()))
        self.assertFalse(channel.soccer_competition_allowed({}))
        self.assertFalse(channel.soccer_competition_allowed(self._meta(research={"competition": "Regionalliga"})))

    def _write_item(self, folder, name, meta):
        path = folder / name
        path.write_bytes(b"video")
        path.with_name(name + ".json").write_text(json.dumps(meta), encoding="utf-8")
        return path

    def test_upload_filter_keeps_allowed_and_removes_off_rule_soccer(self):
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            items = []
            # Allowed soccer videos stay.
            p = self._write_item(folder, "soccer-ok-pl.mp4", self._meta(idea="Hull and Liverpool drew 1-1 in the Premier League"))
            items.append((p, json.loads((folder / "soccer-ok-pl.mp4.json").read_text())))
            p = self._write_item(folder, "soccer-ok-ucl.mp4", self._meta(
                idea="Locker room chaos!", title="Locker room chaos! Real Madrid 2-1 Dortmund 😂⚽ #soccer #shorts",
                research={"competition": "Champions League"}))
            items.append((p, json.loads((folder / "soccer-ok-ucl.mp4.json").read_text())))
            # Off-rule soccer videos are removed with their sidecar files.
            off_rule = {
                "soccer-bad-championship.mp4": ("Leeds beat Southampton 2-1 in the Championship", "Championship"),
                "soccer-bad-laliga2.mp4": ("Eibar beat AD Ceuta FC 2-0 in LaLiga 2", "LaLiga 2"),
                "soccer-bad-bundesliga2.mp4": ("Schalke 04 beat Hannover 96 2-1 in the 2. Bundesliga", "2. Bundesliga"),
                "soccer-bad-portugal.mp4": ("Sporting beat Porto 2-1 in Liga Portugal", "Liga Portugal"),
                "soccer-bad-unknown.mp4": ("Locker room chaos! Some Team 2-1 Other Team", "unknown competition"),
            }
            for name, (idea, _label) in off_rule.items():
                p = self._write_item(folder, name, self._meta(idea=idea, title=idea))
                items.append((p, json.loads((folder / (name + ".json")).read_text())))
            # A PC video whose text names a lower league is not a soccer video.
            p = self._write_item(folder, "pc-reeledit-keep.mp4", self._meta(
                style="pc_reelmaker_edit", idea="Top 10 PC tips for Championship Manager fans",
                title="Top 10 PC Tips #shorts"))
            items.append((p, json.loads((folder / "pc-reeledit-keep.mp4.json").read_text())))

            kept = channel.filter_off_rule_soccer(items, dry_run=False)
            kept_names = [p.name for p, _meta in kept]
            self.assertEqual(kept_names, ["soccer-ok-pl.mp4", "soccer-ok-ucl.mp4", "pc-reeledit-keep.mp4"])
            for name in kept_names:
                self.assertTrue((folder / name).exists())
                self.assertTrue((folder / (name + ".json")).exists())
            for name in off_rule:
                self.assertFalse((folder / name).exists(), name)
                self.assertFalse((folder / (name + ".json")).exists(), name)
            joined = "\n".join(self.logs)
            for label in ("Championship", "LaLiga 2", "2. Bundesliga", "Liga Portugal", "unknown competition"):
                self.assertIn(f"Off-rule soccer video skipped ({label}):", joined)
            self.assertNotIn("soccer-ok", joined)
            self.assertNotIn("pc-reeledit-keep", joined)

    def test_upload_filter_dry_run_keeps_files(self):
        with tempfile.TemporaryDirectory() as td:
            folder = Path(td)
            p = self._write_item(folder, "soccer-bad.mp4", self._meta(idea="Leeds beat Southampton 2-1 in the Championship"))
            kept = channel.filter_off_rule_soccer([(p, {"idea": "Leeds beat Southampton 2-1 in the Championship"})], dry_run=True)
            self.assertEqual(kept, [])
            self.assertTrue(p.exists())
            self.assertTrue((folder / "soccer-bad.mp4.json").exists())
            self.assertTrue(any("Off-rule soccer video skipped (Championship): soccer-bad.mp4" in line for line in self.logs))


if __name__ == "__main__":
    unittest.main()
