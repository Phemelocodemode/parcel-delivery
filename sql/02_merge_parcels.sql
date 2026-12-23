-- New parcels are added, and parcels that moved since the last load are updated. Nothing else is touched.
create or alter procedure dbo.merge_parcels as
begin
    set nocount on; set xact_abort on;
    begin tran;
    insert dbo.town (town) select distinct town from stage.parcel except select town from dbo.town;
    insert dbo.warehouse (warehouse) select distinct warehouse from stage.parcel except select warehouse from dbo.warehouse;
    insert dbo.courier (courier) select distinct courier from stage.parcel except select courier from dbo.courier;

    declare @done table (what nvarchar(10));
    merge dbo.parcel as t
    using (
        select s.parcel, w.warehouse_id, o.town_id, c.courier_id, s.is_locker, s.ordered_at, s.promised_by, s.packed, s.truck_left, s.truck_arrived, s.van_out, s.delivered, s.failed_visits, s.is_late
        from stage.parcel s
        join dbo.town o on o.town = s.town
        join dbo.warehouse w on w.warehouse = s.warehouse
        join dbo.courier c on c.courier = s.courier
    ) as s on s.parcel = t.parcel
    when matched and exists (          -- "exists ... except" compares empty values properly
        select s.packed, s.truck_left, s.truck_arrived, s.van_out, s.delivered, s.failed_visits, s.is_late
        except
        select t.packed, t.truck_left, t.truck_arrived, t.van_out, t.delivered, t.failed_visits, t.is_late)
    then update set packed = s.packed, truck_left = s.truck_left, truck_arrived = s.truck_arrived, van_out = s.van_out, delivered = s.delivered, failed_visits = s.failed_visits, is_late = s.is_late
    when not matched then insert (parcel, warehouse_id, town_id, courier_id, is_locker, ordered_at, promised_by, packed, truck_left, truck_arrived, van_out, delivered, failed_visits, is_late)
        values (s.parcel, s.warehouse_id, s.town_id, s.courier_id, s.is_locker, s.ordered_at, s.promised_by, s.packed, s.truck_left, s.truck_arrived, s.van_out, s.delivered, s.failed_visits, s.is_late)
    output $action into @done;

    truncate table stage.parcel;
    commit;
    select isnull(sum(iif(what = 'INSERT', 1, 0)), 0) as added, isnull(sum(iif(what = 'UPDATE', 1, 0)), 0) as updated from @done;
end
