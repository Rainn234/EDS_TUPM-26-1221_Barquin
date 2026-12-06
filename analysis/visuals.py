import matplotlib
matplotlib.use("Agg")          # no pop-up windows; safe inside Flask
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from . import config
from .stats import CALM_MAX, _clean


def _save(fig, name):
    config.STATIC_DIR.mkdir(parents=True, exist_ok=True)
    path = config.STATIC_DIR / name
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def fig_histogram(df):
    """Q1: How is hourly CO distributed, and how far apart are mean and median?"""
    x = _clean(df["CO"])
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.hist(x, bins=40, color="#4c78a8", edgecolor="white")
    ax.axvline(x.mean(), color="#e45756", ls="--", label=f"Mean = {x.mean():.0f}")
    ax.axvline(np.median(x), color="#54a24b", ls="-", label=f"Median = {np.median(x):.0f}")
    ax.set_title(f"Distribution of Hourly CO, Shunyi, Nov-Feb 2013-2017 (n = {len(x)})")
    ax.set_xlabel("CO concentration (µg/m³)")
    ax.set_ylabel("Number of hours")
    ax.legend()
    return _save(fig, "fig1_co_histogram.png")


def fig_boxplot(df):
    """Q2: Is CO different in calm hours than in windy hours?"""
    calm = _clean(df[df["WSPM"] <= CALM_MAX]["CO"])
    windy = _clean(df[df["WSPM"] > CALM_MAX]["CO"])
    fig, ax = plt.subplots(figsize=(6, 4.5))
    ax.boxplot([calm, windy],
               tick_labels=[f"Calm (≤ {CALM_MAX} m/s)\nn = {len(calm)}",
                            f"Windy (> {CALM_MAX} m/s)\nn = {len(windy)}"],
               flierprops=dict(marker=".", markersize=3, alpha=0.4))
    ax.set_title("Hourly CO by Wind Condition, Shunyi, Nov-Feb")
    ax.set_ylabel("CO concentration (µg/m³)")
    return _save(fig, "fig2_co_by_wind_boxplot.png")


def fig_scatter(df):
    """Q3: How does CO change with wind speed?"""
    pair = df[["WSPM", "CO"]].dropna()
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.scatter(pair["WSPM"], pair["CO"], s=6, alpha=0.25, color="#4c78a8")
    ax.set_title(f"CO versus Wind Speed, Shunyi, Nov-Feb (n = {len(pair)})")
    ax.set_xlabel("Wind speed (m/s)")
    ax.set_ylabel("CO concentration (µg/m³)")
    return _save(fig, "fig3_co_vs_wind_scatter.png")


def make_static(df):
    return [fig_histogram(df), fig_boxplot(df), fig_scatter(df)]


if __name__ == "__main__":
    data = pd.read_csv(config.CLEAN_CSV, parse_dates=["datetime"])
    for p in make_static(data):
        print("saved", p)