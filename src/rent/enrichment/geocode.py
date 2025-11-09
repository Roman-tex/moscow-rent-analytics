"""Координаты по адресу через Яндекс Геокодер. Ключ лежит в .env."""

from __future__ import annotations

import requests

from .. import config

URL = "https://geocode-maps.yandex.ru/1.x/"


def geocode(address: str) -> tuple[float, float] | None:
    r = requests.get(
        URL,
        params={"apikey": config.secret("YANDEX_GEOCODER_KEY"), "geocode": f"Москва, {address}", "format": "json"},
        timeout=10,
    )
    r.raise_for_status()
    found = r.json()["response"]["GeoObjectCollection"]["featureMember"]
    if not found:
        return None
    lon, lat = map(float, found[0]["GeoObject"]["Point"]["pos"].split())
    inside = config.BBOX_LAT[0] <= lat <= config.BBOX_LAT[1] and config.BBOX_LON[0] <= lon <= config.BBOX_LON[1]
    return (lat, lon) if inside else None
