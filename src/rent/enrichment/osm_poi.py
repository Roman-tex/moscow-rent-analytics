"""Магазины, кафе, учёба и медицина вокруг дома по OpenStreetMap.

Точечные запросы к Overpass на каждую квартиру медленные и часто падают.
Поэтому скачиваем все объекты Москвы на дату сбора объявлений и считаем соседей локально.
Данные: участники OpenStreetMap, лицензия ODbL.
"""

from __future__ import annotations

import time

import numpy as np
import pandas as pd
import requests
from sklearn.neighbors import BallTree

from .. import config
from ..geo import EARTH_KM

OVERPASS = "https://overpass-api.de/api/interpreter"
DATE = "2025-11-07T00:00:00Z"
TAGS = {
    "shops": [("shop", None)],
    "cafes": [("amenity", v) for v in ("cafe", "restaurant", "fast_food")],
    "education": [("amenity", v) for v in ("school", "college", "university", "kindergarten")],
    "healthcare": [("amenity", v) for v in ("hospital", "clinic", "pharmacy", "dentist")],
}


def query(key: str, value: str | None) -> str:
    bbox = f"{config.BBOX_LAT[0]},{config.BBOX_LON[0]},{config.BBOX_LAT[1]},{config.BBOX_LON[1]}"
    tag = f'["{key}"="{value}"]' if value else f'["{key}"]'
    return f'[out:json][timeout:250][date:"{DATE}"];node{tag}({bbox});out body qt;'


def download(attempts: int = 8) -> pd.DataFrame:
    frames = []
    for category, tags in TAGS.items():
        for key, value in tags:
            for i in range(attempts):
                r = requests.post(OVERPASS, data={"data": query(key, value)}, timeout=300)
                if r.ok:
                    break
                time.sleep(15 * (i + 1))
            r.raise_for_status()
            frames.append(to_frame(category, r.json()["elements"]))
    return pd.concat(frames, ignore_index=True).drop_duplicates(["category", "osm_id"])


def to_frame(category: str, elements: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "category": category,
            "osm_id": [e["id"] for e in elements],
            "lat": [e["lat"] for e in elements],
            "lon": [e["lon"] for e in elements],
        }
    )


def count_around(lat, lon, poi: pd.DataFrame, radius_m: float = 500) -> pd.DataFrame:
    points = np.radians(np.column_stack([lat, lon]))
    out = {}
    for category, part in poi.groupby("category"):
        tree = BallTree(np.radians(part[["lat", "lon"]].to_numpy()), metric="haversine")
        out[f"infra_{category}"] = tree.query_radius(points, radius_m / 1000 / EARTH_KM, count_only=True)
    frame = pd.DataFrame(out)
    frame["infra_total"] = frame.sum(axis=1)
    return frame
