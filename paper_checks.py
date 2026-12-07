import glob
import pandas as pd

f = sorted(glob.glob("data/cleaned/*.csv"))[0]
d = pd.read_csv(f)
print("file:", f, "rows:", len(d))
print(list(d.columns))
if "datetime" in d:
    d["datetime"] = pd.to_datetime(d["datetime"])
else:
    d["datetime"] = pd.to_datetime(d[["year", "month", "day", "hour"]])

print("\nCO hours at exactly 10000:", (d["CO"] == 10000).sum())
print("Share of CO values that are multiples of 100:", round(((d["CO"] % 100) == 0).mean(), 3))

daily = d.set_index("datetime")["CO"].resample("D").mean().dropna()
print("\nHighest daily mean CO:", daily.idxmax().date(), round(daily.max(), 1))

d["month"] = d["datetime"].dt.month
d["group"] = (d["WSPM"] <= 1.0).map({True: "calm", False: "windy"})
print("\nMedian CO and hours by month and group:")
print(d.groupby(["month", "group"])["CO"].agg(["count", "median"]).unstack().round(1))

print("\nCutoff check (cutoff, calm n, calm median, windy n, windy median):")
for c in (0.5, 1.0, 1.4, 2.0):
    calm, windy = d[d["WSPM"] <= c]["CO"], d[d["WSPM"] > c]["CO"]
    print(c, len(calm), calm.median(), len(windy), windy.median())