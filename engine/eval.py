"""Run every case in samples/cases.json against the real model and score it.
Needs Claude credentials: `ant auth login` or ANTHROPIC_API_KEY. Costs a few cents per run.

    python eval.py                 # all cases
    python eval.py board_blurry    # one case
"""
import json
import statistics
import sys
from pathlib import Path

from transitpulse import Engine, Request
from transitpulse.engine import EngineError

HERE = Path(__file__).parent / "samples"


def score(case: dict, ans) -> list[str]:
    problems = []
    if ans.status != case["expect_status"]:
        problems.append(f"status {ans.status} != {case['expect_status']}")
    shown = " ".join(ans.hud_lines)
    for s in case.get("must_include", []):
        if s.lower() not in shown.lower():
            problems.append(f"missing '{s}'")
    for s in case.get("must_not_include", []):
        if s.lower() in shown.lower():
            problems.append(f"should not show '{s}'")
    hint = ans.raw.get("hint", "")
    for s in case.get("hint_must_include", []):
        if s not in hint:
            problems.append(f"hint missing '{s}'")
    return problems


def main(only: set[str]) -> int:
    cases = json.loads((HERE / "cases.json").read_text())
    eng = Engine()
    passed, latencies = 0, []
    for c in cases:
        if only and c["id"] not in only:
            continue
        req = Request((HERE / c["photo"]).read_bytes(), c["mode"], c.get("destination"),
                      c.get("line"), c.get("question"), c.get("local_time"))
        try:
            ans = eng.analyze(req)
        except EngineError as e:
            print(f"FAIL {c['id']}: engine error {e}")
            continue
        latencies.append(ans.latency_s)
        probs = score(c, ans)
        mark = "PASS" if not probs else "FAIL"
        passed += not probs
        print(f"{mark} {c['id']} ({ans.latency_s}s) {ans.hud_lines} {'; '.join(probs)}")
    n = len(latencies)
    if n:
        print(f"\n{passed}/{len([c for c in cases if not only or c['id'] in only])} passed. "
              f"Latency median {statistics.median(latencies):.1f}s, max {max(latencies):.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(set(sys.argv[1:])))
