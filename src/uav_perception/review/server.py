"""FR_021: inceleme arayuzunun sunucusu. Yalnizca standart kutuphane.

Neden Flask/FastAPI degil: bu paketin calismasi icin yeni bir bagimlilik
gerekmemeli. Arayuz, sahada ucus sirasinda degil sonradan acilan bir inceleme
aracidir; tek kullanicilik bir okuma sunucusu icin http.server yetiyor.

Guvenlik notu: sunucu YALNIZCA okur ve sadece 127.0.0.1'e baglanir. Kare
goruntuleri image_path'ten sunulur, ama once izin verilen kok dizinlerin altinda
oldugu dogrulanir; aksi halde veritabanina yazilmis herhangi bir yol diskten
dosya okutabilirdi.

Kullanim:
    py -I -m uav_perception.review.server --db data/processed/session.sqlite3
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import sys
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

from uav_perception.review.page import PAGE_HTML
from uav_perception.review.reader import (
    SessionNotFound,
    frame_detail,
    session_frames,
    session_overview,
    sessions,
)


class ReviewHandler(BaseHTTPRequestHandler):
    """Okuma-only istek isleyici."""

    server_version = "uav-review/1.0"

    def __init__(self, *args, db_path: Path, image_roots: tuple[Path, ...], **kwargs):
        self._db = db_path
        self._roots = image_roots
        super().__init__(*args, **kwargs)

    # ----------------------------------------------------------- yardimcilar
    def _json(self, govde: object, kod: int = 200) -> None:
        ham = json.dumps(govde, ensure_ascii=False).encode("utf-8")
        self.send_response(kod)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(ham)))
        self.end_headers()
        self.wfile.write(ham)

    def _hata(self, kod: int, mesaj: str) -> None:
        self._json({"hata": mesaj}, kod)

    def _izinli_mi(self, yol: Path) -> bool:
        """image_path izin verilen koklerden birinin altinda mi."""
        try:
            tam = yol.resolve(strict=True)
        except OSError:
            return False
        return any(tam.is_relative_to(k) for k in self._roots)

    def _goruntu(self, frame_id: int) -> None:
        try:
            ayrinti = frame_detail(self._db, frame_id)
        except SessionNotFound as e:
            return self._hata(404, str(e))
        yol = Path(ayrinti["image_path"])
        if not self._izinli_mi(yol):
            # Yol veritabanindan geliyor; izin verilen kokun disindaysa
            # sunulmaz. Hata mesajinda yol yazilmaz.
            return self._hata(403, "görüntü izin verilen dizinin dışında")
        ham = yol.read_bytes()
        tur = mimetypes.guess_type(yol.name)[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", tur)
        self.send_header("Content-Length", str(len(ham)))
        self.end_headers()
        self.wfile.write(ham)

    # ------------------------------------------------------------------ GET
    def do_GET(self) -> None:  # noqa: N802 (http.server arayuzu)
        yol = unquote(urlparse(self.path).path)
        parcalar = [p for p in yol.split("/") if p]
        try:
            if yol in ("/", "/index.html"):
                ham = PAGE_HTML.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(ham)))
                self.end_headers()
                self.wfile.write(ham)
                return

            if parcalar == ["api", "sessions"]:
                return self._json(sessions(self._db))

            if len(parcalar) == 3 and parcalar[:2] == ["api", "session"]:
                return self._json(session_overview(self._db, parcalar[2]))

            if len(parcalar) == 4 and parcalar[:2] == ["api", "session"] and parcalar[3] == "frames":
                return self._json(session_frames(self._db, parcalar[2]))

            if len(parcalar) == 3 and parcalar[:2] == ["api", "frame"]:
                return self._json(frame_detail(self._db, int(parcalar[2])))

            if len(parcalar) == 4 and parcalar[:2] == ["api", "frame"] and parcalar[3] == "image":
                return self._goruntu(int(parcalar[2]))

            return self._hata(404, "bilinmeyen adres")
        except SessionNotFound as e:
            return self._hata(404, str(e))
        except ValueError:
            return self._hata(400, "kare numarası sayı olmalı")

    def log_message(self, bicim: str, *args) -> None:
        # Varsayilan isleyici her istegi stderr'e basiyor; inceleme araci
        # arka planda acik kaldigi icin bu gurultuyu kapatiyoruz.
        pass


def serve(db_path: str | Path, host: str = "127.0.0.1", port: int = 8799) -> None:
    db = Path(db_path)
    if not db.exists():
        raise SystemExit(f"veritabani yok: {db}\nOnce bir oturum kosun: scripts/run_local_session.py")
    kok = Path(__file__).resolve().parents[3]
    # Goruntuler yalnizca bu iki agacin altindan sunulur.
    roots = tuple(p.resolve() for p in (kok / "data", kok / "logs") if p.exists())
    isleyici = partial(ReviewHandler, db_path=db, image_roots=roots)
    with ThreadingHTTPServer((host, port), isleyici) as httpd:
        print(f"İnceleme arayüzü: http://{host}:{port}  (veritabanı: {db})")
        print("Kapatmak için Ctrl+C. Arayüz yalnızca okur; çekirdek işleme bundan etkilenmez.")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nkapatıldı")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="FR_021 inceleme arayüzü (yalnızca okur)")
    ap.add_argument("--db", default="data/processed/session.sqlite3")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8799)
    args = ap.parse_args(argv)
    serve(args.db, args.host, args.port)
    return 0


if __name__ == "__main__":
    sys.exit(main())
