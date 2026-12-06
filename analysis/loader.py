import pandas as pd
from . import config


class DataError(Exception):
    """Expected, readable data problem (missing file, columns, etc.)."""


def load_raw(path=config.RAW_CSV):
    if not path.exists():
        raise DataError(f"Dataset file not found: {path}")
    df = pd.read_csv(path)
    missing = [c for c in config.REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise DataError(f"Missing required columns: {missing}")
    return df


def standardize(df):
    """Build a datetime column and convert numerics. Returns (df, report)."""
    out = df.copy()
    report = {"rows_loaded": len(out)}
    out["datetime"] = pd.to_datetime(out[["year", "month", "day", "hour"]],
                                     errors="coerce")
    report["bad_datetimes"] = int(out["datetime"].isna().sum())
    for col in config.NUMERIC_COLUMNS:
        before = int(out[col].isna().sum())
        out[col] = pd.to_numeric(out[col], errors="coerce")
        report[f"conversion_failures_{col}"] = int(out[col].isna().sum()) - before
    return out, report


if __name__ == "__main__":
    raw = load_raw()
    clean, rep = standardize(raw)
    print(rep)
    print(clean[config.NUMERIC_COLUMNS].describe().T)
    print(clean["datetime"].min(), clean["datetime"].max())