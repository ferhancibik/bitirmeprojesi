"""NFR_007: bir kararin karesini, modelini, ayarini ve kod surumunu yazar.

Kullanim:
    py scripts/trace_decision.py --db data/processed/session.sqlite3 --observation 1
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from uav_perception.pipeline.persistence import trace_decision  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default=str(ROOT / "data" / "processed" / "session.sqlite3"))
    parser.add_argument("--observation", type=int, required=True, help="gozlem.observation_id")
    args = parser.parse_args()
    if not Path(args.db).exists():
        parser.error(f"veritabani yok: {args.db}")
    print(json.dumps(trace_decision(args.db, args.observation), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
