"""Tespitleri gercek etiketle eslestirip konformal kayba (1 = yanlis tespit) cevirir."""

from __future__ import annotations

from pathlib import Path

import numpy as np

IGNORED_CATEGORIES = (0, 11)  # VisDrone: ignored-regions, others


def _intersection(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    top_left = np.maximum(a[:, None, :2], b[None, :, :2])
    bottom_right = np.minimum(a[:, None, 2:], b[None, :, 2:])
    return np.prod(np.clip(bottom_right - top_left, 0, None), axis=2)


def _area(boxes: np.ndarray) -> np.ndarray:
    return np.prod(np.clip(boxes[:, 2:] - boxes[:, :2], 0, None), axis=1)


def false_positive_losses(
    boxes: np.ndarray,
    classes: np.ndarray,
    scores: np.ndarray,
    gt_boxes: np.ndarray,
    gt_classes: np.ndarray,
    ignored_boxes: np.ndarray,
    iou_threshold: float = 0.5,
) -> np.ndarray:
    """Her tespit icin 0 (dogru), 1 (yanlis) ya da nan (yoksayilan bolgede, sayilmaz).

    Guven sirasiyla, ayni siniftaki en yuksek IoU'lu bos etikete eslenir; bir etiket en cok bir
    tespiti dogrular, ikinci kutu yanlistir.
    """
    losses = np.ones(len(boxes))
    if len(boxes) == 0:
        return losses
    if len(gt_boxes):
        inter = _intersection(boxes, gt_boxes)
        iou = inter / np.maximum(_area(boxes)[:, None] + _area(gt_boxes)[None] - inter, 1e-9)
        iou[classes[:, None] != gt_classes[None]] = 0.0
        for i in np.argsort(-scores, kind="stable"):
            j = int(np.argmax(iou[i]))
            if iou[i, j] >= iou_threshold:
                losses[i] = 0.0
                iou[:, j] = 0.0
    if len(ignored_boxes):
        inside = _intersection(boxes, ignored_boxes).max(axis=1) / np.maximum(_area(boxes), 1e-9)
        losses[(losses == 1.0) & (inside >= 0.5)] = np.nan
    return losses


def read_ignored_regions(annotation: str | Path) -> np.ndarray:
    """VisDrone .txt dosyasindaki yoksayilan bolgeler, xyxy."""
    rows = [line.split(",") for line in Path(annotation).read_text(encoding="utf-8").splitlines() if line.strip()]
    boxes = [[float(v) for v in r[:4]] for r in rows if int(r[5]) in IGNORED_CATEGORIES]
    xywh = np.array(boxes, dtype=float).reshape(-1, 4)
    return np.hstack([xywh[:, :2], xywh[:, :2] + xywh[:, 2:]])
