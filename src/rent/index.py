"""Индекс доступности квартиры от 0 до 1: метро, центр и инфраструктура рядом."""

from __future__ import annotations

import numpy as np
import pandas as pd

# Экспертные веса. Насколько от них зависит результат, проверяется в ноутбуке 03
WEIGHTS = {"metro": 0.4, "center": 0.3, "infra": 0.3}


def metro_score(walk_min: pd.Series, full: float = 5, zero: float = 30) -> pd.Series:
    """До 5 минут пешком оценка 1, от 30 минут оценка 0, между ними линейно."""
    return ((zero - walk_min) / (zero - full)).clip(0, 1)


def center_score(km: pd.Series, full: float = 2, zero: float = 40) -> pd.Series:
    """Логарифм: разница между 2 и 6 км заметнее, чем между 30 и 34 км."""
    return (1 - np.log(km.clip(lower=full) / full) / np.log(zero / full)).clip(0, 1)


def infra_score(total: pd.Series, full: int = 280) -> pd.Series:
    """Логарифм числа объектов в 500 м. Больше 280 бывает примерно у 5% квартир."""
    return (np.log1p(total) / np.log1p(full)).clip(0, 1)


def accessibility(df: pd.DataFrame, weights: dict[str, float] | None = None) -> pd.DataFrame:
    w = weights or WEIGHTS
    out = pd.DataFrame(
        {
            "score_metro": metro_score(df["metro_walk_min"]),
            "score_center": center_score(df["center_km"]),
            "score_infra": infra_score(df["infra_total"]),
        }
    )
    total = sum(w.values())
    out["accessibility"] = sum(w[k] * out[f"score_{k}"] for k in w) / total
    return out.round(4)
