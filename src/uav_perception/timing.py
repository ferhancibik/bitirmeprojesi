"""Asama basina sure olcumu (kare suresi ve karar gecikmesi, ms)."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from time import perf_counter

import numpy as np

TOTAL = "toplam"


class TimingSink:
    """Tek bir karenin asama surelerini biriktirir (ayni asama tekrar ederse toplanir)."""

    def __init__(self) -> None:
        self.durations_ms: dict[str, float] = {}

    def record(self, name: str, duration_ms: float) -> None:
        self.durations_ms[name] = self.durations_ms.get(name, 0.0) + duration_ms


@contextmanager
def stage(name: str, sink: TimingSink) -> Iterator[None]:
    """Asama suresini olcer; asama hata verse bile sureyi yazar."""
    start = perf_counter()
    try:
        yield
    finally:
        sink.record(name, (perf_counter() - start) * 1000.0)


def summarize(rows: Iterable[tuple[str, float]]) -> dict[str, dict[str, float]]:
    """(asama, sure_ms) satirlarindan asama basina n / p50 / p95 / maks."""
    grouped: dict[str, list[float]] = defaultdict(list)
    for name, value in rows:
        grouped[name].append(value)
    return {
        name: {
            "n": len(values),
            "p50": float(np.percentile(values, 50)),
            "p95": float(np.percentile(values, 95)),
            "maks": float(np.max(values)),
        }
        for name, values in grouped.items()
    }
