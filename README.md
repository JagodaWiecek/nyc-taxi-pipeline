# nyc-taxi-pipeline
A data engineering project that ingests NYC TLC yellow taxi trip data into
Databricks using Python and PySpark. The goal is a fully automated pipeline, medallion architecture, with tests, CI/CD and dbt models.
## Goal
Build an automated, tested data pipeline that turns raw NYC yellow taxi trip
data into analytics-ready tables, medallion architecture bronze, silver, gold,
so that we can answer where, when and how much people ride, and what drives
revenue and tips.

### Business questions

1. **Demand:** at what hours and on which days are there the most trips, and how does demand change over the year?
2. **Locations:** which pickup and dropoff zones, like airports or Manhattan, generate the most trips and revenue?
3. **Revenue and tips:** what drives revenue and tip size, payment type, time of day or distance?
4. **Efficiency:** what are the average distance, duration and price per mile, by hour and by zone?

## Architecture

```mermaid
flowchart LR
    TLC["NYC TLC website<br/>monthly Parquet + zone CSV"] -->|TlcClient| RAW[("Volume<br/>bronze.raw")]
    RAW -->|BronzeIngestor| BRONZE[("bronze<br/>raw tables")]
    BRONZE -->|SilverTransformer| SILVER[("silver<br/>cleaned, flagged")]
    SILVER -->|dbt build| GOLD[("gold<br/>fct, dim, agg, rpt")]
    GOLD -->|charts.py| DOCS["docs/analysis.md<br/>charts"]
```

## Status
**Code**
- [x] Config class with all project parameters
- [x] HTTP client that downloads monthly Parquet files into a Databricks Volume
- [x] Bronze layer: load raw files into a Delta table (PySpark)
- [x] Error handling (custom exceptions) and logging
- [x] Profiling of the bronze data
- [x] Silver layer: cleaning, typing and duplicates
- [x] Gold layer with dbt
  - [x] Fact table (`fct_trips`)
  - [x] Dimensions (`dim_zone`, `dim_payment_type`)
  - [x] Question 1: demand (aggregate and reports)
  - [x] Question 2: locations (aggregate and reports)
  - [x] Question 3: revenue and tips (aggregate and reports)
  - [x] Question 4: efficiency (aggregate and reports)
  - [x] Table and column descriptions in Unity Catalog (`persist_docs`)
- [x] Analysis write-up with charts (docs/analysis.md)
- [x] GitHub Actions CI
- [x] Scheduled Databricks job (no notebooks)
- [x] Apply catalog comments as part of the pipeline run (main.py)
- [ ] Development guide (docs/development.md)

**Tests**
- [x] TLC client (mocked HTTP, no internet needed)
- [x] Bronze ingestor logic (mocked Spark)
- [x] Silver transformer logic (mocked Spark)
- [x] Silver cleaning rules on a real Spark session (written, waiting for CI)
- [x] Gold layer (dbt tests: unique, not_null, relationships)
- [x] Aggregates match the fact table (custom dbt tests)
- [ ] End-to-end pipeline test on a small sample

**Later ideas**
- [ ] Zone geometry from the TLC shapefile (maps and zone area)

## Project structure
```
├── main.py                  # entry point of the Databricks job
├── .github/workflows/ci.yml   # lint, tests and dbt parse on every pull request
├── pytest.ini
├── requirements.txt         # runtime dependencies
├── requirements-dev.txt     # test and lint tools
├── src/
│   ├── config.py            # paths, URLs, date range
│   ├── clients.py           # TlcClient: downloads files from TLC
│   ├── ingest.py            # BronzeIngestor: raw files -> bronze table
│   ├── transform.py         # SilverTransformer: bronze -> silver (cleaning rules)
│   ├── catalog_docs.py      # table and column comments in Unity Catalog
│   └── exceptions.py        # custom exceptions
├── analysis/
│   ├── bronze_profile.py    # queries behind docs/data_quality.md
│   └── charts.py
├── tests/
│   ├── test_clients.py
│   ├── test_ingest.py
│   ├── test_transform.py
│   ├── conftest.py   # shared Spark session for the Spark tests
│   ├── test_ingest_spark.py
│   └── test_transform_spark.py
├── dbt_project/
│   ├── dbt_project.yml
│   ├── profiles.yml         # connection settings read from environment variables
│   ├── seeds/
│   │   └── dim_payment_type.csv   # payment type codes (dbt seed)
│   ├── tests/
│   │   ├── agg_demand_matches_fct_trips.sql
│   │   └── agg_trips_by_zone_matches_fct_trips.sql
│   └── models/
│       ├── sources.yml      # silver table as a dbt source
│       ├── schema.yml       # descriptions and tests
│       ├── fct_trips.sql    # fact table: one row per trip
│       ├── dim_zone.sql
│       ├── agg_demand_by_hour.sql      # aggregate for question 1
│       ├── agg_trips_by_zone.sql       # aggregate for question 2
│       ├── agg_revenue_and_tips.sql    # aggregate for question 3
│       └── reports/         # rpt_ tables: answers to the business questions
└── docs/
    ├── data_dictionary.md
    ├── data_quality.md
    ├── analysis.md
    └── images/              # charts answering the business questions (built by analysis/charts.py)
    
```

