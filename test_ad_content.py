#!/usr/bin/env python3
"""Tests for the ad-content check.

Club names like AD Ceuta FC must not trigger the ad block, but real ad,
sponsor and promo topics must still block.
"""

import unittest

import free_engine


class AdContentTest(unittest.TestCase):
    def test_club_prefix_ad_is_not_an_ad(self):
        texts = (
            "Eibar beat AD Ceuta FC 2-0 in LaLiga 2",
            "AD Ceuta FC had 52% possession and Eibar had 48%.",
            "AD Ceuta FC vs Eibar",
            "AD Alcorcon 1-0 AD Ceuta FC",
            "FotMob verified Eibar beat AD Ceuta FC 2-0 in LaLiga 2",
        )
        for text in texts:
            with self.subTest(text=text):
                self.assertFalse(free_engine.contains_ad_content(text))
                self.assertFalse(free_engine.contains_unsafe_content(text))

    def test_real_ad_topics_still_block(self):
        texts = (
            "Best sponsored VPN deal",
            "How to skip ads on YouTube",
            "Ad read for a new phone",
            "Ad break tips",
            "Best ad blocker settings",
            "Ad campaign ideas",
            "Ad revenue for small channels",
            "Promo code for cheap parts",
            "Affiliate link tricks",
            "Buy now limited time offer",
            "Sponsored product placement",
            "Free giveaway for subscribers",
        )
        for text in texts:
            with self.subTest(text=text):
                self.assertTrue(free_engine.contains_ad_content(text))

    def test_other_ad_words_still_block(self):
        for text in ("advert", "advertising", "sponsorship", "coupon", "clickbait", "spam"):
            with self.subTest(text=text):
                self.assertTrue(free_engine.contains_ad_content(text))


if __name__ == "__main__":
    unittest.main()
