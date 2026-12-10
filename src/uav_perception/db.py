"""Veritabani katmani (gereksinim raporu 6.3, Veri Tasarimi).

Goruntuler dosya sisteminde, kayitlar SQLite uzerinde saklanir.
Tablolar ve anahtarlar rapordaki tanima birebir uyar:

    Oturum(session_id PK)
    Kare(frame_id PK, session_id FK)              -- (session_id, sira_no) UNIQUE
    Gozlem(observation_id PK, frame_id FK)
    Konum(frame_id PK/FK)
    Referans(reference_id PK, session_id FK)
    Eslesme(match_id PK, frame_id FK, reference_id FK)
    Deney(experiment_id PK)

Etiket (ground truth) ve model ciktisi ayri tablolarda tutulur (6.3):
Gozlem tablosu "source" sutunuyla ikisini de barindirir ("model" | "label").
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    create_engine,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker


class Base(DeclarativeBase):
    pass


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Oturum(Base):
    __tablename__ = "oturum"

    session_id: Mapped[str] = mapped_column(String, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)
    kaynak: Mapped[str] = mapped_column(String, default="local")  # "local" | "teknofest"
    camera_intrinsics_path: Mapped[str | None] = mapped_column(String, nullable=True)

    kareler: Mapped[list["Kare"]] = relationship(back_populates="oturum", cascade="all, delete-orphan")
    referanslar: Mapped[list["Referans"]] = relationship(back_populates="oturum", cascade="all, delete-orphan")


class Kare(Base):
    __tablename__ = "kare"
    __table_args__ = (UniqueConstraint("session_id", "sira_no", name="uq_kare_session_sira"),)

    frame_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("oturum.session_id"))
    sira_no: Mapped[int] = mapped_column(Integer)
    frame_url: Mapped[str] = mapped_column(String)
    image_path: Mapped[str] = mapped_column(String)
    image_width: Mapped[int] = mapped_column(Integer)
    image_height: Mapped[int] = mapped_column(Integer)
    is_blurry: Mapped[bool] = mapped_column(Boolean, default=False)
    is_corrupt: Mapped[bool] = mapped_column(Boolean, default=False)
    is_duplicate: Mapped[bool] = mapped_column(Boolean, default=False)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    oturum: Mapped["Oturum"] = relationship(back_populates="kareler")
    gozlemler: Mapped[list["Gozlem"]] = relationship(back_populates="kare", cascade="all, delete-orphan")
    konum: Mapped["Konum"] = relationship(back_populates="kare", uselist=False, cascade="all, delete-orphan")
    eslesmeler: Mapped[list["Eslesme"]] = relationship(back_populates="kare", cascade="all, delete-orphan")


class Gozlem(Base):
    """Nesne/hareket/inis gozlemi. source='label' etiket, source='model' cikti."""

    __tablename__ = "gozlem"

    observation_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    frame_id: Mapped[int] = mapped_column(ForeignKey("kare.frame_id"))
    source: Mapped[str] = mapped_column(String, default="model")
    cls: Mapped[int] = mapped_column(Integer)
    track_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    top_left_x: Mapped[float] = mapped_column(Float)
    top_left_y: Mapped[float] = mapped_column(Float)
    bottom_right_x: Mapped[float] = mapped_column(Float)
    bottom_right_y: Mapped[float] = mapped_column(Float)
    moving_status: Mapped[int] = mapped_column(Integer, default=-1)
    landing_status: Mapped[int] = mapped_column(Integer, default=-1)
    experiment_id: Mapped[str | None] = mapped_column(ForeignKey("deney.experiment_id"), nullable=True)

    kare: Mapped["Kare"] = relationship(back_populates="gozlemler")


class Konum(Base):
    """Konum kestirimi / gercek konum (health_status=0 kesitlerinde gercek konum
    yalniz degerlendirme icin saklanir, algoritmaya verilmez - NFR hattı)."""

    __tablename__ = "konum"

    frame_id: Mapped[int] = mapped_column(ForeignKey("kare.frame_id"), primary_key=True)
    health_status: Mapped[int | None] = mapped_column(Integer, nullable=True)
    pred_x: Mapped[float | None] = mapped_column(Float, nullable=True)
    pred_y: Mapped[float | None] = mapped_column(Float, nullable=True)
    pred_z: Mapped[float | None] = mapped_column(Float, nullable=True)
    gt_x: Mapped[float | None] = mapped_column(Float, nullable=True)
    gt_y: Mapped[float | None] = mapped_column(Float, nullable=True)
    gt_z: Mapped[float | None] = mapped_column(Float, nullable=True)
    track_lost: Mapped[bool] = mapped_column(Boolean, default=False)
    is_last_valid_fallback: Mapped[bool] = mapped_column(Boolean, default=False)
    experiment_id: Mapped[str | None] = mapped_column(ForeignKey("deney.experiment_id"), nullable=True)

    kare: Mapped["Kare"] = relationship(back_populates="konum")


class Referans(Base):
    __tablename__ = "referans"

    reference_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("oturum.session_id"))
    reference_url: Mapped[str] = mapped_column(String)
    image_path: Mapped[str] = mapped_column(String)
    modality: Mapped[str] = mapped_column(String, default="rgb")  # "rgb" | "thermal"
    frame_start_image_url: Mapped[str] = mapped_column(String)
    frame_end_image_url: Mapped[str] = mapped_column(String)

    oturum: Mapped["Oturum"] = relationship(back_populates="referanslar")
    eslesmeler: Mapped[list["Eslesme"]] = relationship(back_populates="referans", cascade="all, delete-orphan")


class Eslesme(Base):
    __tablename__ = "eslesme"

    match_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    frame_id: Mapped[int] = mapped_column(ForeignKey("kare.frame_id"))
    reference_id: Mapped[int] = mapped_column(ForeignKey("referans.reference_id"))
    found: Mapped[bool] = mapped_column(Boolean)
    inlier_count: Mapped[int] = mapped_column(Integer, default=0)
    support_ratio: Mapped[float] = mapped_column(Float, default=0.0)
    top_left_x: Mapped[float | None] = mapped_column(Float, nullable=True)
    top_left_y: Mapped[float | None] = mapped_column(Float, nullable=True)
    bottom_right_x: Mapped[float | None] = mapped_column(Float, nullable=True)
    bottom_right_y: Mapped[float | None] = mapped_column(Float, nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(String, nullable=True)
    experiment_id: Mapped[str | None] = mapped_column(ForeignKey("deney.experiment_id"), nullable=True)

    kare: Mapped["Kare"] = relationship(back_populates="eslesmeler")
    referans: Mapped["Referans"] = relationship(back_populates="eslesmeler")


class Deney(Base):
    """FR_020: deney ve katki kaydi - veri bolunmesi, model surumu, ayar, sure, hata."""

    __tablename__ = "deney"

    experiment_id: Mapped[str] = mapped_column(String, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utcnow)
    config_snapshot_json: Mapped[str] = mapped_column(String)
    model_versions_json: Mapped[str] = mapped_column(String)
    data_split_json: Mapped[str] = mapped_column(String)
    ablation_setup: Mapped[str | None] = mapped_column(String, nullable=True)  # A0-A3 (gereksinim raporu)
    notes: Mapped[str | None] = mapped_column(String, nullable=True)


def get_engine(db_path: str):
    engine = create_engine(f"sqlite:///{db_path}")
    Base.metadata.create_all(engine)
    return engine


def get_session_factory(db_path: str):
    engine = get_engine(db_path)
    return sessionmaker(bind=engine)
