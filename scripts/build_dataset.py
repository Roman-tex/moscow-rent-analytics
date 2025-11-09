"""Собирает датасет: очистка объявлений, затем метро, инфраструктура и индекс."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from rent import cleaning, config, features, index  # noqa: E402
from rent.enrichment import metro, osm_poi  # noqa: E402
from rent.geo import haversine_km  # noqa: E402

KEEP = [
    "id", "title", "price", "price_per_m2", "rooms", "total_area", "floor", "floors", "property_type",
    "address", "ao", "district", "lat", "lon", "metro", "metro_minutes", "metro_mode",
    "commission", "deposit_amount", "counters_included", "is_short_term", "photo_count", "scraped_at",
]  # fmt: skip


def load_listings() -> pd.DataFrame:
    """Исходный CSV с текстами лежит только локально. В репозитории копия без текстов и ссылок."""
    if config.RAW_CSV.exists():
        raw = pd.read_csv(config.RAW_CSV, low_memory=False)
        listings = pd.concat([raw[KEEP], features.text_flags(raw["description"])], axis=1)
        listings.to_parquet(config.LISTINGS, index=False)
    return pd.read_parquet(config.LISTINGS)


def enrich(df: pd.DataFrame) -> pd.DataFrame:
    df = df.join(metro.assign_nearest(df, metro.load_stations()))
    df = df.join(metro.walk_minutes(df, metro.walk_speed(df)))
    df["center_km"] = haversine_km(df["lat"], df["lon"], config.CENTER_LAT, config.CENTER_LON).round(3)
    df = df.join(osm_poi.count_around(df["lat"], df["lon"], pd.read_parquet(config.OSM_POI)))
    df = df.join(index.accessibility(df))
    return features.flat_features(df)


def main() -> None:
    raw = load_listings()
    clean, report = cleaning.clean(raw)
    enriched = enrich(clean)
    config.PROCESSED.mkdir(parents=True, exist_ok=True)
    enriched.to_parquet(config.ENRICHED, index=False)
    print(report.to_string(index=False))
    print(f"{len(raw)} объявлений на входе, {len(enriched)} на выходе")


if __name__ == "__main__":
    main()
