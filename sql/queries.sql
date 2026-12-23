-- The questions, answered in SQL. check_results.py runs this file and writes analysis/results.md.

-- name: Where do parcels run late?
with t as (select town, sum(parcels) as parcels, sum(late) as late from report.deliveries group by town)
select town as [Town], format(parcels, 'N0', 'en-US') as [Parcels], format(late * 1.0 / parcels, 'P1', 'en-US') as [Late],
    format(parcels * 1.0 / sum(parcels) over (), 'P0', 'en-US') as [Share of parcels], format(late * 1.0 / sum(late) over (), 'P0', 'en-US') as [Share of late parcels]
from t order by late * 1.0 / parcels desc;

-- name: Where do the hours go?
select v.step as [Step], format(v.hours / d.n, 'N1', 'en-US') as [Hours for an average parcel], format(v.hours / d.total, 'P0', 'en-US') as [Share]
from (select sum(timed) as n, sum(packing) as a, sum(wait_truck) as b, sum(road) as c, sum(wait_van) as e, sum(door) as f, sum(packing + wait_truck + road + wait_van + door) as total from report.deliveries) d
cross apply (values (1, 'Packing', d.a), (2, 'Waiting for a truck', d.b), (3, 'On the road', d.c), (4, 'Waiting for a van', d.e), (5, 'At the door, with repeat visits', d.f)) v (i, step, hours)
order by v.i;

-- name: Which courier is the best?
select courier as [Courier], format(parcels, 'N0', 'en-US') as [Parcels], format(late_as_seen, 'P1', 'en-US') as [Late, as seen], rank() over (order by late_as_seen) as [Rank],
    format(late_same_routes, 'P1', 'en-US') as [Late, on the same routes], rank() over (order by late_same_routes) as [Fair rank]
from report.fair_couriers order by late_same_routes;

-- name: Does a locker help?
select deliver_to as [Delivered to], format(sum(parcels), 'N0', 'en-US') as [Parcels], format(sum(missed_first_visit) * 1.0 / sum(parcels), 'P1', 'en-US') as [First visit missed], format(sum(late) * 1.0 / sum(parcels), 'P1', 'en-US') as [Late]
from report.deliveries group by deliver_to order by deliver_to desc;

-- name: What if the van went to the four small towns on other days?
select iif(is_today = 1, 'Today', concat('Best ', trips, ' days')) as [Plan], trips as [Trips a week], format(sum(late_share * parcels) / sum(parcels), 'P1', 'en-US') as [Late in the test months],
    string_agg(concat(town, ': ', days), ', ') within group (order by town) as [Days]
from report.van_plan where is_today = 1 or is_best = 1 group by is_today, trips order by trips, is_today desc;
