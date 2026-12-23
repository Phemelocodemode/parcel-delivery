"""The made-up courier world: 480,000 parcels from three warehouses to twelve towns, 1 December 2025 to 30 November 2026.

Nothing here comes from a real courier. Times are hours since the first midnight.
"""
import numpy as np
import pandas as pd

SEED = 5099
START = pd.Timestamp("2025-12-01")          # a Monday
DAYS = 365
N = 480_000
ORIGINS = {"Johannesburg": 0.60, "Cape Town": 0.25, "Durban": 0.15}
# town: (share of parcels, van days a week). Every town is really a lot of suburbs or villages around it
TOWNS = {
    "Johannesburg": (0.26, 6), "Pretoria": (0.14, 6), "Cape Town": (0.17, 6), "Durban": (0.13, 6), "Gqeberha": (0.06, 5), "Bloemfontein": (0.05, 5),
    "East London": (0.04, 5), "Mbombela": (0.04, 5), "Polokwane": (0.04, 2), "George": (0.03, 2), "Kimberley": (0.02, 2), "Mthatha": (0.02, 2),
}
VAN_DAYS = {6: [0, 1, 2, 3, 4, 5], 5: [0, 1, 2, 3, 4], 2: [1, 3]}
KM = {
    "Johannesburg": dict(zip(TOWNS, [30, 60, 1400, 570, 1060, 400, 960, 330, 320, 1160, 480, 870])),
    "Cape Town": dict(zip(TOWNS, [1400, 1460, 30, 1630, 750, 1000, 1030, 1750, 1720, 430, 960, 1260])),
    "Durban": dict(zip(TOWNS, [570, 630, 1630, 30, 900, 630, 660, 690, 890, 1230, 800, 430])),
}
# courier: (chance a parcel misses the truck at the hub, chance the first delivery attempt fails, share of metro work, share of outlying work)
COURIERS = {"Hadeda": (0.05, 0.09, 0.10, 0.46), "Weaver": (0.08, 0.12, 0.17, 0.24), "Hoopoe": (0.10, 0.13, 0.22, 0.15), "Kingfisher": (0.12, 0.15, 0.25, 0.09), "Sunbird": (0.15, 0.17, 0.26, 0.06)}


def next_day(day, allowed):
    """First allowed weekday on or after each day. `allowed` is parcels x 7."""
    day = day.copy()
    for _ in range(7):
        bad = ~allowed[np.arange(len(day)), day % 7]
        day[bad] += 1
    return day


def build():
    rng = np.random.default_rng(SEED)
    d = np.arange(DAYS)
    date = START + pd.to_timedelta(d, "D")
    busy = np.array([1.12, 1.08, 1.0, 1.0, 1.02, 0.72, 0.62])[d % 7] * np.where(date.month == 12, 1.25, 1.0) * np.where((date.day >= 25) | (date.day <= 2), 1.2, 1.0)
    busy = busy * np.where((date >= "2026-11-23") & (date <= "2026-11-30"), 2.4, 1.0) * (1 + 0.25 * d / DAYS)
    day = np.sort(rng.choice(d, N, p=busy / busy.sum()))
    o = rng.choice(3, N, p=list(ORIGINS.values()))
    t = rng.choice(len(TOWNS), N, p=[v[0] for v in TOWNS.values()])
    metro = np.array([v[1] == 6 for v in TOWNS.values()])[t]
    c = np.where(metro, rng.choice(5, N, p=[v[2] for v in COURIERS.values()]), rng.choice(5, N, p=[v[3] for v in COURIERS.values()]))
    return pd.DataFrame({"day": day, "ordered": day * 24 + np.clip(rng.normal(14, 4.2, N), 0.2, 23.8), "o": o, "t": t, "c": c, "metro": metro,
                         "locker": rng.random(N) < 0.35, "u_miss": rng.random(N), "u_fail": rng.random(N), "u_fail2": rng.random(N), "wobble": rng.gamma(4, 0.25, N)})


def deliver(p, van_days=None):
    """Move every parcel through the network. van_days changes which weekdays a town gets a van."""
    towns, n = list(TOWNS), len(p)
    vd = {k: v[1] for k, v in TOWNS.items()} | (van_days or {})
    allow = np.zeros((len(towns), 7), bool)
    for i, k in enumerate(towns):
        allow[i, vd[k] if isinstance(vd[k], (list, tuple)) else VAN_DAYS[vd[k]]] = True
    van = allow[p.t.values]
    truck = np.ones((n, 7), bool)
    truck[:, 6] = False
    work = np.zeros((n, 7), bool)
    work[:, :5] = True
    # 1 packed and handed over: the same day if ordered before the cut-off, never on a weekend
    ready = next_day(p.day.values + (p.ordered.values % 24 >= 14), work)
    # 2 the truck leaves the hub at 20:00; some parcels miss it, more of them when the hub is flooded
    load = pd.Series(ready).map(pd.Series(ready).value_counts()).values / (N / 261)
    late = p.u_miss.values < np.minimum(np.array([v[0] for v in COURIERS.values()])[p.c.values] * np.maximum(1, load ** 2), 0.6)
    leave = next_day(ready + late, truck)
    # 3 on the road
    km = np.array([[KM[a][b] for b in towns] for a in ORIGINS])[p.o.values, p.t.values]
    arrive = leave * 24 + 20 + km / 65 * (0.8 + 0.2 * p.wobble.values) + 1
    # 4 waits at the town's hub for the next van; a parcel must be in by 08:00
    out = next_day(np.ceil((arrive - 8) / 24).astype(int), van)
    # 5 the door: a locker always takes it, a house can be empty
    f = np.array([v[1] for v in COURIERS.values()])[p.c.values]
    f1 = ~p.locker.values & (p.u_fail.values < f)
    again = next_day(out + 1, van)
    f2 = f1 & (p.u_fail2.values < 0.2)
    third = next_day(again + 1, van)
    done_day = np.where(f2, third, np.where(f1, again, out))
    done = done_day * 24 + 9 + 8 * (p.u_fail2.values * 0.5 + p.u_miss.values * 0.5)
    promise_days = np.where(km < 700, 2, 3)
    due = next_working(ready, promise_days)
    knock = 9 + 8 * (p.u_fail2.values * 0.5 + p.u_miss.values * 0.5)      # the hour the van stops at the door
    return pd.DataFrame({"packed": ready * 24 + 16.0, "truck_left": leave * 24 + 20.0, "truck_arrived": arrive, "van_out": out * 24 + 8.0, "delivered": done, "due": due, "late": done_day > due,
                         "failed_1": np.where(f1, out * 24 + knock, np.nan), "failed_2": np.where(f2, again * 24 + knock, np.nan)})


def next_working(day, k):
    day = day.copy()
    k = k.copy()
    while (k > 0).any():
        go = k > 0
        day[go] += 1
        k[go & (day % 7 < 5)] -= 1
    return day
