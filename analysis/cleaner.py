import pandas as pd
from . import config
from .loader import load_raw, standardize
from .filters import apply_filter

KEY_COLUMNS = ["CO", "WSPM"]   # rows missing these cannot be analyzed


def clean(df):
    """Stage 4: duplicates, missing values, invalid values."""
    out = df.copy()
    report = {"rows_in": len(out)}

    # Missing counts are recorded before anything is removed
    for col in config.NUMERIC_COLUMNS:
        report[f"missing_{col}"] = int(out[col].isna().sum())

    # Duplicates: only rows identical in every column are genuine duplicates
    report["duplicate_rows_removed"] = int(out.duplicated().sum())
    out = out.drop_duplicates()
    report["duplicate_timestamps_remaining"] = int(out["datetime"].duplicated().sum())

    # Missing: no imputation, so no values are invented. Drop only rows
    # missing CO or WSPM; gaps in other columns are handled per analysis.
    before = len(out)
    out = out.dropna(subset=KEY_COLUMNS)
    report["rows_dropped_missing_key"] = before - len(out)

    # Invalid physical values are flagged, counted, then excluded
    invalid = (out["CO"] <= 0) | (out["WSPM"] < 0) | (out["RAIN"] < 0)
    report["invalid_values_excluded"] = int(invalid.sum())
    out = out[~invalid]

    report["rows_final"] = len(out)
    return out.reset_index(drop=True), report


def save_outputs(df, report):
    config.CLEAN_CSV.parent.mkdir(parents=True, exist_ok=True)
    config.TABLES_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(config.CLEAN_CSV, index=False)
    pd.Series(report, name="value").to_csv(config.TABLES_DIR / "cleaning_summary.csv",
                                           index_label="item")


if __name__ == "__main__":
    raw = load_raw()
    std, r1 = standardize(raw)
    sub, r2 = apply_filter(std)
    cleaned, r3 = clean(sub)
    report = {**r1, **r2, **r3}
    save_outputs(cleaned, report)
    for k, v in report.items():
        print(f"{k}: {v}")