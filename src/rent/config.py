"""Пути, константы и ключи."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
PROCESSED = ROOT / "data" / "processed"
REFERENCE = ROOT / "data" / "reference"
FIGURES = ROOT / "reports" / "figures"

RAW_CSV = RAW / "cian_listings_2025-11-07.csv"
LISTINGS = RAW / "cian_listings.parquet"
METRO_JSON = REFERENCE / "hh_metro_moscow.json"
OSM_POI = REFERENCE / "osm_poi_moscow.parquet"
CLEAN = INTERIM / "listings_clean.parquet"
ENRICHED = PROCESSED / "listings_enriched.parquet"

# Красная площадь
CENTER_LAT, CENTER_LON = 55.753930, 37.620795
# Старая и новая Москва с запасом. Всё, что снаружи, считаем ошибкой геокодера
BBOX_LAT, BBOX_LON = (55.10, 56.05), (36.80, 37.97)

load_dotenv(ROOT / ".env")


def secret(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Нет переменной {name}. Скопируйте .env.example в .env и заполните.")
    return value
