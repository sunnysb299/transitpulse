"""CLI: python -m transitpulse PHOTO --mode board --dest "Trenton" [--time "Fri 6:31 PM"]"""
import argparse
import json
import sys
from pathlib import Path

from .engine import Engine, EngineError, Request


def main() -> int:
    p = argparse.ArgumentParser(prog="transitpulse")
    p.add_argument("photo", type=Path)
    p.add_argument("--mode", choices=["board", "sign", "guide"], default="board")
    p.add_argument("--dest", help="board mode: destination")
    p.add_argument("--line", help="optional line or train")
    p.add_argument("--question", help="sign mode: what you want to know")
    p.add_argument("--time", dest="local_time", help='current local time, e.g. "Fri Dec 5 2026, 6:31 PM"')
    p.add_argument("--json", action="store_true", help="print the full result as JSON")
    a = p.parse_args()

    req = Request(a.photo.read_bytes(), a.mode, a.dest, a.line, a.question, a.local_time)
    try:
        ans = Engine().analyze(req)
    except EngineError as e:
        print(f"[HUD] {e}", file=sys.stderr)
        return 1
    if a.json:
        print(json.dumps({**ans.__dict__}, indent=2))
    else:
        print("+" + "-" * 28 + "+")
        for ln in ans.hud_lines:
            print(f"| {ln:<26} |")
        print("+" + "-" * 28 + "+")
        print(f"status={ans.status} confidence={ans.confidence} latency={ans.latency_s}s model={ans.model}")
        print(f"spoken: {ans.spoken}")
        print(f"evidence: {ans.evidence}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
