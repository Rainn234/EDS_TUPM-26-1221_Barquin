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

import plotly.graph_objects as go


def _controls(frame_names, slider_prefix):
    play = dict(frame=dict(duration=250, redraw=True), fromcurrent=True,
                transition=dict(duration=0))
    pause = dict(frame=dict(duration=0, redraw=False), mode="immediate",
                 transition=dict(duration=0))
    menus = [dict(type="buttons", direction="left", x=0.0, y=-0.18,
                  buttons=[dict(label="Play", method="animate", args=[None, play]),
                           dict(label="Pause", method="animate", args=[[None], pause])])]
    sliders = [dict(x=0.15, len=0.85, y=-0.12,
                    currentvalue=dict(prefix=slider_prefix),
                    steps=[dict(label=n, method="animate",
                                args=[[n], dict(mode="immediate",
                                                frame=dict(duration=0, redraw=True),
                                                transition=dict(duration=0))])
                           for n in frame_names])]
    return menus, sliders


def anim_winter_trend(df):
    """Animation 1: daily mean CO revealed day by day for each winter season."""
    d = df.copy()
    d["date"] = d["datetime"].dt.normalize()
    d["season"] = np.where(d["month"] >= 11, d["year"], d["year"] - 1)
    daily = d.groupby(["season", "date"])["CO"].mean().reset_index()
    start = pd.to_datetime(daily["season"].astype(str) + "-11-01")
    daily["day"] = (daily["date"] - start).dt.days
    seasons = sorted(daily["season"].unique())
    max_day = int(daily["day"].max())
    y_max = float(daily["CO"].max()) * 1.05

    def traces(k):
        out = []
        for s in seasons:
            sub = daily[(daily["season"] == s) & (daily["day"] <= k)]
            out.append(go.Scatter(x=sub["day"], y=sub["CO"], mode="lines",
                                  name=f"Winter {s}-{s + 1}"))
        return out

    steps = list(range(0, max_day + 1, 3))
    names = [f"Day {k}" for k in steps]
    frames = [go.Frame(data=traces(k), name=n) for k, n in zip(steps, names)]
    menus, sliders = _controls(names, "Days since 1 Nov: ")
    fig = go.Figure(data=traces(0), frames=frames)
    fig.update_layout(
        title="Daily Mean CO Revealed Across Each Winter (Shunyi); Frame = Day Since 1 November",
        xaxis=dict(title="Days since 1 November", range=[0, max_day]),
        yaxis=dict(title="Daily mean CO (µg/m³)", range=[0, y_max]),
        updatemenus=menus, sliders=sliders, margin=dict(b=130))
    return fig


def anim_monthly_groups(df):
    """Animation 2: CO distribution, calm vs windy, one frame per winter month."""
    order = [(11, "November"), (12, "December"), (1, "January"), (2, "February")]
    y_max = float(df["CO"].max()) * 1.05

    def traces(m):
        sub = df[df["month"] == m]
        calm = sub[sub["WSPM"] <= CALM_MAX]["CO"]
        windy = sub[sub["WSPM"] > CALM_MAX]["CO"]
        return [go.Box(y=calm, name=f"Calm (n={len(calm)})"),
                go.Box(y=windy, name=f"Windy (n={len(windy)})")]

    def title(label):
        return f"CO by Wind Condition, {label} (all four winters pooled); Frame = Month"

    frames = [go.Frame(data=traces(m), name=label,
                       layout=go.Layout(title_text=title(label)))
              for m, label in order]
    names = [label for _, label in order]
    menus, sliders = _controls(names, "Month: ")
    fig = go.Figure(data=traces(order[0][0]), frames=frames)
    fig.update_layout(
        title=title(order[0][1]),
        yaxis=dict(title="CO concentration (µg/m³)", range=[0, y_max]),
        updatemenus=menus, sliders=sliders, margin=dict(b=130))
    return fig


def make_animations(df):
    config.ANIM_DIR.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, fig in [("anim1_winter_trend.html", anim_winter_trend(df)),
                      ("anim2_monthly_groups.html", anim_monthly_groups(df))]:
        p = config.ANIM_DIR / name
        fig.write_html(p, include_plotlyjs=True, auto_play=False)
        paths.append(p)
    return paths
if __name__ == "__main__":
    data = pd.read_csv(config.CLEAN_CSV, parse_dates=["datetime"])
    for p in make_static(data) + make_animations(data):
        print("saved", p)