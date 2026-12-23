"""Test the results against what the generator knows, then write analysis/results.md."""
import json
import re

import numpy as np
import pandas as pd

from db import ROOT, connect
from lake import box, get_frame
from van_days import DAYS, LAST, SMALL, SPLIT
from world import START, TOWNS, build, deliver


def check(name, ok):
    print(("ok    " if ok else "FAILED ") + name)
    if not ok:
        raise SystemExit(1)


def main():
    clean = box("clean")
    known = json.loads((ROOT / "data" / "manifest.json").read_text())
    p = get_frame(clean, "parcels.parquet")
    truth = pd.read_parquet(ROOT / "data" / "answer_key.parquet").set_index("parcel").loc[p.parcel]
    cur = connect().cursor()
    one = lambda q: cur.execute(q).fetchone()

    check("every parcel arrived, once", len(p) == known["parcels"] == one("select count(*) from dbo.parcel")[0])
    check("every delivery arrived", int(p.delivered.notna().sum()) == known["delivered"] == one("select count(delivered) from dbo.parcel")[0])
    seen = json.loads(clean.download_blob("_seen.json").readall())["_repeated"]
    check("repeated rows: found exactly the ones that were put in", sum(seen.values()) == known["repeated"])
    judged = p.is_late.notna().to_numpy()
    check("late or not: right for every parcel that can be judged", (p.is_late[judged].to_numpy() == truth.late[judged].to_numpy()).all())
    done = p.delivered.notna().to_numpy()
    hours = (p.delivered - p.ordered_at)[done] / pd.Timedelta(hours=1)
    check("hours: within two minutes for every parcel, whatever clock the courier uses", np.abs(hours.to_numpy() - truth.hours[done].to_numpy()).max() < 2 / 60)
    a, b = one("select sum(parcels), sum(late) from report.deliveries")
    check("the report view adds up to the parcels", (int(a), int(b)) == (int(judged.sum()), int(p.is_late.sum())))

    # the van days came from scans alone. Now let the made-up world really drive them
    plan = get_frame(clean, "van_plan.parquet")
    w = build()
    towns = np.array(list(TOWNS))[w.t]
    ordered = START + pd.to_timedelta(w.ordered, unit="h")
    test = np.isin(towns, SMALL) & (ordered >= SPLIT) & (ordered < LAST)
    for n in (2, 3, 5):
        best = plan[(plan.is_best == 1) & (plan.trips == n)]
        guess = (best.late_test * best.parcels_test).sum() / best.parcels_test.sum()
        real = deliver(w, {t: [DAYS.index(d) for d in x.split(" + ")] for t, x in zip(best.town, best.days)}).late[test].mean()
        check(f"best {n} days: predicted {guess:.1%} late, and {real:.1%} when the vans really drive them", abs(guess - real) < 0.005)

    parts = re.split(r"(?m)^-- name: (.+)$", (ROOT / "sql" / "queries.sql").read_text(encoding="utf-8"))[1:]
    out = ["# Results\n\nWritten by `pipeline/check_results.py` from `sql/queries.sql`.\n"]
    for title, sql in zip(parts[::2], parts[1::2]):
        cur.execute(sql)
        cols = [c[0] for c in cur.description]
        out.append(f"## {title}\n\n| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n" + "\n".join("| " + " | ".join(map(str, r)) + " |" for r in cur.fetchall()) + "\n")
    (ROOT / "analysis").mkdir(exist_ok=True)
    (ROOT / "analysis" / "results.md").write_text("\n".join(out), encoding="utf-8", newline="\n")
    print("results: analysis/results.md written")


if __name__ == "__main__":
    main()
