"""Veri Tasarimi (gereksinim raporu 6.3) anahtarlarinin/iliskilerinin
SQLAlchemy semasinda dogru kuruldugunu dogrular."""

import pytest
from sqlalchemy.exc import IntegrityError

from uav_perception.db import Deney, Eslesme, Gozlem, Kare, Konum, Oturum, Referans, get_session_factory


@pytest.fixture()
def session(tmp_path):
    db_path = tmp_path / "test.sqlite3"
    factory = get_session_factory(str(db_path))
    with factory() as s:
        yield s


def test_oturum_kare_iliskisi(session):
    oturum = Oturum(session_id="s1")
    session.add(oturum)
    session.flush()

    kare = Kare(
        session_id="s1", sira_no=1, frame_url="local://1", image_path="x.jpg", image_width=640, image_height=480
    )
    session.add(kare)
    session.commit()

    assert session.query(Kare).filter_by(session_id="s1", sira_no=1).count() == 1
    assert oturum.kareler[0].frame_id == kare.frame_id


def test_session_sira_no_unique_constraint(session):
    session.add(Oturum(session_id="s1"))
    session.flush()
    session.add(
        Kare(session_id="s1", sira_no=1, frame_url="a", image_path="a.jpg", image_width=1, image_height=1)
    )
    session.commit()

    session.add(
        Kare(session_id="s1", sira_no=1, frame_url="b", image_path="b.jpg", image_width=1, image_height=1)
    )
    with pytest.raises(IntegrityError):
        session.commit()


def test_gozlem_and_konum_linked_to_kare(session):
    session.add(Oturum(session_id="s1"))
    session.flush()
    kare = Kare(session_id="s1", sira_no=1, frame_url="a", image_path="a.jpg", image_width=1, image_height=1)
    session.add(kare)
    session.flush()

    session.add(
        Gozlem(
            frame_id=kare.frame_id,
            cls=0,
            top_left_x=0,
            top_left_y=0,
            bottom_right_x=10,
            bottom_right_y=10,
            moving_status=1,
            landing_status=-1,
        )
    )
    session.add(Konum(frame_id=kare.frame_id, health_status=0, pred_x=1.0, pred_y=2.0, pred_z=3.0))
    session.commit()

    assert len(kare.gozlemler) == 1
    assert kare.konum.pred_x == 1.0


def test_referans_and_eslesme(session):
    session.add(Oturum(session_id="s1"))
    session.flush()
    kare = Kare(session_id="s1", sira_no=1, frame_url="a", image_path="a.jpg", image_width=1, image_height=1)
    ref = Referans(
        session_id="s1",
        reference_url="ref/1",
        image_path="ref.jpg",
        frame_start_image_url="a",
        frame_end_image_url="z",
    )
    session.add_all([kare, ref])
    session.flush()

    session.add(Eslesme(frame_id=kare.frame_id, reference_id=ref.reference_id, found=True, inlier_count=10))
    session.commit()

    assert len(ref.eslesmeler) == 1
    assert ref.eslesmeler[0].found is True


def test_deney_experiment_id_as_primary_key(session):
    session.add(Deney(experiment_id="exp_1", config_snapshot_json="{}", model_versions_json="{}", data_split_json="{}"))
    session.commit()
    assert session.get(Deney, "exp_1") is not None
