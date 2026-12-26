import numpy as np
import pytest

from uav_perception.detection.tiling import cut_by_tile, tile_windows


def test_windows_cover_image_and_overlap():
    windows = tile_windows(1920, 1080, 3, 2, 0.2)
    covered = np.zeros((1080, 1920), int)
    for x1, y1, x2, y2 in windows:
        covered[y1:y2, x1:x2] += 1
    assert len(windows) == 6
    assert covered.min() == 1 and covered.max() >= 4
    assert len({(x2 - x1, y2 - y1) for x1, y1, x2, y2 in windows}) == 1


def test_single_tile_is_whole_image():
    assert tile_windows(101, 57, 1, 1) == [(0, 0, 101, 57)]


def test_invalid_grid_rejected():
    with pytest.raises(ValueError):
        tile_windows(100, 100, 0, 1)
    with pytest.raises(ValueError):
        tile_windows(100, 100, 2, 2, 1.0)


def test_only_inner_edges_cut():
    # Sol ust parca: sag kenari ic kenar, sol kenari goruntu kenari.
    boxes = np.array([[0, 10, 20, 30], [80, 10, 100, 30], [40, 40, 60, 60]], float)
    assert cut_by_tile(boxes, (0, 0, 100, 100), 200, 100).tolist() == [False, True, False]


class _Box:
    def __init__(self, xyxy, conf):
        self.xyxy, self.conf, self.cls = np.array([xyxy], float), [conf], [0]


class _Model:
    """Beyaz kareyi bulan sahte model: kutu, verilen pencerenin koordinatinda doner."""

    def predict(self, image, **_):
        ys, xs = np.nonzero(image[..., 0])
        boxes = [_Box([xs.min(), ys.min(), xs.max() + 1, ys.max() + 1], 0.9)] if len(xs) else []
        return [type("R", (), {"names": {0: "Tasit"}, "boxes": boxes})()]


@pytest.mark.parametrize("corner", [(150, 80), (95, 45)])  # tek parcada / parca sinirinda
def test_tiled_detector_returns_one_box_in_full_image_coordinates(corner):
    from uav_perception.detection.detector import DEFAULT_CLASS_NAME_MAP, DetectorConfig, ObjectDetector

    x, y = corner
    image = np.zeros((100, 200, 3), np.uint8)
    image[y : y + 10, x : x + 10] = 255
    detector = ObjectDetector.__new__(ObjectDetector)
    detector.cfg = DetectorConfig(model_path="yok", tile_grid=(2, 2))
    detector._model, detector._name_map = _Model(), DEFAULT_CLASS_NAME_MAP
    found = detector.detect(image)
    assert len(found) == 1
    box = found[0].box
    assert (box.top_left_x, box.top_left_y, box.bottom_right_x, box.bottom_right_y) == (x, y, x + 10, y + 10)
