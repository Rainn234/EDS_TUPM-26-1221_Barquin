import numpy as np
import pandas as pd
from . import config
from .loader import DataError

VARS = ["CO", "WSPM", "TEMP", "PRES"]
DDOF = 1              # sample statistics
CALM_MAX = 1.0        # m/s, calm if WSPM <= CALM_MAX
MIN_N = 30            # minimum observations for a reported statistic


def _clean(series):
    x = series.dropna().to_numpy(dtype=float)
    if len(x) < MIN_N:
        raise DataError(f"Insufficient data for {series.name}: n={len(x)}")
    return x


def skewness(x):
    """Moment coefficient g1 = m3 / m2**1.5 (population moments)."""
    d = x - x.mean()
    m2 = np.mean(d ** 2)
    if m2 == 0:
        return np.nan
    return float(np.mean(d ** 3) / m2 ** 1.5)


def describe(df):
    rows = []
    for v in VARS:
        x = _clean(df[v])
        q1, q3 = np.percentile(x, [25, 75])
        rows.append({
            "variable": v, "n": len(x), "mean": x.mean(),
            "median": np.median(x), "std": x.std(ddof=DDOF),
            "variance": x.var(ddof=DDOF), "min": x.min(), "max": x.max(),
            "range": x.max() - x.min(), "iqr": q3 - q1, "skewness": skewness(x),
        })
    return pd.DataFrame(rows)


def outliers_iqr(df):
    """Flag points outside Q1-1.5*IQR, Q3+1.5*IQR. Nothing is removed."""
    rows = []
    for v in VARS:
        x = _clean(df[v])
        q1, q3 = np.percentile(x, [25, 75])
        iqr = q3 - q1
        lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        flagged = int(((x < lo) | (x > hi)).sum())
        rows.append({"variable": v, "lower_fence": lo, "upper_fence": hi,
                     "flagged": flagged, "percent": 100 * flagged / len(x)})
    return pd.DataFrame(rows)


def correlations(df):
    rows = []
    for other in ["WSPM", "TEMP", "PRES"]:
        pair = df[["CO", other]].dropna()
        a, b = pair["CO"].to_numpy(float), pair[other].to_numpy(float)
        if len(pair) < MIN_N or a.std() == 0 or b.std() == 0:
            raise DataError(f"Cannot correlate CO with {other}")
        pearson = np.corrcoef(a, b)[0, 1]
        spearman = np.corrcoef(pair["CO"].rank(), pair[other].rank())[0, 1]
        rows.append({"pair": f"CO vs {other}", "n": len(pair),
                     "pearson_r": pearson, "spearman_rho": spearman})
    return pd.DataFrame(rows)


def compare_groups(df):
    calm = df[df["WSPM"] <= CALM_MAX]["CO"]
    windy = df[df["WSPM"] > CALM_MAX]["CO"]
    rows = []
    for label, s in [(f"calm (WSPM <= {CALM_MAX} m/s)", calm),
                     (f"windy (WSPM > {CALM_MAX} m/s)", windy)]:
        x = _clean(s)
        rows.append({"group": label, "n": len(x), "mean": x.mean(),
                     "median": np.median(x), "std": x.std(ddof=DDOF),
                     "variance": x.var(ddof=DDOF)})
    return pd.DataFrame(rows)


def save_tables(tables):
    config.TABLES_DIR.mkdir(parents=True, exist_ok=True)
    for name, t in tables.items():
        t.round(4).to_csv(config.TABLES_DIR / f"{name}.csv", index=False)


if __name__ == "__main__":
    df = pd.read_csv(config.CLEAN_CSV, parse_dates=["datetime"])
    tables = {"descriptive": describe(df), "outliers": outliers_iqr(df),
              "correlation": correlations(df), "groups": compare_groups(df)}
    save_tables(tables)
    pd.set_option("display.width", 200)
    for name, t in tables.items():
        print(f"\n== {name} ==")
        print(t.round(3).to_string(index=False))