import numpy as np

from uav_perception.reliability.detection_risk import false_positive_losses, read_ignored_regions

NONE = np.empty((0, 4))


def losses(boxes, classes, scores, gt, gt_cls, ignored=NONE):
    return false_positive_losses(
        np.array(boxes, float).reshape(-1, 4), np.array(classes), np.array(scores, float),
        np.array(gt, float).reshape(-1, 4), np.array(gt_cls), np.array(ignored, float).reshape(-1, 4),
    ).tolist()


def test_match_wrong_class_and_miss():
    out = losses([[0, 0, 10, 10], [0, 0, 10, 10], [50, 50, 60, 60]], [0, 1, 0], [0.9, 0.8, 0.7], [[0, 0, 10, 10]], [0])
    assert out == [0, 1, 1]


def test_label_confirms_only_most_confident_duplicate():
    assert losses([[0, 0, 10, 10], [0, 0, 10, 11]], [0, 0], [0.5, 0.9], [[0, 0, 10, 10]], [0]) == [1, 0]


def test_unmatched_detection_in_ignored_region_is_not_counted():
    out = losses([[0, 0, 10, 10], [80, 0, 90, 10]], [0, 0], [0.9, 0.9], [], [], [[0, 0, 40, 40]])
    assert np.isnan(out[0]) and out[1] == 1


def test_no_detections():
    assert losses([], [], [], [[0, 0, 1, 1]], [0]) == []


def test_read_ignored_regions(tmp_path):
    path = tmp_path / "a.txt"
    path.write_text("10,20,30,40,0,0,0,0\n1,1,5,5,1,4,0,0\n2,2,2,2,0,11,0,0,\n")
    assert read_ignored_regions(path).tolist() == [[10, 20, 40, 60], [2, 2, 4, 4]]
