import time

import pandas as pd

from . import config
from .loader import load_raw, standardize
from .filters import apply_filter
from .cleaner import clean, save_outputs
from .stats import describe, outliers_iqr, correlations, compare_groups, save_tables
from .visuals import make_static, make_animations


def run_pipeline():
    """Run every stage: load, standardize, filter, clean, analyze, visualize, export."""
    t0 = time.perf_counter()

    raw = load_raw()                       # stage 1: load
    std, r1 = standardize(raw)             # stage 2: standardize
    sub, r2 = apply_filter(std)            # stage 3: filter
    cleaned, r3 = clean(sub)               # stage 4: clean

    report = {**r1, **r2, **r3}
    save_outputs(cleaned, report)          # stage 8: export cleaned data + summary

    save_tables({                          # stage 5: analyze
        "descriptive": describe(cleaned),
        "outliers": outliers_iqr(cleaned),
        "correlation": correlations(cleaned),
        "groups": compare_groups(cleaned),
    })

    make_static(cleaned)                   # stage 6: static graphs
    make_animations(cleaned)               # stage 6: animations

    report["processing_seconds"] = round(time.perf_counter() - t0, 2)
    pd.Series(
        {"rows_final": report["rows_final"],
         "processing_seconds": report["processing_seconds"]},
        name="value",
    ).to_csv(config.TABLES_DIR / "run_info.csv", index_label="item")
    return report


if __name__ == "__main__":
    r = run_pipeline()
    for k, v in r.items():
        print(f"{k}: {v}")