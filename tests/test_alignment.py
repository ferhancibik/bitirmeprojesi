import numpy as np

from uav_perception.odometry.alignment import umeyama_alignment


def test_recovers_known_scale_rotation_translation():
    rng = np.random.default_rng(0)
    source = rng.normal(size=(20, 3))

    theta = 0.3
    rotation = np.array(
        [[np.cos(theta), -np.sin(theta), 0], [np.sin(theta), np.cos(theta), 0], [0, 0, 1]]
    )
    scale = 2.5
    translation = np.array([1.0, -2.0, 0.5])

    target = (scale * (rotation @ source.T)).T + translation

    fitted = umeyama_alignment(source, target)
    assert fitted is not None
    np.testing.assert_allclose(fitted.scale, scale, atol=1e-4)
    np.testing.assert_allclose(fitted.rotation, rotation, atol=1e-4)
    np.testing.assert_allclose(fitted.translation, translation, atol=1e-4)


def test_returns_none_for_too_few_points():
    source = np.zeros((2, 3))
    target = np.zeros((2, 3))
    assert umeyama_alignment(source, target) is None


def test_returns_none_when_no_motion():
    source = np.zeros((5, 3))
    target = np.ones((5, 3))
    assert umeyama_alignment(source, target) is None
