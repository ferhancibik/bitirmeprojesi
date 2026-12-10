import numpy as np
import pytest

from uav_perception.evaluation.metrics import (
    average_precision,
    bonferroni_confidence_level,
    false_acceptance_rate,
    false_suitable_rate,
    macro_f1,
    mean_euclidean_error,
    paired_bootstrap_ci,
    positive_recall,
    rmse,
    suitable_area_recall,
)
from uav_perception.schema import BoundingBox


def box(x1, y1, x2, y2):
    return BoundingBox(top_left_x=x1, top_left_y=y1, bottom_right_x=x2, bottom_right_y=y2)


def test_average_precision_perfect_match_is_one():
    gt = [box(0, 0, 10, 10)]
    pred = [box(0, 0, 10, 10)]
    ap = average_precision(pred, [0.9], gt, iou_threshold=0.5)
    assert ap == pytest.approx(1.0)


def test_average_precision_no_prediction_is_zero():
    gt = [box(0, 0, 10, 10)]
    ap = average_precision([], [], gt, iou_threshold=0.5)
    assert ap == 0.0


def test_average_precision_no_ground_truth_is_nan():
    pred = [box(0, 0, 10, 10)]
    ap = average_precision(pred, [0.9], [], iou_threshold=0.5)
    assert np.isnan(ap)


def test_macro_f1_perfect_predictions():
    y_true = [0, 1, 2, 0, 1, 2]
    y_pred = [0, 1, 2, 0, 1, 2]
    assert macro_f1(y_true, y_pred, labels=[0, 1, 2]) == pytest.approx(1.0)


def test_false_suitable_rate_counts_only_truly_unsuitable():
    predicted = [True, True, False, True]
    ground_truth = [True, False, False, True]
    # truly unsuitable indices: 1,2 -> predicted suitable among them: idx1 (True) -> 1/2
    assert false_suitable_rate(predicted, ground_truth) == pytest.approx(0.5)


def test_suitable_area_recall():
    predicted = [True, False, True]
    ground_truth = [True, True, True]
    assert suitable_area_recall(predicted, ground_truth) == pytest.approx(2 / 3)


def test_false_acceptance_rate_denominator_is_target_absent():
    matches_found = [True, False, True, False]
    target_present = [True, True, False, False]
    # absent indices: 2,3 -> accepted when absent: idx2 (True) -> 1/2
    assert false_acceptance_rate(matches_found, target_present) == pytest.approx(0.5)


def test_positive_recall():
    matches_found = [True, False, True]
    target_present = [True, True, False]
    assert positive_recall(matches_found, target_present) == pytest.approx(0.5)


def test_mean_euclidean_error_and_rmse():
    pred = np.array([[0.0, 0.0, 0.0], [3.0, 4.0, 0.0]])
    gt = np.array([[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]])
    assert mean_euclidean_error(pred, gt) == pytest.approx(2.5)  # (0 + 5) / 2
    assert rmse(pred, gt) == pytest.approx(np.sqrt((0 + 25) / 2))


def test_bonferroni_confidence_level_matches_report():
    assert bonferroni_confidence_level(4, 0.05) == pytest.approx(0.9875)


def test_paired_bootstrap_favors_hypothesis_when_clearly_better():
    rng = np.random.default_rng(0)
    baseline = rng.normal(0.5, 0.01, size=20)
    improved = baseline + 0.2  # buyuk, acik bir iyilesme
    result = paired_bootstrap_ci(improved, baseline, n_resamples=500, confidence_level=0.95)
    assert result.favors_hypothesis is True
    assert result.observed_diff == pytest.approx(0.2, abs=0.05)