## Data

Source: [NYC TLC Trip Record Data](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) (yellow taxi, one Parquet file per month). Files are stored in the Unity Catalog Volume `workspace.bronze.raw`.
The date range is set in `src/config.py` (currently 2024-01 to 2024-12).
| Table | Layer | Content |
|---|---|---|
| `workspace.bronze.yellow_trips` | bronze | trips as received |
| `workspace.bronze.taxi_zones` | bronze | taxi zone lookup as received |
| `workspace.silver.yellow_trips` | silver | cleaned trips with quality flags |
| `workspace.silver.taxi_zones` | silver | cleaned zone lookup |
| `workspace.gold.fct_trips` | gold | one row per trip (dbt) |
| `workspace.gold.dim_zone` | gold | taxi zones, one row per zone (dbt) |
| `workspace.gold.dim_payment_type` | gold | payment type codes and names (dbt seed) |
| `workspace.gold.agg_*` | gold | trips summed per question (hour, zone, payment type and distance) |
| `workspace.gold.rpt_*` | gold | answers to the business questions, one table per chart |

Both bronze and silver are processed **one month at a time**, using the
`_year_month` column. A new month is processed without recomputing the
previous ones, and re-running the pipeline skips months that are already
loaded. The zone lookup is a single small file, loaded once.

## Orchestration

The Databricks job `nyc-taxi-pipeline` runs the whole pipeline from the `main` branch on GitHub:

1. `bronze_silver`: `main.py` downloads new files and builds bronze and silver; months already loaded are skipped.
2. `gold_dbt`: `dbt build` builds and tests the gold layer; it runs only if the first task succeeds.

The job runs monthly and sends an e-mail if a task fails.

## Prerequisites

- A Databricks workspace (the Free Edition is enough) with a SQL warehouse.
- Python 3.12 and Git.
- Java 17, only to run the Spark tests locally, without it they are skipped.
- For dbt and the charts run locally: the warehouse's server hostname and HTTP path and a personal access token. They are set as environment variables.

## Getting started

1. Create the schemas and the Volume in Databricks (SQL editor):
   ```sql
   CREATE SCHEMA IF NOT EXISTS workspace.bronze;
   CREATE SCHEMA IF NOT EXISTS workspace.silver;
   CREATE SCHEMA IF NOT EXISTS workspace.gold;
   CREATE VOLUME IF NOT EXISTS workspace.bronze.raw;
   ```
2. Run the pipeline in Databricks, either as the job described in Orchestration, or once from a notebook in the repository's Git folder:
   ```python
   from main import run
   from src.config import Config

   run(spark, Config())
   ```
   Every step is idempotent: files and months already loaded are skipped. To reprocess months after changing a cleaning rule, call `ingest_range` or `transform_range` with `force=True`.
3. Set up the local environment:
   ```
   python -m venv .venv
   .venv\Scripts\activate.bat        # Windows cmd
   pip install -r requirements-dev.txt
   ```
4. Run the checks (the same as in CI):
   ```
   ruff check .
   pytest -rs
   ```
   The Spark tests need Java and are skipped without it.
5. Set the connection details for dbt and the charts (Windows cmd syntax, no quotes; the values stay out of the repository):
   ```
   set DATABRICKS_HOST=<server hostname, without https://>
   set DATABRICKS_HTTP_PATH=<HTTP path of the SQL warehouse>
   set DATABRICKS_TOKEN=<personal access token>
   ```
6. Build and test the gold layer, from the `dbt_project` folder:
   ```
   dbt debug --profiles-dir .
   dbt build --profiles-dir .
   ```
7. Rebuild the charts, from the repository root:
   ```
   python -m analysis.charts
   ```
   
Already downloaded files are skipped, so the download can be safely re-run.
## Documentation

- [Data dictionary](docs/data_dictionary.md): columns and layer principles
- [Data quality](docs/data_quality.md): findings from profiling the bronze data
- [Analysis](docs/analysis.md): answers to the business questions with charts
- [Development](docs/development.md): explains how to start it up
- [Technology choices](docs/technology_choices.md): explains the specific choice of technology and the alternatives 
