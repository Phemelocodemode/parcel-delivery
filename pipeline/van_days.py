"""Which weekdays should the van go to the small towns?

This uses only the scans. We know when each parcel reached the town's hub, when it was promised, and how many visits it
needed. So we can ask: had the van gone on other days, when would it have arrived? The days are chosen on orders from
December to July and tested on August to 20 November, which were never used to choose.
"""
from itertools import combinations

import numpy as np
import pandas as pd

from lake import box, get_frame, put_frame

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]
SMALL = ["Kimberley", "Polokwane", "George", "Mthatha"]
TODAY = (1, 3)                                             # Tuesday and Thursday
SPLIT, LAST = pd.Timestamp("2026-08-01"), pd.Timestamp("2026-11-21")   # orders after the 20th may not be finished yet


def arrival_day(p, days):
    """The day each parcel would be delivered if the van went on these weekdays. Day 0 is a Monday."""
    zero = pd.Timestamp("2025-12-01")
    wait = np.array([min((d - w) % 7 for d in days) for w in range(7)])          # days until the next van, for each weekday
    day = np.ceil(((p.truck_arrived - zero) / pd.Timedelta(hours=1) - 8) / 24).to_numpy().astype(int)   # in by 08:00 or wait
    day = day + wait[day % 7]
    for visit in (1, 2):
        again = p.failed_visits.to_numpy() >= visit
        day = np.where(again, day + 1 + wait[(day + 1) % 7], day)
    return zero + pd.to_timedelta(day, unit="D")


def main():
    clean = box("clean")
    p = get_frame(clean, "parcels.parquet")
    p = p[p.town.isin(SMALL) & (p.ordered_at < LAST) & p.truck_arrived.notna() & p.delivered.notna()]
    same = (arrival_day(p, TODAY) == p.delivered.dt.normalize()).mean()
    if same < 0.999:
        raise ValueError(f"the replay of today's van days is right for only {same:.1%} of the parcels")
    rows = []
    for n in (2, 3, 4, 5):
        for days in combinations(range(5), n):
            late = arrival_day(p, days) > p.promised_by
            g = late.groupby([p.town, p.ordered_at >= SPLIT]).agg(["mean", "size"]).unstack()
            for town in SMALL:
                rows.append({"town": town, "trips": n, "days": " + ".join(DAYS[d] for d in days), **{DAYS[d].lower(): int(d in days) for d in range(5)}, "is_today": int(days == TODAY),
                             "late_choose": g.loc[town, ("mean", False)], "late_test": g.loc[town, ("mean", True)], "parcels_test": int(g.loc[town, ("size", True)])})
    plan = pd.DataFrame(rows)
    plan["is_best"] = (plan.groupby(["town", "trips"]).late_choose.rank(method="first") == 1).astype(int)
    put_frame(clean, "van_plan.parquet", plan)
    w = lambda k: (k.late_test * k.parcels_test).sum() / k.parcels_test.sum()
    print(f"van_days: the replay of today is right for {same:.2%} of parcels. Late in the test months: today {w(plan[plan.is_today == 1]):.1%}, " + ", ".join(f"best {n} days {w(plan[(plan.is_best == 1) & (plan.trips == n)]):.1%}" for n in (2, 3, 4, 5)))
    print(plan[(plan.is_best == 1) & (plan.trips <= 3) | (plan.is_today == 1)][["town", "trips", "days", "late_choose", "late_test"]].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
