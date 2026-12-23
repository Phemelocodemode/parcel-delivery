"""Write what the warehouses and the five couriers would send each month, with the mess that real files have."""
import json
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from world import COURIERS, ORIGINS, START, TOWNS, build, deliver

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
SCANS = ["packed", "truck_left", "truck_arrived", "van_out", "failed_1", "failed_2", "delivered"]
WORDS = {"packed": "PACKED", "truck_left": "TRUCK LEFT", "truck_arrived": "TRUCK ARRIVED", "van_out": "OUT FOR DELIVERY", "failed_1": "NOBODY HOME", "failed_2": "NOBODY HOME", "delivered": "DELIVERED"}
NUMBERS = {"PACKED": 10, "TRUCK LEFT": 20, "TRUCK ARRIVED": 30, "OUT FOR DELIVERY": 40, "NOBODY HOME": 50, "DELIVERED": 60}
OLD_NAMES = {"Gqeberha": "Port Elizabeth", "Mbombela": "Nelspruit", "Polokwane": "Pietersburg", "Mthatha": "Umtata"}
END = START + pd.Timedelta(days=365)


def when(hours):
    return START + pd.to_timedelta((np.asarray(hours) * 60).round(), unit="min")


def main():
    rng = np.random.default_rng(77)
    p = build()
    r = deliver(p)
    towns, couriers, origins = np.array(list(TOWNS)), np.array(list(COURIERS)), np.array(list(ORIGINS))
    ids = np.arange(len(p)) + 1_000_001
    shutil.rmtree(RAW, ignore_errors=True)
    (RAW / "orders").mkdir(parents=True)

    orders = pd.DataFrame({"parcel": ids, "ordered_at": when(p.ordered), "warehouse": origins[p.o], "town": towns[p.t], "courier": couriers[p.c],
                           "deliver_to": np.where(p.locker, "locker", "home"), "promised_by": (START + pd.to_timedelta(r.due, unit="D")).dt.strftime("%Y-%m-%d")})
    jobs = [(RAW / "orders" / f"{m}.csv.gz", g.assign(ordered_at=g.ordered_at.dt.strftime("%Y-%m-%d %H:%M"))) for m, g in orders.groupby(orders.ordered_at.dt.strftime("%Y-%m"))]

    scans = pd.concat([pd.DataFrame({"parcel": ids, "scan": WORDS[s], "at": when(r[s].fillna(-1)), "c": p.c, "t": p.t})[r[s].notna().values] for s in SCANS])
    scans = scans[(scans["at"] < END)]                                                        # the year ends while some parcels are on the way
    lost = (scans.scan == "TRUCK ARRIVED") & (rng.random(len(scans)) < 0.015)                 # some scans never happen
    scans = scans[~lost]
    kept = len(scans)
    again = scans[rng.random(len(scans)) < 0.004]                                             # and some are sent twice
    scans = pd.concat([scans, again]).sort_values(["at", "parcel"])
    manifest = {"parcels": len(orders), "scans": kept, "repeated": len(again), "arrival_scans_lost": int(lost.sum()), "delivered": int((scans.scan == "DELIVERED").sum() - (again.scan == "DELIVERED").sum())}

    for (c, m), g in scans.groupby([couriers[scans.c], scans["at"].dt.strftime("%Y-%m")]):
        out = pd.DataFrame({"parcel": g.parcel, "town": towns[g.t], "scan": g.scan, "time": g["at"].dt.strftime("%Y-%m-%d %H:%M")})
        if c == "Weaver":
            out["time"] = (g["at"] - pd.Timedelta(hours=2)).dt.strftime("%Y-%m-%dT%H:%MZ")    # sends UTC, two hours behind
        elif c == "Hoopoe":
            out["time"] = g["at"].dt.strftime("%d/%m/%Y %H:%M")
        elif c == "Kingfisher":
            out["town"] = out.town.replace(OLD_NAMES).str.upper()                             # still uses the old town names
        elif c == "Sunbird":
            out["scan"] = out.scan.map(NUMBERS)
        (RAW / "scans" / c).mkdir(parents=True, exist_ok=True)
        jobs.append((RAW / "scans" / c / f"{m}.csv.gz", out))
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda j: j[1].to_csv(j[0], index=False, compression={"method": "gzip", "compresslevel": 3, "mtime": 0}), jobs))
    (ROOT / "data" / "manifest.json").write_text(json.dumps(manifest))
    pd.DataFrame({"parcel": ids, "late": r.late, "hours": r.delivered - p.ordered}).to_parquet(ROOT / "data" / "answer_key.parquet", index=False)
    size = sum(f.stat().st_size for f in RAW.rglob("*.gz")) / 1e6
    print(f"generate: {len(jobs)} files, {size:.0f} MB, {manifest}")


if __name__ == "__main__":
    main()
