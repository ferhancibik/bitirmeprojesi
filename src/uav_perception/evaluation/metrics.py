"""Basari olculeri (gereksinim raporu 9.1 "Dogrulama ve karsilastirma plani").

- Nesne tespiti: IoU=0.50 esikli AP/mAP (sinif ve nesne boyutuna gore).
- Hareket: makro F1 ve karisiklik matrisi.
- Inis uygunlugu: yanlis uygun orani (gercekte uygun olmayanlar icinde
  uygun bildirilenlerin orani) + uygun alani bulma orani.
- Referans: IoU 0.25 ve 0.50 icin ayri; yanlis kabul oraninin paydasi
  HEDEFIN BULUNMADIGI referans-kare ciftleri.
- Konum: E = (1/N) * sum ||p_hat_i - p_i||  [m] (gereksinim raporu formulu).
- Istatistik: ucuş/oturum duzeyinde eslı bootstrap (varsayilan 5000 tekrar)
  + Bonferroni duzeltmesi (varsayilan 4 karsilastirma, %98.75 CI).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from uav_perception.schema import BoundingBox


# --------------------------------------------------------------------- mAP
def average_precision(
    pred_boxes: list[BoundingBox],
    pred_scores: list[float],
    gt_boxes: list[BoundingBox],
    iou_threshold: float = 0.50,
) -> float:
    """Tek sinif, tek oturum/kare kumesi icin AP (COCO tarzi tum-nokta
    interpolasyonu). pred_* ve gt_boxes ayni kareye ait olabilir; cagiran
    taraf kareleri birlestirip bu fonksiyona tek listeler halinde verir."""
    if len(gt_boxes) == 0:
        return float("nan")
    if len(pred_boxes) == 0:
        return 0.0

    order = np.argsort(-np.asarray(pred_scores))
    matched_gt: set[int] = set()
    tp = np.zeros(len(order))
    fp = np.zeros(len(order))

    for rank, idx in enumerate(order):
        box = pred_boxes[idx]
        best_iou, best_gt = 0.0, -1
        for gi, gt in enumerate(gt_boxes):
            if gi in matched_gt:
                continue
            iou = box.iou(gt)
            if iou > best_iou:
                best_iou, best_gt = iou, gi
        if best_iou >= iou_threshold and best_gt >= 0:
            tp[rank] = 1
            matched_gt.add(best_gt)
        else:
            fp[rank] = 1

    tp_cum = np.cumsum(tp)
    fp_cum = np.cumsum(fp)
    recall = tp_cum / len(gt_boxes)
    precision = tp_cum / np.maximum(tp_cum + fp_cum, 1e-9)

    # tum-nokta interpolasyonu: precision'i azalmayan hale getir (sagdan sola kumulatif max)
    for i in range(len(precision) - 2, -1, -1):
        precision[i] = max(precision[i], precision[i + 1])

    recall = np.concatenate(([0.0], recall))
    precision = np.concatenate(([precision[0] if len(precision) else 1.0], precision))
    return float(np.sum((recall[1:] - recall[:-1]) * precision[1:]))


def mean_average_precision(ap_by_class: dict[int, float]) -> float:
    values = [v for v in ap_by_class.values() if not np.isnan(v)]
    return float(np.mean(values)) if values else float("nan")


# -------------------------------------------------------------- siniflama
def confusion_counts(y_true: list[int], y_pred: list[int], labels: list[int]) -> np.ndarray:
    idx = {label: i for i, label in enumerate(labels)}
    matrix = np.zeros((len(labels), len(labels)), dtype=int)
    for t, p in zip(y_true, y_pred):
        matrix[idx[t], idx[p]] += 1
    return matrix


def macro_f1(y_true: list[int], y_pred: list[int], labels: list[int]) -> float:
    matrix = confusion_counts(y_true, y_pred, labels)
    f1s = []
    for i in range(len(labels)):
        tp = matrix[i, i]
        fp = matrix[:, i].sum() - tp
        fn = matrix[i, :].sum() - tp
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
        f1s.append(f1)
    return float(np.mean(f1s))


# --------------------------------------------------------------- inis alani
def false_suitable_rate(predicted_suitable: list[bool], ground_truth_suitable: list[bool]) -> float:
    """Payda: GERCEKTE uygun olmayan alanlar. Pay: bunlarin icinde uygun bildirilenler."""
    truly_unsuitable = [i for i, gt in enumerate(ground_truth_suitable) if not gt]
    if not truly_unsuitable:
        return float("nan")
    false_positive = sum(1 for i in truly_unsuitable if predicted_suitable[i])
    return false_positive / len(truly_unsuitable)


def suitable_area_recall(predicted_suitable: list[bool], ground_truth_suitable: list[bool]) -> float:
    truly_suitable = [i for i, gt in enumerate(ground_truth_suitable) if gt]
    if not truly_suitable:
        return float("nan")
    hit = sum(1 for i in truly_suitable if predicted_suitable[i])
    return hit / len(truly_suitable)


# ---------------------------------------------------------------- referans
def false_acceptance_rate(matches_found: list[bool], target_present: list[bool]) -> float:
    """Payda: hedefin BULUNMADIGI referans-kare ciftleri (gereksinim raporu)."""
    absent = [i for i, present in enumerate(target_present) if not present]
    if not absent:
        return float("nan")
    accepted_when_absent = sum(1 for i in absent if matches_found[i])
    return accepted_when_absent / len(absent)


def positive_recall(matches_found: list[bool], target_present: list[bool]) -> float:
    present = [i for i, p in enumerate(target_present) if p]
    if not present:
        return float("nan")
    found = sum(1 for i in present if matches_found[i])
    return found / len(present)


# ------------------------------------------------------------------- konum
def mean_euclidean_error(pred_positions: np.ndarray, gt_positions: np.ndarray) -> float:
    """E = (1/N) * sum ||p_hat_i - p_i|| [m] (gereksinim raporu formulu, 9.1)."""
    diffs = pred_positions - gt_positions
    return float(np.mean(np.linalg.norm(diffs, axis=1)))


def rmse(pred_positions: np.ndarray, gt_positions: np.ndarray) -> float:
    """Resmi depoda kullanilan RMSE; ortalama Oklid hatasindan AYRI raporlanir."""
    diffs = pred_positions - gt_positions
    return float(np.sqrt(np.mean(np.sum(diffs**2, axis=1))))


# --------------------------------------------------------------- istatistik
@dataclass
class PairedBootstrapResult:
    observed_diff: float
    ci_lower: float
    ci_upper: float
    favors_hypothesis: bool  # alt sinir sifirin ustunde


def paired_bootstrap_ci(
    metric_improved: np.ndarray,
    metric_baseline: np.ndarray,
    n_resamples: int = 5000,
    confidence_level: float = 0.9875,
    higher_is_better: bool = True,
    random_state: int | None = 42,
) -> PairedBootstrapResult:
    """Ayni ucus/oturumlarin eslı secildigi bootstrap (Efron, 1979).

    metric_improved/metric_baseline: her uçuş/oturum icin onceden
    hesaplanmis basari degeri (ayni sira, ayni ucuslar). Fark, iyilesme
    pozitif olacak sekilde hesaplanir (higher_is_better=False ise ters
    cevrilir - orn. hata oranlari icin).
    """
    assert metric_improved.shape == metric_baseline.shape
    n = metric_improved.shape[0]
    rng = np.random.default_rng(random_state)

    diff = metric_improved - metric_baseline
    if not higher_is_better:
        diff = -diff
    observed = float(np.mean(diff))

    resampled = np.empty(n_resamples)
    for i in range(n_resamples):
        idx = rng.integers(0, n, size=n)
        resampled[i] = np.mean(diff[idx])

    alpha = 1 - confidence_level
    lower = float(np.percentile(resampled, 100 * (alpha / 2)))
    upper = float(np.percentile(resampled, 100 * (1 - alpha / 2)))
    return PairedBootstrapResult(observed, lower, upper, favors_hypothesis=lower > 0)


def bonferroni_confidence_level(num_comparisons: int = 4, family_alpha: float = 0.05) -> float:
    """4 ana karsilastirma icin %98.75 CI = 1 - 0.05/4 (gereksinim raporu 3. bolum)."""
    return 1 - (family_alpha / num_comparisons)
