"""Y2: konformal risk kontrolu (Angelopoulos vd., ICLR 2024).

Kural: puan esikten BUYUKSE karar verilir, degilse cekinilir.
Kontrol edilen kayip: L(esik) = loss * [puan > esik]. Cekinilen ornegin kaybi 0'dir,
esik arttikca L azalir; yontemin istedigi monotonluk boylece saglanir.
Inis kararinda loss = 1, alan gercekte uygun degilken "inilebilir" denmesidir.

Garanti: E[L] <= alpha. Uc siniri vardir:
  - Ortalamadir. Tek bir test kumesinde olculen risk alpha'yi biraz asabilir.
  - Payda butun orneklerdir. "Karar verilenler icindeki hata orani" (secici risk)
    ayri bir niceliktir, garanti altinda DEGILDIR; `evaluate` ikisini de raporlar.
  - Kalibrasyon ve test birimlerinin degistirilebilir olmasini ister. Ardisik kareler
    bunu saglamaz: `units` ile ucus/sekans kimligi verilirse birim sekans olur.
"""

from __future__ import annotations

import json
import math
from collections.abc import Hashable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import numpy as np

MARGINAL = "_hepsi"
_TOLERANCE = 1e-9


@dataclass(frozen=True)
class GroupThreshold:
    value: float  # +inf: her zaman cekin, -inf: her zaman karar ver
    n_units: int


@dataclass(frozen=True)
class Threshold:
    alpha: float
    groups: dict[str, GroupThreshold]

    def for_group(self, group: str | None) -> float:
        """Kalibrasyonda hic gorulmemis grup icin guvenli davranis: cekin."""
        entry = self.groups.get(MARGINAL if group is None else group)
        return math.inf if entry is None else entry.value

    def save(self, path: str | Path) -> None:
        data = {
            "alpha": self.alpha,
            "groups": {g: {"value": str(t.value), "n_units": t.n_units} for g, t in self.groups.items()},
        }
        Path(path).write_text(json.dumps(data, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> "Threshold":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(
            alpha=data["alpha"],
            groups={g: GroupThreshold(float(t["value"]), t["n_units"]) for g, t in data["groups"].items()},
        )


def _unit_weights(units: np.ndarray) -> tuple[np.ndarray, int]:
    """Her birim esit agirliktadir; birim ici ornekler bu agirligi paylasir."""
    _, inverse, counts = np.unique(units, return_inverse=True, return_counts=True)
    return 1.0 / counts[inverse], len(counts)


def _calibrate_group(
    scores: np.ndarray, losses: np.ndarray, units: np.ndarray, alpha: float, loss_bound: float
) -> GroupThreshold:
    weights, n = _unit_weights(units)
    # (n * R_hat + B) / (n + 1) <= alpha kosulunun toplam kayip cinsinden siniri.
    budget = alpha * (n + 1) - loss_bound
    if budget < -_TOLERANCE:
        return GroupThreshold(math.inf, n)  # n cok kucuk: hicbir sonlu esik garanti veremez
    order = np.argsort(-scores, kind="stable")
    cumulative = np.cumsum((weights * losses)[order])
    if cumulative[-1] <= budget + _TOLERANCE:
        return GroupThreshold(-math.inf, n)
    first_violation = int(np.argmax(cumulative > budget + _TOLERANCE))
    # Butceyi asan ornek ve onunla ayni puandakiler reddedilir (kural: puan > esik).
    return GroupThreshold(float(scores[order][first_violation]), n)


def calibrate(
    scores: Sequence[float] | np.ndarray,
    losses: Sequence[float] | np.ndarray,
    alpha: float,
    groups: Sequence[str] | np.ndarray | None = None,
    units: Sequence[Hashable] | np.ndarray | None = None,
    loss_bound: float = 1.0,
) -> Threshold:
    """Hedef risk alpha icin en gevsek gecerli esigi turetir.

    losses: karar verilirse olusacak kayip, [0, loss_bound].
    groups: verilirse her grup ayri kalibre edilir (Mondrian).
    units:  degistirilebilir birimlerin kimligi (ucus/sekans); verilmezse her ornek
            ayri birimdir. Birim kaybi, birimin o gruptaki ornek ortalamasidir.
    """
    s = np.asarray(scores, dtype=float)
    loss = np.asarray(losses, dtype=float)
    if s.ndim != 1 or s.shape != loss.shape or len(s) == 0:
        raise ValueError("scores ve losses ayni uzunlukta, bos olmayan 1B diziler olmalidir")
    if not 0.0 < alpha < loss_bound:
        raise ValueError("alpha (0, loss_bound) araliginda olmalidir")
    if not np.isfinite(s).all():
        raise ValueError("scores sonlu olmalidir")
    if not ((loss >= 0) & (loss <= loss_bound)).all():
        raise ValueError("losses [0, loss_bound] araliginda olmalidir")
    u = np.arange(len(s)) if units is None else np.asarray(units)
    g = np.full(len(s), MARGINAL) if groups is None else np.asarray(groups)
    if len(u) != len(s) or len(g) != len(s):
        raise ValueError("groups ve units, scores ile ayni uzunlukta olmalidir")
    return Threshold(
        alpha=alpha,
        groups={
            str(name): _calibrate_group(s[g == name], loss[g == name], u[g == name], alpha, loss_bound)
            for name in np.unique(g)
        },
    )


def decide(score: float, threshold: Threshold, group: str | None = None) -> Literal["karar", "cekin"]:
    return "karar" if score > threshold.for_group(group) else "cekin"


@dataclass(frozen=True)
class RiskReport:
    risk: float  # garantinin konusu: birim ortalamali E[loss * karar]
    selective_risk: float  # karar verilenlerdeki ortalama kayip (garanti disi); karar yoksa nan
    abstention_rate: float
    n_units: int


def evaluate(
    scores: Sequence[float] | np.ndarray,
    losses: Sequence[float] | np.ndarray,
    threshold: Threshold,
    groups: Sequence[str] | np.ndarray | None = None,
    units: Sequence[Hashable] | np.ndarray | None = None,
) -> RiskReport:
    s = np.asarray(scores, dtype=float)
    loss = np.asarray(losses, dtype=float)
    if groups is None:
        limits = np.full(len(s), threshold.for_group(None))
    else:
        limits = np.array([threshold.for_group(str(g)) for g in groups])
    accepted = s > limits
    weights, n = _unit_weights(np.arange(len(s)) if units is None else np.asarray(units))
    return RiskReport(
        risk=float(np.sum(weights * loss * accepted) / n),
        selective_risk=float(loss[accepted].mean()) if accepted.any() else math.nan,
        abstention_rate=float(1.0 - np.sum(weights * accepted) / n),
        n_units=n,
    )
