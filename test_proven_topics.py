#!/usr/bin/env python3
"""Tests for the dynamic proven PC topic list from 48-hour age views."""

import datetime
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import channel
import reel_maker_edits


class ProvenTopicsTest(unittest.TestCase):
    def _files(self, temp_dir, videos, scheduled=None):
        views_path = Path(temp_dir) / "video_age_views.json"
        state_path = Path(temp_dir) / "state.json"
        views_path.write_text(json.dumps({"videos": videos}), encoding="utf-8")
        state_path.write_text(json.dumps({"scheduled": scheduled or {}}), encoding="utf-8")
        return views_path, state_path

    def test_proven_topics_use_48h_bot_pc_winners(self):
        videos = {
            "v_state": {
                "type": "pc_reelmaker_edit", "source": "bot",
                "title": "Top 10 Free Games: Low Spec PC #shorts", "views_48h": 53,
            },
            "v_direct": {
                "type": "pc_reelmaker_edit", "source": "bot",
                "title": "Top 10 PC Cases: Best Airflow #shorts",
                "edit_id": "case_edit", "views_48h": 51,
            },
            "v_dup": {
                "type": "pc_reelmaker_edit", "source": "bot",
                "title": "Top 10 PC Cases: Best Airflow (2026) #shorts",
                "edit_id": "case_edit", "views_48h": 39,
            },
            "v_emul": {
                "type": "pc_reelmaker_edit", "source": "bot",
                "title": "Top 10 Emulator Tips: Old Games On PC #shorts",
                "edit_id": "emulator_edit", "views_48h": 44,
            },
            "v_zero": {
                "type": "pc_reelmaker_edit", "source": "bot",
                "edit_id": "cooler_edit", "views_48h": 0,
            },
            "v_none": {
                "type": "pc_reelmaker_edit", "source": "bot",
                "edit_id": "cooler_edit", "views_48h": None,
            },
            "v_24_only": {
                "type": "pc_reelmaker_edit", "source": "bot",
                "edit_id": "cooler_edit", "views_24h": 31,
            },
            "v_manual": {
                "type": "pc_reelmaker_edit", "source": "manual_batch",
                "edit_id": "cooler_edit", "views_48h": 99,
            },
            "v_rig": {
                "type": "pc_rig_notes", "source": "bot",
                "edit_id": "cooler_edit", "views_48h": 500,
            },
            "v_unknown": {
                "type": "pc_reelmaker_edit", "source": "bot",
                "edit_id": "not_a_real_topic", "views_48h": 400,
            },
        }
        scheduled = {
            "pc_reeledit-lowspec_games_edit-20261229-093416-1.mp4": {
                "video_id": "v_state",
                "title": "Top 10 Free Games: Low Spec PC #shorts",
            },
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            views_path, state_path = self._files(temp_dir, videos, scheduled)
            proven = reel_maker_edits.proven_topic_views(views_path, state_path)
        self.assertEqual(proven, {
            "lowspec_games_edit": 53,
            "case_edit": 51,
            "emulator_edit": 44,
        })

    def test_proven_topics_keep_top_24(self):
        ids = []
        for edit in reel_maker_edits.EDITS:
            eid = str(edit.get("id") or "")
            if eid and eid not in ids:
                ids.append(eid)
            if len(ids) == 28:
                break
        videos = {}
        for i, eid in enumerate(ids):
            videos[f"v{i}"] = {
                "type": "pc_reelmaker_edit", "source": "bot",
                "edit_id": eid, "views_48h": 100 - i,
            }
        with tempfile.TemporaryDirectory() as temp_dir:
            views_path, state_path = self._files(temp_dir, videos)
            proven = reel_maker_edits.proven_topic_views(views_path, state_path)
        self.assertEqual(len(proven), 24)
        self.assertEqual(list(proven)[0], ids[0])
        self.assertEqual(proven[ids[0]], 100)
        self.assertEqual(proven[ids[23]], 77)
        self.assertNotIn(ids[24], proven)
        self.assertNotIn(ids[27], proven)

    def test_channel_uses_dynamic_proven_views(self):
        proven = {"case_edit": 51, "psu_edit": 19}
        with mock.patch.object(reel_maker_edits, "proven_topic_views", return_value=proven), \
                mock.patch.object(channel, "_PROVEN_PC_TITLE_CACHE", None):
            self.assertEqual(
                channel.proven_pc_topic_views(
                    None, {"style": "pc_reelmaker_edit", "edit_id": "case_edit"}
                ),
                51,
            )
            self.assertEqual(
                channel.proven_pc_topic_views(
                    None, {"style": "pc_reelmaker_edit", "edit_id": "other_edit"}
                ),
                0,
            )
            self.assertEqual(
                channel.proven_pc_topic_views(
                    Path("pc_reeledit-psu_edit-20261231-010101-1.mp4"),
                    {"style": "pc_reelmaker_edit"},
                ),
                19,
            )

    def test_peak_slots_order_proven_winners_by_48h_views(self):
        order = [
            {"id": "other_edit"},
            {"id": "psu_edit"},
            {"id": "case_edit"},
        ]
        with mock.patch.object(
            reel_maker_edits, "proven_topic_views",
            return_value={"case_edit": 51, "psu_edit": 19},
        ):
            out = reel_maker_edits._ordered_edits_for_slot(
                order, datetime.datetime(2027, 1, 2, 20, 0)
            )
        self.assertEqual([e["id"] for e in out], ["case_edit", "psu_edit", "other_edit"])

    def test_age_entry_keeps_edit_id(self):
        entry = channel._age_entry(
            "v1", "Top 10 PC Cases #shorts", "2027-01-02T00:00:00Z",
            style="pc_reelmaker_edit", source="bot", edit_id="case_edit",
        )
        self.assertEqual(entry["edit_id"], "case_edit")


if __name__ == "__main__":
    unittest.main()
