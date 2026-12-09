# Development guide

## Where each part runs

| Part | Edited and run in | Why |
|---|---|---|
| `src/`, `main.py` | Databricks (Git folder, notebook for manual runs) | needs Spark, Volumes and Unity Catalog |
| `dbt_project/` | local computer | dbt runs from the command line against the SQL warehouse |
| `analysis/charts.py` | local computer | writes PNG files into the repository |
| `.github/`, `docs/`, `tests/` | local computer | checked by CI before merging |

## Workflow

1. Create a new branch from `main` for each change, for example `pipeline-job` or `docs-orchestration`.
2. Commit and push the changes to that branch.
3. Open a pull request to `main`. CI runs ruff, the tests and `dbt parse`.
4. Merge the pull request when CI passes. Direct pushes to `main` are blocked, so every change goes through these steps.

The Databricks job takes its code from `main`, so a change reaches the job only after it is merged.

## Checks

```
ruff check .
pytest -rs
```

The Spark tests (`tests/test_*_spark.py`) start a local Spark session and need Java 17. Without Java they are skipped; in CI a missing Java is an error, so they always run there. In Databricks they are skipped as well, because a notebook already has its own Spark session.

## Running the pipeline manually

From a notebook in the repository's Git folder:

```python
from main import run
from src.config import Config

run(spark, Config())
```

To reprocess months after changing a cleaning rule:

```python
from src.config import Config
from src.transform import SilverTransformer

config = Config()
SilverTransformer(spark, config).transform_range(config.start_month, config.end_month, force=True)
```

A rule that adds a column changes the table schema, which the monthly overwrite does not accept. In that case drop the silver table and run `run` again.

To run the tests in a Databricks notebook:

```python
import sys
sys.dont_write_bytecode = True

import pytest
pytest.main(["tests", "-v", "-p", "no:cacheprovider"])
```

Files in the Databricks workspace do not allow creating `__pycache__` folders, so Python bytecode and the pytest cache are switched off.

The local dbt builds `gold_dev` table, only job builds main `gold` table

## Configuration

- `src/config.py`, class `Config`: catalog, schemas, date range, source URLs and cleaning thresholds (`max_trip_distance_miles`).
- `src/config.py`, class `ChartConfig`: output folder, resolution and colours of the charts.
- `dbt_project/dbt_project.yml`, `vars`: values used in dbt models (`km_per_mile`).

## Design decisions in the code

- **One month at a time.** Bronze and silver replace only the rows of one `_year_month` (Delta `replaceWhere`). Months already loaded are skipped unless `force=True`, so every step can be re-run safely.
- **Errors are collected per month.** `ingest_range` and `transform_range` process all months, then raise one error listing the months that failed. A broken month does not stop the others, and the job still ends as failed.
- **Flags instead of deleting.** Suspicious trips (negative amounts, zero or outlier distance) stay in silver with a flag; each gold model decides whether to exclude them.
- **String filters in Spark code.** Filters such as `"_year_month = '2024-01'"` are written as strings instead of `F.col(...)` expressions, so the mocked tests run without a Spark session.
- **Logging.** Modules log through `logging.getLogger(__name__)`. `main.py` and notebooks call `logging.basicConfig(..., force=True)`, because Databricks configures the root logger before the code runs, and without `force=True` the call would have no effect.

## Deployment

- The job is deployed only by GitHub Actions after a merge to `main`, as the service principal `github-actions-deployer`, which owns the job and runs it. Locally, use only `databricks bundle validate` (with `BUNDLE_VAR_deployer_sp_id` and `BUNDLE_VAR_alert_email` set); a local `deploy` would change the job owner and make the next automated deployment fail.
- The workflow reads its credentials from the GitHub environment `production`, available only to the `main` branch: `DATABRICKS_CLIENT_ID`, `DATABRICKS_CLIENT_SECRET` and `ALERT_EMAIL`.
- The OAuth secret expires on 1 March 2027. To rotate it: generate a new secret for the service principal, update `DATABRICKS_CLIENT_SECRET`, run the Deploy workflow manually, then delete the old secret.
- Gold tables are owned by the service principal; human users have `SELECT` on the gold schema. A local `dbt build` cannot replace them.