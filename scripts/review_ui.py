"""FR_021: inceleme arayuzunu baslatir.

Arayuz YALNIZCA okur ve yalniz 127.0.0.1'e baglanir. Gereksinimin acik sarti
olan "arayuz kapaliyken cekirdek isleme surer" burada mimariyle saglaniyor:
bu surec isleme hattini hic calistirmaz, veritabanina yazmaz; ayri bir surec
olarak acilip kapanabilir.

Kullanim:
    py scripts/review_ui.py
    py scripts/review_ui.py --db data/processed/session.sqlite3 --port 8799

Once bir oturum kaydedilmis olmali:
    py scripts/run_local_session.py --session demo --detector real
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from uav_perception.review.server import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
