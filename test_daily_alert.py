#!/usr/bin/env python3
"""Tests for the daily alert email rules and once-per-day state."""

import os
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from unittest import mock

import studio


TARGETS = {"pc_reelmaker_edit": 24, "pc_rig_notes": 16, "soccer": 35}
GOOD_COUNTS = {"pc_reelmaker_edit": 24, "pc_rig_notes": 16, "soccer": 35}
GOOD_SCHEDULED = {"pc_reelmaker_edit": 0, "pc_rig_notes": 0, "soccer": 0}
LOW_COUNTS = {"pc_reelmaker_edit": 11, "pc_rig_notes": 8, "soccer": 2}
NO_OTHER = {"posted": 0, "scheduled": 0}


class DailyAlertTest(unittest.TestCase):
    def _conditions(self, now, counts, scheduled, pool_free=5, uploads=10):
        other = dict(NO_OTHER)
        with mock.patch.object(
            studio, "_today_style_counts",
            return_value=(date(2027, 1, 2), dict(TARGETS), dict(counts), dict(scheduled), other),
        ), mock.patch.object(
            studio, "soccer_pool_status", return_value={"total": 57, "free": pool_free}
        ), mock.patch.object(
            studio, "uploads_last_24h", return_value=uploads
        ), mock.patch.object(
            studio.channel, "daily_upload_goal", return_value=75
        ):
            return studio.daily_alert_conditions(cfg={"x": 1}, now=now)

    def test_all_three_conditions_after_22_pacific(self):
        # 06:15 UTC on Jan 3 is 22:15 Pacific on Jan 2 (PST).
        now = datetime(2027, 1, 3, 6, 15, tzinfo=timezone.utc)
        info = self._conditions(now, LOW_COUNTS, GOOD_SCHEDULED, pool_free=0, uploads=75)
        self.assertEqual(info["day"], "2027-01-02")
        self.assertEqual(info["conditions"],
                         ["daily_target", "soccer_pool_empty", "upload_cap"])
        subject, body = studio.format_daily_alert(info)
        self.assertIn("daily target", subject)
        self.assertIn("soccer pool empty", subject)
        self.assertIn("upload cap", subject)
        self.assertIn("Daily target failed: PC edits 11/24, Rig Notes 8/16, soccer 2/35.", body)
        self.assertIn("Free soccer pool is empty: 0 free of 57 allowed match(es).", body)
        self.assertIn("Upload cap hit: 75/75 uploads in the last 24 hours.", body)

    def test_no_target_alert_before_22_pacific(self):
        # 02:00 UTC on Jan 3 is 18:00 Pacific on Jan 2 (PST).
        now = datetime(2027, 1, 3, 2, 0, tzinfo=timezone.utc)
        info = self._conditions(now, LOW_COUNTS, GOOD_SCHEDULED, pool_free=5, uploads=10)
        self.assertEqual(info["conditions"], [])

    def test_scheduled_videos_cover_the_target(self):
        now = datetime(2027, 1, 3, 6, 15, tzinfo=timezone.utc)
        counts = {"pc_reelmaker_edit": 11, "pc_rig_notes": 8, "soccer": 2}
        scheduled = {"pc_reelmaker_edit": 13, "pc_rig_notes": 8, "soccer": 0}
        info = self._conditions(now, counts, scheduled, pool_free=5, uploads=10)
        self.assertEqual(info["conditions"], ["daily_target"])
        self.assertEqual(info["reasons"][0][1], "Daily target failed: soccer 2/35.")

    def test_one_email_per_day(self):
        info = {
            "day": "2027-01-02",
            "conditions": ["soccer_pool_empty"],
            "reasons": [("soccer_pool_empty", "Free soccer pool is empty: 0 free of 57 allowed match(es).")],
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            state_path = Path(temp_dir) / "daily_alert_state.json"
            with mock.patch.object(studio, "DAILY_ALERT_STATE_PATH", state_path), \
                    mock.patch.object(studio, "daily_alert_conditions", return_value=info), \
                    mock.patch.object(studio, "send_daily_alert_email", return_value=(True, "email")) as send, \
                    mock.patch.object(studio.channel, "log"), \
                    mock.patch.dict(os.environ, {
                        "ALERT_SMTP_USER": "bot@example.com",
                        "ALERT_SMTP_PASS": "secret",
                    }):
                first = studio.maybe_send_daily_alert(cfg={"x": 1})
                second = studio.maybe_send_daily_alert(cfg={"x": 1})
            self.assertTrue(first["sent"])
            self.assertEqual(first["delivery"], "email")
            self.assertFalse(second["sent"])
            self.assertEqual(second["skipped"], "already sent today")
            self.assertEqual(send.call_count, 1)
            saved = studio.json.loads(state_path.read_text(encoding="utf-8"))
            self.assertEqual(saved["last_sent_date"], "2027-01-02")
            self.assertEqual(saved["last_conditions"], ["soccer_pool_empty"])

    def test_missing_secrets_skips_once_and_does_not_mark_sent(self):
        info = {
            "day": "2027-01-02",
            "conditions": ["upload_cap"],
            "reasons": [("upload_cap", "Upload cap hit: 75/75 uploads in the last 24 hours.")],
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            state_path = Path(temp_dir) / "daily_alert_state.json"
            with mock.patch.object(studio, "DAILY_ALERT_STATE_PATH", state_path), \
                    mock.patch.object(studio, "daily_alert_conditions", return_value=info), \
                    mock.patch.dict(os.environ, {"ALERT_SMTP_USER": "", "ALERT_SMTP_PASS": ""}), \
                    mock.patch.object(studio.channel, "log") as log:
                first = studio.maybe_send_daily_alert(cfg={"x": 1})
                second = studio.maybe_send_daily_alert(cfg={"x": 1})
            self.assertEqual(first["skipped"], "not configured")
            self.assertEqual(second["skipped"], "not configured")
            self.assertEqual(log.call_count, 1)
            saved = studio.json.loads(state_path.read_text(encoding="utf-8"))
            self.assertEqual(saved.get("last_skip_date"), "2027-01-02")
            self.assertNotIn("last_sent_date", saved)

    def test_send_email_uses_smtp_ssl(self):
        with mock.patch.dict(os.environ, {
            "ALERT_SMTP_USER": "bot@example.com",
            "ALERT_SMTP_PASS": "secret",
            "ALERT_EMAIL_TO": "owner@example.com",
        }, clear=False), mock.patch("smtplib.SMTP_SSL") as smtp_cls:
            ok, delivery = studio.send_daily_alert_email("Test subject", "Alert body")
        self.assertTrue(ok)
        self.assertEqual(delivery, "email")
        smtp_cls.assert_called_once_with("smtp.gmail.com", 465, timeout=30)
        smtp = smtp_cls.return_value.__enter__.return_value
        smtp.login.assert_called_once_with("bot@example.com", "secret")
        msg = smtp.send_message.call_args[0][0]
        self.assertEqual(msg["To"], "owner@example.com")
        self.assertEqual(msg["Subject"], "Test subject")
        self.assertIn("Alert body", msg.get_content())


if __name__ == "__main__":
    unittest.main()
