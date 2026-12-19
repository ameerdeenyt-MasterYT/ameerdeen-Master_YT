#!/usr/bin/env python3
"""Make all PC videos for one run in a single process.

One headless Chrome stays open for Reel Maker videos, PC parts leaderboards
and Reel Maker PC edits. Chrome closes when this process ends.
"""

from __future__ import annotations

import os
import re
import sys
import traceback


def main(argv: list[str]) -> int:
    minutes = 7.0
    parts_limit = 2
    edits_limit = 2
    args = argv[1:]
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--minutes" and i + 1 < len(args):
            try:
                minutes = float(args[i + 1])
            except ValueError:
                pass
            i += 2
            continue
        if a == "--parts" and i + 1 < len(args):
            try:
                parts_limit = int(args[i + 1])
            except ValueError:
                pass
            i += 2
            continue
        if a == "--edits" and i + 1 < len(args):
            try:
                edits_limit = int(args[i + 1])
            except ValueError:
                pass
            i += 2
            continue
        i += 1

    import pc_parts_videos
    import reel_maker
    import reel_maker_edits

    passcode = os.environ.get("REEL_MAKER_PASSCODE", "").strip()
    name = os.environ.get("REEL_MAKER_NAME", "").strip() or reel_maker.DEFAULT_NAME
    name = re.sub(r"[^A-Za-z0-9 .'_-]", "", name)[:24] or reel_maker.DEFAULT_NAME

    def step(label, fn):
        try:
            fn()
        except Exception as exc:
            print(f"{label} failed: {exc}", file=sys.stderr)
            traceback.print_exc()

    try:
        step(
            "Reel Maker PC video",
            lambda: reel_maker.fill_pc_videos(
                minutes=minutes, upload=True, passcode=passcode, name=name
            ),
        )
        step("PC parts leaderboard", lambda: pc_parts_videos.fill(limit=parts_limit))
        step("Reel Maker PC edits", lambda: reel_maker_edits.fill(limit=edits_limit))
    finally:
        starts = reel_maker.browser_start_count()
        reel_maker.close_browser()
        print(f"[pc_pipeline] Headless Chrome opened {starts} time(s) in this run.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
