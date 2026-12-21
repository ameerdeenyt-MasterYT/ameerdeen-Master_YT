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
    videos_limit = 1
    parts_limit = 1
    edits_limit = 9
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
        if a == "--videos" and i + 1 < len(args):
            try:
                videos_limit = int(args[i + 1])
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

    import reel_maker
    import rig_notes

    def step(label, fn):
        try:
            return fn()
        except Exception as exc:
            print(f"{label} failed: {exc}", file=sys.stderr)
            traceback.print_exc()
            return 0

    try:
        # Every PC video is a Rig Notes 13-second ranking card. One shared
        # headless Chrome renders the frames for all cards in this run.
        total = max(0, int(edits_limit)) + max(0, int(videos_limit))
        step("Rig Notes PC ranking cards", lambda: rig_notes.fill(limit=total))
    finally:
        starts = reel_maker.browser_start_count()
        reel_maker.close_browser()
        print(f"[pc_pipeline] Headless Chrome opened {starts} time(s) in this run.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
