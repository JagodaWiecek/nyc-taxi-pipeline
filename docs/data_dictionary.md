# Data dictionary
## Layer principles
Column meanings follow the TLC Yellow Taxi Trip Records Data Dictionary (18 Mar 2025).
### Source columns (bronze layer)
**Bronze** keeps the data as close to the source as possible, regardless of whether the values make sense. Invalid or illogical records (for example negative amounts, zero distance or an unusual passenger count) are intentionally **not** removed or corrected here. The only changes made in bronze are:
- column types are unified across monthly files (the source types vary between months),
- the airport fee column name is normalized to `Airport_fee`,
- a fixed set of source columns is selected,
- three technical columns are added (`_source_file`, `_year_month`, `_ingested_at`).

| Column | Type | Description |
|---|---|---|
| `VendorID` | int | Technology provider that supplied the record: 1 = Creative Mobile Technologies, 2 = Curb Mobility, 6 = Myle Technologies, 7 = Helix. |
| `tpep_pickup_datetime` | timestamp_ntz | Date and time when the meter was engaged. |
| `tpep_dropoff_datetime` | timestamp_ntz | Date and time when the meter was disengaged. |
| `passenger_count` | long | Number of passengers in the vehicle, as reported by the driver. |
| `trip_distance` | double | Trip distance in miles reported by the taximeter. |
| `RatecodeID` | long | Rate code in effect at the end of the trip: 1 = standard, 2 = JFK, 3 = Newark, 4 = Nassau or Westchester, 5 = negotiated fare, 6 = group ride, 99 = unknown. |
| `store_and_fwd_flag` | string | `Y` if the record was stored in the vehicle before being sent to the vendor (no connection), `N` otherwise. |
| `PULocationID` | int | TLC taxi zone where the meter was engaged (pickup). |
| `DOLocationID` | int | TLC taxi zone where the meter was disengaged (dropoff). |
| `payment_type` | long | How the passenger paid: 0 = flex fare, 1 = credit card, 2 = cash, 3 = no charge, 4 = dispute, 5 = unknown, 6 = voided trip. |
| `fare_amount` | double | Time-and-distance fare calculated by the meter. |
| `extra` | double | Miscellaneous extras and surcharges. |
| `mta_tax` | double | MTA tax triggered automatically based on the metered rate. |
| `tip_amount` | double | Tip amount. Filled in automatically for credit card tips; **cash tips are not recorded**. |
| `tolls_amount` | double | Total tolls paid during the trip. |
| `improvement_surcharge` | double | Improvement surcharge assessed at the start of the trip. |
| `total_amount` | double | Total amount charged to the passenger. Does not include cash tips. |
| `congestion_surcharge` | double | Amount collected for the New York State congestion surcharge. |
| `Airport_fee` | double | Fee charged for pickups at LaGuardia and JFK airports. Spelled differently in some monthly files; normalized to `Airport_fee`. |

#### Technical columns added by the pipeline
| Column | Type | Description |
|---|---|---|
| `_source_file` | string | Path of the raw Parquet file the row came from. |
| `_year_month` | string | Month of the source file (`YYYY-MM`). Used to replace a single month without duplicating data. |
| `_ingested_at` | timestamp | When the row was loaded into the bronze table. |
Timestamps carry no time zone information (`timestamp_ntz`).
#### Known data caveats
- Cash tips are missing, so tip analysis only makes sense for card payments

### Taxi zone lookup

Loaded from TLC `taxi_zone_lookup.csv`. Bronze (`workspace.bronze.taxi_zones`) keeps the source as is, silver (`workspace.silver.taxi_zones`) uses snake_case names and `NULL` instead of the text `N/A`.

| Bronze column | Silver column | Description |
|---|---|---|
| `LocationID` | `location_id` | Zone ID, matches `PULocationID` and `DOLocationID`. Unique. |
| `Borough` | `borough` | Borough of the zone. |
| `Zone` | `zone` | Zone name. Not unique, always join on the ID. |
| `service_zone` | `service_zone` | TLC service zone. |

## Gold layer (dbt)

Column descriptions are in `dbt_project/models/schema.yml` and in Unity Catalog.

| Table | One row per | Purpose |
|---|---|---|
| `fct_trips` | trip | Trips with friendly column names, duration, pickup date and hour, and quality flags. |
| `dim_zone` | taxi zone | Zone names, boroughs and service zones. |
| `dim_payment_type` | payment type code | Names of the TLC payment codes 0-6 (dbt seed). |
| `agg_demand_by_hour` | pickup date and hour | Trip counts and duration statistics (question 1). |
| `agg_trips_by_zone` | zone and role (pickup or dropoff) | Trips, revenue and distance by zone (question 2). |
| `agg_revenue_and_tips` | payment type, pickup hour and distance bucket | Fares, tips and revenue (question 3). |
| `agg_efficiency_by_zone_hour` | pickup zone and hour | Distance, duration and fare sums (question 4). |
| `rpt_demand_by_hour` | hour of day | Trips and average duration. |
| `rpt_demand_by_weekday` | weekday | Total trips and average trips per day. |
| `rpt_demand_by_month` | month | Total trips and average trips per day. |
| `rpt_pickup_zones` | pickup zone | Trips, revenue and revenue per trip. |
| `rpt_dropoff_zones` | dropoff zone | Trips. |
| `rpt_pickups_vs_dropoffs` | zone | Pickups and dropoffs side by side. |
| `rpt_tip_pct_by_distance` | distance bucket | Card tips as a percentage of the fare. |
| `rpt_tip_pct_by_hour` | pickup hour | Card tips as a percentage of the fare. |
| `rpt_revenue_by_payment_type` | payment type | Fare and total amount per trip. |
| `rpt_efficiency_by_hour` | pickup hour | Average distance, duration, fare per km and speed. |
| `rpt_efficiency_by_zone` | pickup zone | Average distance, duration, fare per km and speed. |

- In `agg_trips_by_zone` every trip is counted twice: once in its pickup zone and once in its dropoff zone.
- `total_revenue` includes negative adjustments and excludes cash tips, which are not recorded in the source.
- `agg_efficiency_by_zone_hour` and the efficiency reports exclude trips flagged `has_zero_distance`, `has_negative_amount` or `has_outlier_distance`.
- Distances are in miles in the fact table and the aggregates, and in kilometres in the efficiency reports.
