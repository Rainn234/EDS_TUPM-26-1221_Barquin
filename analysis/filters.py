from . import config
from .loader import DataError


def apply_filter(df):
    """Stage 3: keep only the approved station and winter months."""
    report = {"rows_before_filter": len(df)}
    out = df[(df["station"] == config.STATION) &
             (df["month"].isin(config.WINTER_MONTHS))].copy()
    report["rows_after_filter"] = len(out)
    if out.empty:
        raise DataError("The approved filter retained no rows.")
    return out, report