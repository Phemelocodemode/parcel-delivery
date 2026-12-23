-- Works on Azure SQL Database and on SQL Server.
if schema_id('stage') is null exec('create schema stage');
if schema_id('report') is null exec('create schema report');
go
if object_id('dbo.parcel') is null
begin
    create table dbo.town (town_id tinyint identity primary key, town varchar(30) not null unique);
    create table dbo.warehouse (warehouse_id tinyint identity primary key, warehouse varchar(30) not null unique);
    create table dbo.courier (courier_id tinyint identity primary key, courier varchar(30) not null unique);
    create table dbo.parcel (
        parcel int not null primary key,
        warehouse_id tinyint not null references dbo.warehouse,
        town_id tinyint not null references dbo.town,
        courier_id tinyint not null references dbo.courier,
        is_locker bit not null,
        ordered_at datetime2(0) not null,
        promised_by date not null,
        packed datetime2(0) null, truck_left datetime2(0) null, truck_arrived datetime2(0) null, van_out datetime2(0) null, delivered datetime2(0) null,
        failed_visits tinyint not null,
        is_late bit null                    -- empty: too early to say
    );
    create table dbo.van_plan (
        town varchar(30) not null, trips tinyint not null, days varchar(40) not null,
        mon bit not null, tue bit not null, wed bit not null, thu bit not null, fri bit not null,
        is_today bit not null, is_best bit not null, late_choose float not null, late_test float not null, parcels_test int not null,
        primary key (town, days)
    );
    create table stage.parcel (
        parcel int not null, warehouse varchar(30) not null, town varchar(30) not null, courier varchar(30) not null, is_locker bit not null,
        ordered_at datetime2(0) not null, promised_by date not null,
        packed datetime2(0) null, truck_left datetime2(0) null, truck_arrived datetime2(0) null, van_out datetime2(0) null, delivered datetime2(0) null,
        failed_visits tinyint not null, is_late bit null
    );
end
