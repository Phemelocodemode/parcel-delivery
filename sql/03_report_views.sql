-- What Power BI reads.
create or alter view report.deliveries as
-- one row per month, route, courier and kind of delivery
select datefromparts(year(p.ordered_at), month(p.ordered_at), 1) as [month], w.warehouse, t.town, c.courier, iif(p.is_locker = 1, 'Locker', 'Home') as deliver_to,
    count(p.is_late) as parcels,                                   -- parcels we can judge
    sum(iif(p.is_late = 1, 1, 0)) as late,
    sum(iif(p.failed_visits > 0, 1, 0)) as missed_first_visit,
    sum(h.ok) as timed,                                            -- parcels with every scan
    sum(iif(h.ok = 1, datediff(minute, p.ordered_at, p.packed), 0)) / 60.0 as packing,
    sum(iif(h.ok = 1, datediff(minute, p.packed, p.truck_left), 0)) / 60.0 as wait_truck,
    sum(iif(h.ok = 1, datediff(minute, p.truck_left, p.truck_arrived), 0)) / 60.0 as road,
    sum(iif(h.ok = 1, datediff(minute, p.truck_arrived, p.van_out), 0)) / 60.0 as wait_van,
    sum(iif(h.ok = 1, datediff(minute, p.van_out, p.delivered), 0)) / 60.0 as door
from dbo.parcel p
join dbo.town t on t.town_id = p.town_id
join dbo.warehouse w on w.warehouse_id = p.warehouse_id
join dbo.courier c on c.courier_id = p.courier_id
cross apply (select iif(p.truck_arrived is not null and p.delivered is not null, 1, 0) as ok) h
group by datefromparts(year(p.ordered_at), month(p.ordered_at), 1), w.warehouse, t.town, c.courier, iif(p.is_locker = 1, 'Locker', 'Home');
go
create or alter view report.van_plan as
-- plain 1 and 0, because Power BI does not read a bit as 1
select town, cast(trips as int) as trips, days, cast(mon as int) as mon, cast(tue as int) as tue, cast(wed as int) as wed, cast(thu as int) as thu, cast(fri as int) as fri,
    cast(is_today as int) as is_today, cast(is_best as int) as is_best, late_test as late_share, parcels_test as parcels
from dbo.van_plan;
go
create or alter view report.fair_couriers as
-- Every courier is scored on the same mix of routes: its late rate on each route, weighted by how many parcels that route gets in total.
with route as (
    select warehouse_id, town_id, courier_id, count(is_late) as parcels, sum(iif(is_late = 1, 1.0, 0)) as late from dbo.parcel group by warehouse_id, town_id, courier_id
), weighed as (
    select *, sum(parcels) over (partition by warehouse_id, town_id) * 1.0 / sum(parcels) over () as route_share from route
)
select c.courier, sum(w.parcels) as parcels, sum(w.late) / sum(w.parcels) as late_as_seen,
    sum(w.route_share * w.late / nullif(w.parcels, 0)) / sum(w.route_share) as late_same_routes
from weighed w join dbo.courier c on c.courier_id = w.courier_id
group by c.courier;
