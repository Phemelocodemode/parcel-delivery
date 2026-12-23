"""landing -> clean -> one row per parcel. Only files that are new or changed since the last run are read again."""
import io
import json

import numpy as np
import pandas as pd

from generate import NUMBERS, OLD_NAMES
from lake import box, get_frame, get_json, put_frame

STEPS = {v // 10: k for k, v in NUMBERS.items()}            # 1 packed ... 6 delivered
CODE = {k: v // 10 for k, v in NUMBERS.items()}
NEW_NAMES = {v.upper(): k for k, v in OLD_NAMES.items()}


def clean_scans(df, courier):
    if courier == "Weaver":
        at = pd.to_datetime(df.time, format="%Y-%m-%dT%H:%MZ") + pd.Timedelta(hours=2)
    else:
        at = pd.to_datetime(df.time, format="%d/%m/%Y %H:%M" if courier == "Hoopoe" else "%Y-%m-%d %H:%M")
    step = df.scan // 10 if courier == "Sunbird" else df.scan.map(CODE)
    town = df.town.map({t: NEW_NAMES.get(t, t.title()) for t in df.town.unique()})
    out = pd.DataFrame({"parcel": df.parcel, "town": town, "step": step, "at": at})
    if out.isna().any().any():
        raise ValueError(f"{courier}: a scan, town or time I don't know")
    return out.astype({"step": "int8"}).drop_duplicates()


def main():
    landing, clean = box("landing"), box("clean")
    seen = get_json(clean, "_seen.json", {})
    new, dropped = 0, seen.get("_repeated", {})
    for b in landing.list_blobs():
        if seen.get(b.name) == b.etag:
            continue
        df = pd.read_csv(io.BytesIO(landing.download_blob(b.name).readall()), compression="gzip")
        if b.name.startswith("orders/"):
            df["ordered_at"], df["promised_by"] = pd.to_datetime(df.ordered_at), pd.to_datetime(df.promised_by)
            out = df
        else:
            out = clean_scans(df, b.name.split("/")[1])
            dropped[b.name] = len(df) - len(out)
        put_frame(clean, b.name.replace(".csv.gz", ".parquet"), out)
        seen[b.name] = b.etag
        new += 1
    seen["_repeated"] = dropped
    if not new:
        print("clean: nothing new")
        return
    names = [b.name for b in clean.list_blobs()]
    orders = pd.concat([get_frame(clean, n) for n in names if n.startswith("orders/")], ignore_index=True)
    scans = pd.concat([get_frame(clean, n) for n in names if n.startswith("scans/")], ignore_index=True)
    if orders.parcel.duplicated().any() or not scans.parcel.isin(orders.parcel).all():
        raise ValueError("a parcel has two orders, or a scan has no order")
    end = scans["at"].max().normalize()                                    # the last day we know about

    p = orders.set_index("parcel").sort_index()
    for step, col in ((1, "packed"), (2, "truck_left"), (3, "truck_arrived"), (4, "van_out"), (6, "delivered")):
        one = scans[scans.step == step]
        if one.parcel.duplicated().any():
            raise ValueError(f"{STEPS[step]} was scanned twice for one parcel")
        p[col] = one.set_index("parcel")["at"]
    p["failed_visits"] = scans[scans.step == 5].groupby("parcel").size().reindex(p.index, fill_value=0).astype("int8")
    done = p.delivered.dt.normalize()
    # late: arrived after the promise, or still not there although the promise has passed. Too early to say: empty
    p["is_late"] = np.where(done.notna(), (done > p.promised_by).astype(float), np.where(p.promised_by < end, 1.0, np.nan))
    order = p[["ordered_at", "packed", "truck_left", "truck_arrived", "van_out", "delivered"]]
    if (order.diff(axis=1).iloc[:, 1:] < pd.Timedelta(0)).any().any():
        raise ValueError("a parcel goes back in time")
    put_frame(clean, "parcels.parquet", p.reset_index())
    clean.upload_blob("_seen.json", json.dumps(seen), overwrite=True)      # last, so that a crash means the files are read again
    print(f"clean: {new} files, {len(p):,} parcels, {len(scans):,} scans, {sum(dropped.values()):,} repeated rows dropped, {p.is_late.mean():.1%} late")


if __name__ == "__main__":
    main()
