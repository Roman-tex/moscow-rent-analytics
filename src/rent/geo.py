"""Расстояния между точками."""

from __future__ import annotations

import numpy as np

EARTH_KM = 6371.0088


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_KM * np.arcsin(np.sqrt(a))


def nearest(lat, lon, ref_lat, ref_lon):
    """Номер ближайшей опорной точки и расстояние до неё в км."""
    lat, lon = np.asarray(lat, dtype=float), np.asarray(lon, dtype=float)
    ref_lat, ref_lon = np.asarray(ref_lat, dtype=float), np.asarray(ref_lon, dtype=float)
    d = haversine_km(lat[:, None], lon[:, None], ref_lat[None, :], ref_lon[None, :])
    return d.argmin(axis=1), d.min(axis=1)
