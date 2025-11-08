"""Признаки квартиры и флаги из текста объявления."""

from __future__ import annotations

import numpy as np
import pandas as pd

TEXT_FLAGS = {
    "txt_no_pets": r"без животных|без питомцев|животные не|не рассматриваем.{0,20}животн",
    "txt_pets_ok": r"можно с животными|с животными можно|животные.{0,15}(?:можно|допускаются|рассмотрим)",
    "txt_designer_renovation": r"дизайнерск|евроремонт|авторск.{0,10}ремонт",
    "txt_needs_renovation": r"без ремонта|требует ремонта|косметический ремонт",
    "txt_new_building": r"новостро|новом доме|новый дом|жк\b|жилом комплексе",
    "txt_parking": r"парковк|паркинг|машиномест",
    "txt_view": r"видом на|вид на|панорамн",
    "txt_owner": r"от собственника|собственник|без посредников",
    "txt_no_furniture": r"без мебели|не меблир",
    "txt_concierge": r"консьерж|охраняем|закрытая территория|закрытой территори",
}


def text_flags(description: pd.Series) -> pd.DataFrame:
    text = description.fillna("").str.lower()
    return pd.DataFrame({name: text.str.contains(rx, regex=True) for name, rx in TEXT_FLAGS.items()})


def flat_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["rooms_cat"] = np.select(
        [df["is_free_layout"], df["is_studio"], df["rooms"] >= 5],
        ["свободная", "студия", "5+"],
        default=df["rooms"].fillna(-1).astype(int).astype(str),
    )
    df["floor_ratio"] = (df["floor"] / df["floors"]).clip(0, 1)
    df["is_first_floor"] = df["floor"].eq(1)
    df["is_last_floor"] = df["floor"].eq(df["floors"]) & df["floors"].gt(1)
    df["is_highrise"] = df["floors"].ge(25)
    df["log_price"] = np.log(df["price"])
    df["log_ppm2"] = np.log(df["price_per_m2"])
    df["log_area"] = np.log(df["total_area"])
    return df
