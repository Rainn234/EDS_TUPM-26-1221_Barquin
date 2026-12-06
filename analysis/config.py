from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_CSV = BASE_DIR / "data" / "original" / "PRSA_Data_Shunyi_20130301-20170228.csv"
CLEAN_CSV = BASE_DIR / "data" / "cleaned" / "shunyi_winter_clean.csv"

REQUIRED_COLUMNS = ["year", "month", "day", "hour", "CO",
                    "TEMP", "PRES", "DEWP", "RAIN", "WSPM", "station"]
NUMERIC_COLUMNS = ["CO", "TEMP", "PRES", "DEWP", "RAIN", "WSPM"]

STATION = "Shunyi"
WINTER_MONTHS = [11, 12, 1, 2]
TABLES_DIR = BASE_DIR / "outputs" / "tables"
STATIC_DIR = BASE_DIR / "outputs" / "static"
ANIM_DIR = BASE_DIR / "outputs" / "animations"