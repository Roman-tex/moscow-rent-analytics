"""Оценка рыночной ставки аренды.

Предсказываем логарифм цены, чтобы ошибка в процентах была одинаково важна для студии и пентхауса.
Залог не берём: он почти всегда равен месячной ставке, то есть подсказывает ответ.
Фото и число копий тоже не берём: они описывают объявление, а не квартиру.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import RidgeCV
from sklearn.model_selection import GroupKFold, KFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .features import TEXT_FLAGS

TARGET = "log_price"
CATEGORICAL = ["ao", "rooms_cat"]
NUMERIC = ["log_area", "floor", "floors", "floor_ratio", "log_center_km", "metro_walk_min", "log_infra", "commission_pct"]
BOOLEAN = ["is_apartments", "is_first_floor", "is_last_floor", "is_highrise", "counters_included", *TEXT_FLAGS]
GEO = ["lat", "lon"]
BASELINE, RIDGE, BOOSTING = "Медиана ₽/м² по округу и комнатам", "Ridge-регрессия", "Градиентный бустинг"
FEATURES = {RIDGE: CATEGORICAL + NUMERIC + BOOLEAN, BOOSTING: CATEGORICAL + NUMERIC + BOOLEAN + GEO}


def model_frame(df: pd.DataFrame, quantile: float = 0.995) -> pd.DataFrame:
    """Без верхних 0,5% по цене: элитное жильё живёт по другим правилам."""
    cap = df["price"].quantile(quantile)
    out = df[df["price"] <= cap].reset_index(drop=True)
    out[BOOLEAN] = out[BOOLEAN].astype(float)
    out["log_center_km"] = np.log(out["center_km"])
    out["log_infra"] = np.log1p(out["infra_total"])
    out["metro_walk_min"] = out["metro_walk_min"].clip(upper=60)
    return out


def spatial_groups(df: pd.DataFrame, n_blocks: int = 40) -> np.ndarray:
    return KMeans(n_blocks, n_init=10, random_state=42).fit_predict(df[GEO])


def make(name: str):
    onehot = OneHotEncoder(handle_unknown="ignore", sparse_output=False)
    if name == RIDGE:
        numbers = make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler())
        pre = ColumnTransformer([("cat", onehot, CATEGORICAL), ("num", numbers, NUMERIC + BOOLEAN)])
        return make_pipeline(pre, RidgeCV(alphas=np.logspace(-2, 3, 20)))
    pre = ColumnTransformer([("cat", onehot, CATEGORICAL)], remainder="passthrough")
    boosting = HistGradientBoostingRegressor(
        learning_rate=0.05, max_iter=800, min_samples_leaf=30, l2_regularization=1.0, early_stopping=True, random_state=42
    )
    return make_pipeline(pre, boosting)


def baseline(train: pd.DataFrame, test: pd.DataFrame) -> np.ndarray:
    by_both = train.groupby(["ao", "rooms_cat"])["price_per_m2"].median()
    by_ao = train.groupby("ao")["price_per_m2"].median()
    rate = pd.Series(by_both.reindex(pd.MultiIndex.from_frame(test[["ao", "rooms_cat"]])).to_numpy(), index=test.index)
    rate = rate.fillna(test["ao"].map(by_ao)).fillna(train["price_per_m2"].median())
    return np.log(rate * test["total_area"]).to_numpy()


def out_of_fold(df: pd.DataFrame, groups: np.ndarray | None = None, n_splits: int = 5) -> dict[str, np.ndarray]:
    """Прогнозы для каждой квартиры моделью, которая её не видела.

    С groups на проверку уходят целые куски города, иначе соседи по дому попадут и в обучение, и в проверку.
    """
    if groups is None:
        splits = list(KFold(n_splits, shuffle=True, random_state=42).split(df))
    else:
        splits = list(GroupKFold(n_splits).split(df, groups=groups))
    pred = {name: np.empty(len(df)) for name in (BASELINE, RIDGE, BOOSTING)}
    for tr, te in splits:
        train, test = df.iloc[tr], df.iloc[te]
        pred[BASELINE][te] = baseline(train, test)
        for name, cols in FEATURES.items():
            pred[name][te] = make(name).fit(train[cols], train[TARGET]).predict(test[cols])
    return pred


def metrics(y_log, pred_log) -> dict[str, float]:
    y, p = np.exp(np.asarray(y_log)), np.exp(pred_log)
    ape = np.abs(p - y) / y
    resid = np.asarray(y_log) - pred_log
    return {
        "медианная ошибка, %": np.median(ape) * 100,
        "MAPE, %": ape.mean() * 100,
        "MAE, ₽": np.abs(p - y).mean(),
        "ошибка до 15%, доля": (ape <= 0.15).mean() * 100,
        "R² (log)": 1 - (resid**2).sum() / ((y_log - np.mean(y_log)) ** 2).sum(),
    }


def segments(price: pd.Series, fair: pd.Series, threshold: float = 0.15) -> pd.Series:
    gap = price / fair - 1
    return pd.cut(gap, [-np.inf, -threshold, threshold, np.inf], labels=["дешевле оценки", "около оценки", "дороже оценки"])
