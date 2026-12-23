# Parcel delivery: why are parcels late, who is the best courier, and when should the van go?

A pipeline for a made-up South African delivery network: 480,000 parcels, five couriers, twelve towns and 2.4 million
scans. It is built for **Azure Blob Storage** and **Azure SQL Database**: files land in storage, are cleaned in Python,
and are loaded into the database that Power BI reads.

**Status:** tested on Azurite (Microsoft's local version of Blob Storage) and SQL Server 2022. It has not run in the real
Azure cloud yet.

**The data is synthetic.** `pipeline/world.py` invents every parcel, courier and scan. No real courier or company is
involved. Built with AI assistance (Claude Code).

![Power BI: where do parcels run late](docs/report-page-1.png)

## The main findings

**1. Parcels don't drive slowly. They wait.** An average parcel takes 69 hours and is on the road for 12 of them. Four
small towns get 11% of the parcels, but 56% of the late ones, because a van goes there only twice a week.

**2. The courier that looks worst is the best.** Hadeda has the most late parcels (6.6%), but almost a quarter of its
parcels go to the four hard towns, against 7% for the others. Scored on the same mix of routes, it has the fewest (3.6%). The one that looks best, Kingfisher, drops to
fourth.

**3. One more van trip a week, on the right days, does most of the work.** Late parcels in the four small towns, in
months that were not used to choose the days:

| Van days | Trips a week | Late |
|---|---|---|
| Today: Tuesday and Thursday | 2 | 26.5% |
| Better days, no extra trips | 2 | 21.2% |
| Monday, Wednesday and Thursday | 3 | 6.3% |
| Every weekday | 5 | 2.0% |

All results: [analysis/results.md](analysis/results.md). The questions in SQL: [sql/queries.sql](sql/queries.sql)

## How it works

```
72 files from 5 couriers -> landing (Blob Storage) -> clean (parquet) -> MERGE into Azure SQL -> report views -> Power BI
```

| Step | What it does |
|---|---|
| `upload.py` | Sends only files that are new or changed |
| `clean.py` | Reads only files it hasn't seen. One courier sends UTC, one writes the day first, one uses number codes, and one still says Port Elizabeth and Nelspruit |
| `van_days.py` | Works out from the scans when each parcel would have come if the van had gone on other days |
| `load.py` | In small batches: bulk copy into a stage table, then a `MERGE` |
| `check_results.py` | Compares everything with what the generator knows |

Three parts worth a look:

- **Half-delivered parcels.** Loading six months and then the rest updates 4,465 parcels that were still on their way. The
  result is the same as loading everything at once, and the tests prove it.
- **A fair score for couriers.** `report.fair_couriers` weighs each courier's late rate per route by how busy that route is
  in total (direct standardisation, in one SQL query).
- **The advice is tested.** The van days come from scans alone. Then the made-up vans really drive those days: 6.3% late
  was predicted, and 6.3% came out.

## The Power BI report

[`powerbi/ParcelRoads.pbip`](powerbi/) has three pages, and clicking a bar filters the page. The map, signs and vans are
drawn by DAX measures, with no custom visuals.

![Power BI: who is the best courier](docs/report-page-2.png)
![Power BI: which days should the van go](docs/report-page-3.png)

## Limits

- I wrote the data generator, so the patterns are cleaner than in real life.
- The van days assume the van has room and that people are home as often as before.
- Public holidays are left out.
- An extra trip costs money. This project counts trips, not rands.

## Run it

Tested with Python 3.13 on Windows. It needs Node.js for Azurite, Microsoft's free practice version of Azure Storage, and
SQL Server 2022 Express LocalDB (free) with an instance called `parcels`.

```
sqllocaldb create parcels -s
npm ci
npx azurite --location data/azurite --skipApiVersionCheck
```

Then, in a second window:

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

For the real cloud (not tested yet), sign in with `az login`, then set `AZURE_STORAGE_ACCOUNT` to the storage account's name and
`SQLSERVER` to the Azure SQL connection shown in [`pipeline/db.py`](pipeline/db.py). No key or password is stored.
