# NYC Taxi Pipeline

[![CI](https://github.com/JagodaWiecek/nyc-taxi-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/JagodaWiecek/nyc-taxi-pipeline/actions/workflows/ci.yml)

An automated data pipeline on Databricks that turns 41 million NYC yellow taxi trips from 2024 into tested, analytics-ready tables and answers four business questions about demand, locations, revenue and efficiency.

**Stack:** Python, PySpark, Delta Lake, Unity Catalog, dbt, Databricks Jobs, Declarative Automation Bundles, GitHub Actions, pytest, ruff.

**Highlights**
- Medallion architecture: raw files → bronze → silver (cleaning rules and quality flags) → gold (dbt fact, dimensions, aggregates and reports).
- 43 Python tests, 10 of them on a real Spark session, plus dbt tests that check every aggregate against the fact table.
- CI on every pull request, the Databricks job is defined as code and deployed by GitHub Actions as a service principal with least-privilege access.
- Profiling drove the cleaning rules: for example, a recorded 398,609-mile trip that inflated average speeds was traced and flagged.

**Results** ([full analysis with charts](docs/analysis.md)): demand peaks at 6 pm and on Thursdays, JFK Airport is the busiest pickup zone, card tips fall from 29% of the fare on short trips to 17% on trips over 20 miles, and daytime taxis average about 16 km/h.

## Business questions

1. **Demand:** at what hours and on which days are there the most trips, and how does demand change over the year?
2. **Locations:** which pickup and dropoff zones, like airports or Manhattan, generate the most trips and revenue?
3. **Revenue and tips:** what drives revenue and tip size: payment type, time of day or distance?
4. **Efficiency:** what are the average distance, duration and price per km, by hour and by zone?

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
- [x] HTTP client that downloads monthly Parquet files and the zone lookup into a Databricks Volume
- [x] Bronze layer: load raw files into Delta tables (PySpark)
- [x] Error handling (custom exceptions) and logging
- [x] Profiling of the bronze data
- [x] Silver layer: cleaning, typing, duplicates and quality flags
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
- [x] Continuous deployment of the Databricks job (GitHub Actions)
- [x] Apply catalog comments as part of the pipeline run (main.py)
- [x] Development guide (docs/development.md)

**Tests**
- [x] TLC client (mocked HTTP, no internet needed)
- [x] Bronze ingestor logic (mocked Spark)
- [x] Silver transformer logic (mocked Spark)
- [x] Silver cleaning rules and bronze reading on a real Spark session (in CI)
- [x] Gold layer (dbt tests: unique, not_null, relationships, accepted_values)
- [x] Aggregates match the fact table (custom dbt tests)
- [ ] End-to-end pipeline test on a small sample

**Later ideas**
- [ ] Zone geometry from the TLC shapefile (maps and zone area)
- [ ] LLM assistant for business questions in plain language: retrieves table and column descriptions from the catalog (RAG over metadata), runs read-only SQL on the gold layer and is measured on a fixed set of test questions.

## Project structure
```
├── .github/
│   └── workflows/
│       ├── ci.yml           # lint, tests and dbt parse on every pull request
│       └── deploy.yml       # deploys the Databricks job after a merge to main
├── databricks.yml           # Databricks job definition (bundle)
├── resources/
│   └── nyc_taxi_pipeline.job.yml   # tasks, schedule and notifications of the job
├── main.py                  # entry point of the Databricks job
├── pytest.ini
├── requirements.txt         # runtime dependencies
├── requirements-dev.txt     # test, lint, dbt and chart tools
├── src/
│   ├── config.py            # paths, URLs, date range, thresholds, chart settings
│   ├── clients.py           # TlcClient: downloads files from TLC
│   ├── ingest.py            # BronzeIngestor: raw files -> bronze tables
│   ├── transform.py         # SilverTransformer: bronze -> silver (cleaning rules)
│   ├── catalog_docs.py      # table and column comments in Unity Catalog
│   └── exceptions.py        # custom exceptions
├── analysis/
│   ├── bronze_profile.py    # queries behind docs/data_quality.md
│   └── charts.py            # builds docs/images from the rpt_ tables
├── tests/
│   ├── conftest.py          # shared Spark session for the Spark tests
│   ├── test_clients.py
│   ├── test_ingest.py
│   ├── test_ingest_spark.py
│   ├── test_transform.py
│   └── test_transform_spark.py
├── dbt_project/
│   ├── dbt_project.yml
│   ├── profiles.yml         # connection settings read from environment variables
│   ├── seeds/               # dim_payment_type.csv and its tests
│   ├── models/
│   │   ├── sources.yml      # silver tables as dbt sources
│   │   ├── schema.yml       # descriptions and tests
│   │   ├── fct_trips.sql    # fact: one row per trip
│   │   ├── dim_zone.sql     # dimension: taxi zones
│   │   ├── agg_*.sql        # aggregates for the business questions
│   │   └── reports/         # rpt_ tables: answers to the business questions
│   └── tests/               # custom tests: aggregates match the fact table
└── docs/
    ├── analysis.md
    ├── data_dictionary.md
    ├── data_quality.md
    ├── development.md
    ├── technology_choices.md
    └── images/              # charts answering the business questions
    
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

The Databricks job `nyc-taxi-pipeline` is defined as code in `databricks.yml` and `resources/` (Declarative Automation Bundles) and runs the pipeline from the `main` branch:

1. `bronze_silver`: `main.py` downloads new files, builds bronze and silver and applies the catalog comments; months already loaded are skipped.
2. `gold_dbt`: `dbt build` builds and tests the gold layer; it runs only if the first task succeeds. Local dbt build `gold_dev`, only job builds main `gold` table

The job runs monthly as the service principal `github-actions-deployer` and sends an e-mail if a task fails. A merge to `main` that changes the job definition deploys it automatically (`.github/workflows/deploy.yml`).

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
