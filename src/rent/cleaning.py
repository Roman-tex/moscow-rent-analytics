"""Очистка объявлений. Каждое правило записывает, сколько строк оно убрало."""

from __future__ import annotations

import re

import numpy as np
import pandas as pd
from sklearn.neighbors import KNeighborsClassifier

from . import config

AO_CODES = {"ЦАО", "САО", "СВАО", "ВАО", "ЮВАО", "ЮАО", "ЮЗАО", "ЗАО", "СЗАО", "ЗелАО", "НАО", "ТАО"}
DUPLICATE_KEY = ["address", "total_area", "floor", "rooms"]


def commission_pct(text) -> float:
    """'без комиссии' это 0, 'комиссия 50%' это 50, остальное неизвестно."""
    if not isinstance(text, str):
        return np.nan
    if "без комиссии" in text.lower():
        return 0.0
    m = re.search(r"комиссия\s*(\d+)\s*%", text.lower())
    return float(m.group(1)) if m else np.nan


def ao_from_address(address) -> str | None:
    """Округ из начала адреса, в том числе 'НАО (Новомосковский)'."""
    if not isinstance(address, str):
        return None
    head = re.sub(r"\s*\(.*\)", "", address.split(",")[0].strip())
    return head if head in AO_CODES else None


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    """Чинит поля, строки не удаляет."""
    df = df.copy()
    df["commission_pct"] = df["commission"].map(commission_pct)
    df["ao"] = df["ao"].where(df["ao"].notna(), df["address"].map(ao_from_address))
    title = df["title"].fillna("").str.lower()
    df["is_studio"] = df["rooms"].eq(0) | title.str.contains("студия")
    df["is_free_layout"] = title.str.contains("своб. планировка", regex=False)
    df["is_apartments"] = df["property_type"].eq("апартаменты") | title.str.contains("апартамент")
    return df


def clean(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    df = prepare(raw)
    steps: list[tuple[str, int]] = []

    def drop(mask: pd.Series, reason: str) -> None:
        nonlocal df
        steps.append((reason, int(mask.sum())))
        df = df[~mask].copy()

    drop(~(df["lat"].between(*config.BBOX_LAT) & df["lon"].between(*config.BBOX_LON)), "геокодер увёл адрес за пределы Москвы")
    drop(df["property_type"].eq("комната"), "сдаётся комната, а не квартира")
    drop(df["is_short_term"].fillna(False).astype(bool), "посуточная аренда")
    drop(df["rooms"].isna() & ~df["is_free_layout"], "неизвестно число комнат")
    drop(~df["total_area"].between(10, 400), "площадь вне диапазона 10-400 м²")
    drop(~df["price_per_m2"].between(500, 15_000), "ставка вне диапазона 500-15 000 ₽ за м²")

    # Адрес, площадь, этаж и комнаты совпали. Скорее всего, это та же квартира в другом объявлении
    df["n_copies"] = df.groupby(DUPLICATE_KEY, dropna=False)["id"].transform("size")
    df = df.sort_values(["photo_count", "price"], ascending=[False, True])
    drop(df.duplicated(DUPLICATE_KEY), "вероятный дубль")

    df["ao"] = fill_ao(df)
    report = pd.DataFrame(steps, columns=["правило", "убрано строк"])
    report["доля, %"] = (report["убрано строк"] / len(raw) * 100).round(2)
    return df.sort_values("id").reset_index(drop=True), report


def fill_ao(df: pd.DataFrame, k: int = 7) -> pd.Series:
    """Несколько оставшихся пропусков округа берём у соседних объявлений."""
    ao, known = df["ao"].copy(), df["ao"].notna()
    if known.all():
        return ao
    xy = np.radians(df[["lat", "lon"]].to_numpy())
    knn = KNeighborsClassifier(k, metric="haversine").fit(xy[known], ao[known])
    ao[~known] = knn.predict(xy[~known])
    return ao
