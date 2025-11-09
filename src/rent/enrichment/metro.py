"""Ближайшая станция метро или МЦК и время пешком до метро."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from .. import config
from ..geo import nearest

# Есть в справочнике, но не встречается ни в одном объявлении на дату сбора
EXCLUDED = {"Звенигородская"}


def load_stations(path=config.METRO_JSON) -> pd.DataFrame:
    """Справочник hh.ru. Одна станция может повторяться на нескольких линиях."""
    data = json.loads(path.read_text())
    st = pd.DataFrame(
        [(s["name"].strip(), line["name"].strip(), s["lat"], s["lng"]) for line in data["lines"] for s in line["stations"]],
        columns=["station", "line", "lat", "lon"],
    )
    # МЦД ходит как электричка, поэтому метро за него не считаем
    st = st[~st["line"].str.startswith("МЦД") & ~st["station"].isin(EXCLUDED)]
    return st.reset_index(drop=True)


def normalise(name) -> str:
    return name.lower().replace("ё", "е").strip() if isinstance(name, str) else ""


def assign_nearest(df: pd.DataFrame, stations: pd.DataFrame) -> pd.DataFrame:
    idx, dist = nearest(df["lat"], df["lon"], stations["lat"], stations["lon"])
    return pd.DataFrame(
        {"metro_near_name": stations["station"].to_numpy()[idx], "metro_near_km": dist}, index=df.index
    )


def walk_speed(df: pd.DataFrame) -> float:
    """Скорость по прямой (м/с), подобранная по минутам пешком из самих объявлений.

    Берём объявления, где указанная станция совпала с ближайшей по карте.
    Извилистость улиц и светофоры уже учтены в медиане.
    """
    same = df["metro"].map(normalise) == df["metro_near_name"].map(normalise)
    part = df[same & df["metro_mode"].eq("walk") & df["metro_minutes"].between(1, 30)]
    return float((part["metro_near_km"] * 1000 / (part["metro_minutes"] * 60)).median())


def walk_minutes(df: pd.DataFrame, speed: float) -> pd.DataFrame:
    """Минуты из объявления, если они пешие. Иначе оценка по расстоянию до ближайшей станции."""
    estimate = (df["metro_near_km"] * 1000 / speed / 60).clip(lower=1)
    from_listing = df["metro_mode"].eq("walk") & df["metro_minutes"].notna()
    return pd.DataFrame(
        {
            "metro_walk_min": np.where(from_listing, df["metro_minutes"], estimate).round(1),
            "metro_walk_source": np.where(from_listing, "listing", "estimate"),
        },
        index=df.index,
    )
