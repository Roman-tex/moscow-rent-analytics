"""Единый стиль графиков проекта (палитра проверена на различимость при дальтонизме)."""

from __future__ import annotations

import matplotlib as mpl
import matplotlib.pyplot as plt

from . import config

SURFACE = "#fcfcfb"
TEXT = "#0b0b0b"
TEXT_2 = "#52514e"
MUTED = "#8a8984"
GRID = "#e6e5e0"

BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
SERIES = [BLUE, ORANGE, AQUA]
SEQUENTIAL = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]
DIVERGING = {"neg": BLUE, "mid": "#d9d8d3", "pos": ORANGE}


def setup() -> None:
    mpl.rcParams.update(
        {
            "figure.facecolor": SURFACE,
            "axes.facecolor": SURFACE,
            "savefig.facecolor": SURFACE,
            "figure.dpi": 110,
            "savefig.dpi": 160,
            "font.size": 10,
            "axes.titlesize": 12,
            "axes.titleweight": "bold",
            "axes.titlelocation": "left",
            "axes.labelcolor": TEXT_2,
            "axes.edgecolor": GRID,
            "axes.linewidth": 0.8,
            "axes.grid": True,
            "axes.axisbelow": True,
            "axes.grid.axis": "y",
            "grid.color": GRID,
            "grid.linewidth": 0.6,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "xtick.color": TEXT_2,
            "ytick.color": TEXT_2,
            "text.color": TEXT,
            "axes.prop_cycle": mpl.cycler(color=SERIES),
            "lines.linewidth": 2,
            "legend.frameon": False,
            "patch.linewidth": 0,
        }
    )


def thousands(x, _pos=None) -> str:
    return f"{x / 1000:,.0f}k".replace(",", " ")


def save(fig, name: str) -> None:
    config.FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(config.FIGURES / f"{name}.png", bbox_inches="tight")


def title(ax, main: str, sub: str | None = None) -> None:
    """Вывод в заголовке, пояснение в подзаголовке."""
    ax.set_title(main, pad=22 if sub else 8)
    if sub:
        ax.text(0, 1.015, sub, transform=ax.transAxes, color=TEXT_2, fontsize=9, va="bottom")


__all__ = ["setup", "save", "title", "thousands", "plt", "SERIES", "BLUE", "ORANGE", "AQUA", "MUTED", "TEXT_2"]
