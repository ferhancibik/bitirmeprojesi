"""Asama basina kare suresi tablosu (p50 / p95 / maks, ms) ve olcum yuku.

Kullanim (once scripts/run_local_session.py):
    py scripts/timing_report.py --session demo
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from uav_perception.db import Kare, KareSure, get_session_factory  # noqa: E402
from uav_perception.timing import TOTAL, TimingSink, stage, summarize  # noqa: E402


def stage_overhead_ms(repeats: int = 20000) -> float:
    sink = TimingSink()
    start = perf_counter()
    for _ in range(repeats):
        with stage("bos", sink):
            pass
    return (perf_counter() - start) * 1000.0 / repeats


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--session", default="demo")
    parser.add_argument("--db", default=str(ROOT / "data" / "processed" / "session.sqlite3"))
    args = parser.parse_args()
    if not Path(args.db).exists():
        print(f"Veritabani yok: {args.db}. Once scripts/run_local_session.py calistirin.")
        return 1

    with get_session_factory(args.db)() as db:
        rows = [
            (r.asama, r.sure_ms)
            for r in db.query(KareSure).join(Kare).filter(Kare.session_id == args.session)
        ]
    if not rows:
        print(f"'{args.session}' oturumu icin sure kaydi yok.")
        return 1

    summary = summarize(rows)
    print(f"{'asama':<18}{'n':>5}{'p50':>10}{'p95':>10}{'maks':>10}")
    for name, s in sorted(summary.items(), key=lambda kv: (kv[0] == TOTAL, -kv[1]["p50"])):
        print(f"{name:<18}{s['n']:>5}{s['p50']:>10.2f}{s['p95']:>10.2f}{s['maks']:>10.2f}")
    overhead = stage_overhead_ms() * len(summary)
    share = 100 * overhead / summary[TOTAL]["p50"]
    print(f"\nOlcum yuku: kare basina {overhead:.4f} ms (p50 toplamin %{share:.3f} kadari)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
