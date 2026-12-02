# Technology choices

The project was also a way to learn tools common in data engineering job offers, mainly Databricks, PySpark and dbt. This document describes why each tool fits the project and why the alternatives fit it less well.

## Platform: Databricks Free Edition

Raw files (Volumes), Spark processing, a SQL warehouse, a catalog and scheduled jobs are available in one workspace, free of charge with no time limit (non-commercial use, daily usage quota).

Alternatives:
- **Snowflake:** a 30-day trial; afterwards the account is suspended unless it is paid for. A portfolio project has to keep running for months.
- **Microsoft Fabric:** a 60-day trial; afterwards notebooks and pipelines become inactive.
- **Google BigQuery sandbox:** free with no time limit, but tables expire after 60 days and data manipulation statements (for example `MERGE` or `DELETE`) are not supported, so monthly loads that replace data need a billing account. Python or Spark processing needs a separate service.
- **Local Spark or DuckDB:** free and fast, but without a shared catalog, SQL warehouse or scheduler; the pipeline would run only on one computer.

Tables are stored as Delta tables in Unity Catalog, the platform's defaults. Delta's `replaceWhere` replaces the data of one month without touching the others, which makes the monthly loads idempotent.

Free Edition limits, like serverless compute only, one 2X-Small SQL warehouse, at most 5 concurrent job tasks, are enough for this data, but not for production workloads.

## Processing: PySpark

PySpark runs inside Databricks, next to the data. It reads monthly Parquet files whose column types differ between months and unifies them, and the same code works for one month or many years.

Alternatives:

- **pandas, Polars, DuckDB:** one year of yellow taxi trips (about 41 million rows) fits in the memory of a single machine, so these tools would be simpler and faster to start at the current size. They run on one machine, while the data can grow to many years and to larger datasets, such as the high-volume for-hire vehicle trips (Uber, Lyft).

## Layers: medallion (bronze, silver, gold)

Raw data stays unchanged in bronze, so a cleaning rule can change and be re-applied without downloading the files again. Each layer has one purpose and its own checks, so an error can be traced to the step that caused it.

Alternative:
- **One step from source files to reports:** less code, but every change to a cleaning rule means reprocessing everything from the source, and wrong numbers in a report cannot be traced to a step.

## Gold transformations: dbt Core

SQL models with explicit dependencies (`ref`), tests and documentation in one project. The same project runs locally and as a Databricks job task, and the descriptions are written to the catalog.

Alternatives
- **Lakeflow Declarative Pipelines (formerly Delta Live Tables):** available only in Databricks, so the models could not move to another warehouse; Free Edition allows one active pipeline per type.
- **SQL notebooks or saved queries:** no dependency graph and no tests; the order of steps has to be kept manually.
- **PySpark for gold:** possible, but aggregations and their tests are shorter and easier to review in SQL.

## Orchestration: Databricks Jobs

Tasks, dependencies, a schedule, failure e-mails and code taken from GitHub, inside the platform that already runs the pipeline.

Alternatives:
- **Apache Airflow, Dagster, Prefect:** need their own server or a paid managed service. They are worth it when a pipeline connects several systems; here every step runs in Databricks.

## CI: GitHub Actions

The code is hosted on GitHub, so workflows run on every pull request and a ruleset makes the checks required before merging. Free for public repositories.

Alternatives:
- **GitLab CI, Azure Pipelines:** equivalent features, but the code would have to be moved or mirrored to another service.
- **Jenkins:** needs its own server.

## Deployment: Declarative Automation Bundles and a service principal

The job definition lives in the repository, is reviewed in pull requests and is deployed by GitHub Actions. The job runs as a service principal with access limited to the project's schemas, volume, SQL warehouse and job, so it does not depend on a person's account.

- **Configuring the job in the UI:** no history, no review and no way to recreate the job from code.
- **Terraform (Databricks provider):** manages any Databricks resource, including workspaces and permissions, but needs more setup; bundles are made for deploying Databricks projects such as jobs.
- **Personal access token in CI:** quick to set up, but tied to one person, with all of that person's permissions, and short-lived.

The service principal's OAuth secret uses the `all-apis` scope, because the Databricks CLI always requests it. Access is limited by the principal's entitlements, Unity Catalog grants and job permissions instead.

## Tests: pytest

Tests are plain functions with `assert`, and a failed assertion shows the compared values. Fixtures provide shared setup: temporary folders for downloads and one Spark session for all Spark tests (`tests/conftest.py`). The same command runs locally and in CI.

- **unittest** (standard library): needs no installation, but tests must be classes with methods such as `self.assertEqual`, and shared setup like a Spark session needs class-level set-up methods; the same checks take more code.
- **doctest:** checks examples written in docstrings; suitable for small functions, not for tests with mocks or a Spark session.

## Linting: ruff

One tool checks for errors (for example unused imports or undefined names), import order and outdated syntax, fixes many issues automatically and checks the whole project in seconds. Its rules are configured in one place and the same command runs in CI.

- **flake8 with isort:** similar checks, but two tools with separate configurations, and flake8 only reports issues without fixing them.
- **pylint:** deeper analysis, but slower and with many opinionated warnings that need configuring before they are useful.
- **black:** a formatter that changes the layout of code; it complements a linter rather than replacing it. 

## Download: requests

The source files are published on a website, so the first step is an HTTP download. A `requests` session adds timeouts and retries on server errors, and it is easy to replace with a mock in tests.

Alternatives:
- **urllib** (standard library): retries and streaming downloads need more code.
- **wget or curl** in a shell step: harder error handling and no unit tests.
- **Databricks Auto Loader:** loads files that already are in cloud storage; it does not download them from a website.

## Charts: matplotlib

Charts are static PNG files in `docs/images`, displayed directly in `docs/analysis.md` on GitHub, so anyone can see the results without a Databricks account. A script rebuilds them from the gold tables.

- **Plotly:** interactive HTML charts, but GitHub does not run JavaScript in Markdown, so they cannot be shown in the documentation.
- **Databricks dashboards, Power BI:** interactive, but viewers need access to the workspace or a Power BI licence.

## Trade-offs

- **Two transformation tools.** PySpark builds bronze and silver because reading files and unifying their schemas is awkward in SQL; dbt builds gold because SQL models, tests and documentation fit it best. The cost is two styles of code in one project.
- **Platform dependence.** Jobs, Volumes and Unity Catalog are specific to Databricks. The dbt models and the Python cleaning logic would move to another platform with fewer changes.