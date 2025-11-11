import numpy as np
import pandas as pd
import pytest

from rent import cleaning, index, model
from rent.enrichment import metro
from rent.geo import haversine_km, nearest


def test_haversine():
    # От Красной площади до главного здания МГУ около 8 км
    assert haversine_km(55.7539, 37.6208, 55.7033, 37.5302) == pytest.approx(8.0, abs=0.1)


def test_nearest():
    idx, dist = nearest([55.75], [37.62], [55.0, 55.751, 56.0], [37.0, 37.621, 38.0])
    assert idx[0] == 1 and dist[0] < 0.2


def test_commission():
    assert cleaning.commission_pct("без комиссии, залог 50 000 ₽") == 0
    assert cleaning.commission_pct("комиссия 50%, залог") == 50
    assert np.isnan(cleaning.commission_pct(None))


def test_ao_from_address():
    assert cleaning.ao_from_address("НАО (Новомосковский), улица Саларьевская, 10к2") == "НАО"
    assert cleaning.ao_from_address("ЦАО, р-н Арбат, улица Арбат, 1") == "ЦАО"
    assert cleaning.ao_from_address("р-н Новая Москва, д. Дудкино") is None


def test_scores_stay_in_bounds():
    s = index.metro_score(pd.Series([1, 5, 10, 30, 90]))
    c = index.center_score(pd.Series([0.5, 2, 10, 40, 60]))
    assert s.between(0, 1).all() and s.is_monotonic_decreasing
    assert c.iloc[0] == 1 and c.iloc[-1] == 0 and c.is_monotonic_decreasing
    assert index.infra_score(pd.Series([0, 280, 1000])).tolist() == [0, 1, 1]


def test_walk_minutes_trust_the_listing():
    df = pd.DataFrame(
        {"metro_mode": ["walk", "walk", "transit"], "metro_minutes": [3, 25, 5], "metro_near_km": [0.3, 0.3, 0.3]}
    )
    out = metro.walk_minutes(df, speed=1.0)
    assert out["metro_walk_min"].tolist() == [3.0, 25.0, 5.0]
    assert out["metro_walk_source"].tolist() == ["listing", "listing", "estimate"]


def test_segments():
    seg = model.segments(pd.Series([70, 100, 130]), pd.Series([100, 100, 100]))
    assert seg.tolist() == ["дешевле оценки", "около оценки", "дороже оценки"]
