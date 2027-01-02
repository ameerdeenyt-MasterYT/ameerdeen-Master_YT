#!/usr/bin/env python3
"""Tests for manual-batch tagging in the 24h/48h age-view report.

Videos scheduled outside the bot (like the fixed manual batch) must never
count as soccer skits or recaps, and must stay out of all type averages.
"""

import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

import channel


class AgeViewsManualBatchTest(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2027, 1, 2, 12, 0, 0, tzinfo=timezone.utc)

    def test_manual_entry_is_labeled_other(self):
        entry = channel._age_entry(
            "v1",
            "World Cup vs Champions League  What Defines Football’s GOAT",
            "2027-01-10T03:35:00Z",
            style=channel.AGE_VIEW_SOURCE_MANUAL,
            source=channel.AGE_VIEW_SOURCE_MANUAL,
        )
        self.assertEqual(entry["type"], "other")
        self.assertEqual(entry["style"], "manual_batch")
        self.assertEqual(entry["source"], "manual_batch")
        self.assertTrue(channel.is_manual_age_entry(entry))

    def test_summary_leaves_manual_batch_out(self):
        data = {"videos": {
            "bot1": {
                "source": "bot", "style": "soccer", "type": "soccer_skit",
                "title": "Locker room chaos! Alpha 1-0 Beta 😂⚽ #soccer #shorts",
                "views_24h": 10,
            },
            "bot2": {
                "source": "bot", "style": "soccer", "type": "soccer_skit",
                "title": "Press room chaos! Gamma 2-0 Delta 😂⚽ #soccer #shorts",
                "views_24h": 20,
            },
            "manual1": {
                "source": "manual_batch", "style": "manual_batch", "type": "other",
                "title": "World Cup vs Champions League  What Defines Football’s GOAT",
                "views_24h": 5,
            },
        }}
        summary = channel.age_view_summary(data)
        self.assertEqual(summary["soccer_skit"]["tracked"], 2)
        self.assertEqual(summary["soccer_skit"]["v24"]["count"], 2)
        self.assertEqual(summary["soccer_skit"]["v24"]["avg_views"], 15.0)
        self.assertNotIn("other", summary)
        self.assertNotIn("manual_batch", summary)

    def test_report_labels_manual_batch_and_note(self):
        data = {"updated_at": "2027-01-02T12:00:00Z", "videos": {
            "bot1": {
                "source": "bot", "style": "soccer", "type": "soccer_skit",
                "title": "Locker room chaos! Alpha 1-0 Beta 😂⚽ #soccer #shorts",
                "publish_at": "2027-01-01T00:00:00Z", "views_24h": 10,
            },
            "manual1": {
                "source": "manual_batch", "style": "manual_batch", "type": "other",
                "title": "World Cup vs Champions League  What Defines Football’s GOAT",
                "publish_at": "2027-01-10T03:35:00Z", "views_24h": 5,
            },
        }}
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "video_age_views.md"
            with mock.patch.object(channel, "AGE_VIEWS_REPORT_PATH", path):
                text = channel.write_age_views_report(data)
        self.assertIn("Other (manual batch)", text)
        self.assertIn("left out of all type averages", text)
        self.assertIn("| Soccer skits | 1 | 1 | 10 | 10.0 |", text)
        self.assertIn("1 tracked, 1 sampled at 24h", text)

    def test_update_tags_manual_and_legacy_entries(self):
        data = {"updated_at": "", "videos": {
            "legacy_manual": {
                "video_id": "legacy_manual",
                "title": "World Cup vs Champions League  What Defines Football’s GOAT",
                "style": "soccer", "type": "soccer_skit",
                "publish_at": "2027-01-15T03:35:00Z",
            },
            "legacy_bot": {
                "video_id": "legacy_bot",
                "title": "Locker room chaos! Alpha 1-0 Beta 😂⚽ #soccer #shorts",
                "style": "soccer", "type": "soccer_skit",
                "publish_at": "2027-01-02T11:00:00Z",
            },
        }}
        state = {"scheduled": {
            "soccer-20261231-160001.mp4": {
                "video_id": "legacy_bot",
                "title": "Locker room chaos! Alpha 1-0 Beta 😂⚽ #soccer #shorts",
                "publish_at": "2027-01-02T19:00:00",
            },
        }}
        scheduled = [{
            "video_id": "manual_new",
            "title": "Was Real Madrid’s Champions League Three Peat Overrated",
            "publish_at": "2027-01-14T02:45:00Z",
        }]
        with mock.patch.object(channel, "load_age_views", return_value=data), \
                mock.patch.object(channel, "load_state", return_value=state), \
                mock.patch.object(channel, "save_age_views"), \
                mock.patch.object(channel, "write_age_views_report"):
            channel.update_age_view_tracking(
                token="test", scheduled_videos=scheduled, now=self.now
            )
        videos = data["videos"]
        self.assertTrue(channel.is_manual_age_entry(videos["legacy_manual"]))
        self.assertEqual(videos["legacy_manual"]["type"], "other")
        self.assertEqual(videos["legacy_manual"]["source"], "manual_batch")
        self.assertEqual(videos["legacy_bot"]["source"], "bot")
        self.assertEqual(videos["legacy_bot"]["type"], "soccer_skit")
        self.assertTrue(channel.is_manual_age_entry(videos["manual_new"]))
        self.assertEqual(videos["manual_new"]["type"], "other")


if __name__ == "__main__":
    unittest.main()
