"""Send the parcels to the database in batches: bulk copy into a stage table, then a MERGE.

Small batches, because one MERGE of all parcels asks for more memory than a small database has.
"""
from db import ready
from lake import box, get_frame

BATCH = 40_000
COLS = ["parcel", "warehouse", "town", "courier", "is_locker", "ordered_at", "promised_by", "packed", "truck_left", "truck_arrived", "van_out", "delivered", "failed_visits", "is_late"]


def rows(df):
    """Plain Python values, with None where something is missing."""
    cols = [df[c].dt.to_pydatetime() if df[c].dtype.kind == "M" else df[c].tolist() for c in df]
    return [tuple(None if v != v else v for v in r) for r in zip(*cols)]


def main():
    clean, con = box("clean"), ready()
    cur = con.cursor()
    p = get_frame(clean, "parcels.parquet")
    p["is_locker"] = p.deliver_to == "locker"
    p["is_late"] = p.is_late.map({0.0: False, 1.0: True})
    cur.execute("truncate table stage.parcel")
    added = updated = 0
    for i in range(0, len(p), BATCH):
        cur.bulkcopy("stage.parcel", rows(p[COLS].iloc[i:i + BATCH]))
        a, b = cur.execute("exec dbo.merge_parcels").fetchone()             # also empties the stage table
        added, updated = added + a, updated + b
    cur.execute("truncate table dbo.van_plan")
    if not clean.get_blob_client("van_plan.parquet").exists():
        print(f"load: {added:,} parcels added, {updated:,} updated, no van plan yet")
        return
    plan = get_frame(clean, "van_plan.parquet")
    cur.executemany("insert dbo.van_plan (town, trips, days, mon, tue, wed, thu, fri, is_today, is_best, late_choose, late_test, parcels_test) values (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    rows(plan[["town", "trips", "days", "mon", "tue", "wed", "thu", "fri", "is_today", "is_best", "late_choose", "late_test", "parcels_test"]]))
    print(f"load: {added:,} parcels added, {updated:,} updated")


if __name__ == "__main__":
    main()
