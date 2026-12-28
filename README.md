# FX Rate Pipeline

A Python data pipeline that collects daily foreign exchange reference rates from the European Central Bank (ECB) through the Frankfurter API, stores them in PostgreSQL, and generates SQL reports.

## Project Overview

FX Rate Pipeline is a Python data engineering project that
collects ECB reference exchange rates through the Frankfurter
API and stores them in PostgreSQL.

The pipeline supports incremental ingestion, historical
backfill, data quality validation, reconciliation, and
execution monitoring.

## Features

- Fetch EUR exchange rates for USD, GBP, and JPY.
- Validate exchange rates and currency codes.
- Retry transient API failures.
- Load data into PostgreSQL using idempotent upserts.
- Perform incremental ingestion with a configurable lookback.
- Support initial data loading with a configurable bootstrap window.
- Detect and backfill missing observations.
- Record execution metrics and pipeline status.
- Rotate application logs.
- Run unit and integration tests with pytest.
- Automatically run tests using GitHub Actions.
- Generate analytical reports using SQL.

## Architecture

```mermaid
flowchart TD
    A[Manual Run / Windows Task Scheduler] --> B[run_daily.py]

    B --> C[Start Pipeline Run]
    C --> D[Incremental Ingestion]

    D --> E[Read Latest Rate Date]
    E --> F[Plan Date Range]
    F --> G[Frankfurter API]

    G --> H[Validation and Filtering]
    H --> I[PostgreSQL Upsert]

    I --> J[Reconciliation - Last 30 Days]
    J --> K[Check Expected Publication Dates]
    K --> L{Missing Observations?}

    L -->|Yes| M[Historical Backfill]
    M --> N[Validate and Upsert]
    N --> O[Verify Reconciliation]

    L -->|No| P[Complete Pipeline]
    O --> P

    P --> Q[Update Pipeline Run Status]

    B --> R[Logging and Metrics]
    C --> S[pipeline_runs]

    Q --> S
    I --> T[PostgreSQL fx_rates]
    N --> T
    T --> U[SQL Reports]
```

<details>
<summary>Excalidraw architecture diagram</summary>

![FX Rate Pipeline architecture](docs/images/architecture.png)

[Edit the diagram in Excalidraw](docs/architecture.excalidraw)

</details>

### Incremental Ingestion

The pipeline reads the latest available rate date from
PostgreSQL to determine the next ingestion window.

A configurable lookback period allows previously fetched
observations to be retrieved again.

For example:

| Parameter            | Value           |
| -------------------- | --------------- |
| Latest database date | 2026-12-18      |
| End date             | 2026-12-24      |
| Lookback             | 3 calendar days |
| Start date           | 2026-12-16      |

If the database is empty, the pipeline uses a configurable
30-day bootstrap window for initial data loading.

### Reconciliation

The reconciliation process checks expected publication dates
within a recent 30-day window.

It uses a configured TARGET publication calendar to exclude
weekends and TARGET holidays.

If an expected observation is missing, the pipeline
requests historical data and upserts the missing rates.

Currently, the TARGET calendar is configured for 2026 and 2027.
Additional years must be configured before reconciliation
can process those periods.

## Tech Stack

| Technology             | Purpose                     |
| ---------------------- | --------------------------- |
| Python                 | Data extraction and loading |
| Requests               | HTTP requests               |
| Psycopg                | PostgreSQL connection       |
| PostgreSQL             | Data storage                |
| Docker Compose         | Database deployment         |
| SQL                    | Data analysis and reporting |
| Windows Task Scheduler | Daily pipeline execution    |
| Git                    | Version control             |

```text
fx-rate-pipeline/
├── .github/
│ └── workflows/
│ └── ci.yml
├── src/
│ ├── fetch_rates.py
│ ├── load_rates.py
│ ├── incremental.py
│ ├── reconciliation.py
│ ├── observability.py
│ ├── run_history.py
│ └── run_daily.py
├── sql/
│ ├── 01_create_table.sql
│ ├── 02_reports.sql
│ ├── 03_data_quality.sql
│ └── 04_pipeline_runs.sql
├── tests/
│ ├── integration/
│ │ ├── conftest.py
│ │ ├── test_postgres.py
│ │ ├── test_incremental_postgres.py
│ │ └── test_reconciliation_postgres.py
│ ├── test_fetch_rates.py
│ ├── test_load_rates.py
│ ├── test_api_retry.py
│ ├── test_incremental.py
│ ├── test_reconciliation.py
│ ├── test_observability.py
│ └── test_run_daily.py
├── docs/
│ └── images/
├── .gitignore
├── compose.yaml
├── compose.test.yaml
├── pytest.ini
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

### Main Files

- `fetch_rates.py` fetches and validates exchange rates from the API.
- `load_rates.py` inserts or updates exchange rates in PostgreSQL.
- `run_daily.py` executes the daily pipeline and writes execution logs.
- `01_create_table.sql` creates the exchange rates table.
- `02_reports.sql` contains analytical SQL queries.
- `compose.yaml` defines the PostgreSQL container.
- `requirements.txt` lists Python dependencies.

## Data Source

The pipeline uses the [Frankfurter API](https://frankfurter.dev/) with the ECB provider.

Supported currency pairs in the current configuration

- EUR → USD
- EUR → GBP
- EUR → JPY

The data represents reference exchange rates. Rates may be unavailable on weekends and holidays.

## Database Schema

Table `fx_rates`

| Column           | Data Type      | Description               |
| ---------------- | -------------- | ------------------------- |
| `rate_date`      | DATE           | Date of the exchange rate |
| `base_currency`  | CHAR(3)        | Base currency code        |
| `quote_currency` | CHAR(3)        | Quote currency code       |
| `rate`           | NUMERIC(20,10) | Exchange rate             |
| `fetched_at`     | TIMESTAMPTZ    | Time the data was fetched |
| `source`         | TEXT           | Data source               |

### Primary Key

```sql
PRIMARY KEY (rate_date, base_currency, quote_currency)
```

Each currency pair has at most one record per date.

The loader uses `ON CONFLICT DO UPDATE` to update existing records when the same key is received again.

## Getting Started

### Prerequisites

- Python 3
- Docker Desktop with Docker Compose
- Git
- Internet access

### 1. Clone the Repository

```powershell
git clone <REPOSITORY_URL>
cd fx-rate-pipeline
```

Replace `<REPOSITORY_URL>` with the GitHub repository URL.

### 2. Create a Virtual Environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```powershell
python -m pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root.

```dotenv
POSTGRES_DB=fx_rates_db
POSTGRES_USER=fx_user
POSTGRES_PASSWORD=your_local_password
```

Choose a local password and keep the `.env` file out of version control.

### 5. Start PostgreSQL

```powershell
docker compose up -d
docker compose ps
```

The database is available on host port `5434`.

### 6. Create the Database Table

```powershell
docker compose exec db psql -U fx_user -d fx_rates_db -f /sql/01_create_table.sql
docker compose exec db psql -U fx_user -d fx_rates_db -v ON_ERROR_STOP=1 -f /sql/04_pipeline_runs.sql
```

## Running the Pipeline

### Fetch Latest Rates

```powershell
python src\fetch_rates.py
```

This command fetches and displays the latest available rates.

### Load Latest Rates

```powershell
python src\load_rates.py
```

This command fetches the latest rates and stores them in PostgreSQL.

### Historical Backfill

```powershell
python src\load_rates.py --from-date 2026-12-01 --to-date 2026-12-17
```

The pipeline loads rates within the requested date range.

### View Stored Data

```powershell
docker compose exec db psql -U fx_user -d fx_rates_db -P pager=off -c "SELECT * FROM fx_rates ORDER BY rate_date, quote_currency;"
```

## Streamlit Dashboard

Start PostgreSQL with `docker compose up -d` and ensure the database
tables have been created using the Getting Started instructions above.
From the project root in PowerShell, with the virtual environment active, run

```powershell
python -m pip install -r requirements-dashboard.txt
python -m streamlit run dashboard/app.py
```

Open the local URL printed by Streamlit, usually http://localhost:8501.
The Overview tab shows the latest rate, changes, monthly averages and recent
observations. Use the currency and date-range filters to explore the charts.
The Observations and Converter tabs provide the full history and EUR conversion.
The dashboard reads the same `.env` database settings as the pipeline.
Press Ctrl+C in the terminal to stop Streamlit.

## Airflow DAG (local development with WSL2)

The DAG in `airflow/dags/fx_daily.py` runs the existing daily pipeline as
one Bash task. Airflow supports Linux environments; on Windows use WSL2
or Linux containers. This example uses WSL2 and the PostgreSQL container
started in Getting Started. See the [Airflow prerequisites](https://airflow.apache.org/docs/apache-airflow/stable/installation/prerequisites.html)
and [installation guide](https://airflow.apache.org/docs/apache-airflow/stable/installation/installing-from-pypi.html).

In PowerShell, start the database and open Ubuntu in WSL2
(`wsl --install` can install WSL if it is not already installed).

```powershell
docker compose up -d db
docker compose ps
wsl
```

In the WSL terminal, use Linux virtual environments. The example below
assumes Ubuntu with Python 3.14 and the project at the Windows path shown.
Install `python3-venv` if the venv module is missing. For another Python
version, use the matching Airflow constraints file.

```bash
export FX_PROJECT_DIR="/mnt/d/Data Engineer/Projects/fx-rate-pipeline"
python3 -m venv "$HOME/venvs/fx-pipeline"
export FX_PYTHON_EXECUTABLE="$HOME/venvs/fx-pipeline/bin/python"
"$FX_PYTHON_EXECUTABLE" -m pip install -r "$FX_PROJECT_DIR/requirements.txt"
python3 -m venv "$HOME/venvs/airflow-fx"
source "$HOME/venvs/airflow-fx/bin/activate"
pip install "apache-airflow==3.4.1" apache-airflow-providers-standard \
  --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-3.4.1/constraints-3.14.txt"
export AIRFLOW_HOME="$HOME/airflow-fx"
export AIRFLOW__CORE__DAGS_FOLDER="$FX_PROJECT_DIR/airflow/dags"
```

Before starting Airflow, verify the Linux pipeline environment can connect
to the database. Docker Desktop must expose port 5434 to WSL. This command
uses the project's existing `.env` without printing credentials.

```bash
cd "$FX_PROJECT_DIR"
PYTHONPATH=src "$FX_PYTHON_EXECUTABLE" -c 'from load_rates import get_connection; c = get_connection(); print(c.execute("SELECT 1").fetchone()); c.close()'
airflow dags list-import-errors --local
airflow standalone
```

Open http://localhost:8080 and use the credentials printed by standalone
or stored in the generated password file under `AIRFLOW_HOME`. Find
`fx_rate_daily`, unpause it if you want scheduling, and trigger a run.
Inspect the `run_daily_pipeline` task log and the `pipeline_runs` table.
The schedule is 18:00 UTC on weekdays, with up to two task retries.
The task writes to the configured project database. Stop standalone with
Ctrl+C. See the [Airflow quick start](https://airflow.apache.org/docs/apache-airflow/stable/start.html)
for local development details.

If the connection check fails, verify Docker Desktop WSL integration,
port 5434 and the project `.env` before triggering the DAG. The current
pipeline connects to `localhost:5434` from the Linux environment.

## SQL Reports

Run all reports with

```powershell
docker compose exec db psql -U fx_user -d fx_rates_db -P pager=off -f /sql/02_reports.sql
```

The reports include

- Percentage changes between consecutive observations using `LAG()`.
- Monthly average exchange rates using `AVG()` and `GROUP BY`.
- Currency conversion using the latest available rate.

### Example Currency Conversion

If the stored EUR/USD rate is `1.0704`

```text
100 EUR × 1.0704 = 107.04 USD
```

### Check for Duplicate Keys

```sql
SELECT
    rate_date,
    base_currency,
    quote_currency,
    COUNT(*)
FROM fx_rates
GROUP BY rate_date, base_currency, quote_currency
HAVING COUNT(*) > 1;
```

The query should return zero rows.

## Pipeline Execution Monitoring

Each daily pipeline execution is tracked in the
`pipeline_runs` PostgreSQL table.

The table records:

- Unique pipeline run ID.
- Execution mode and status.
- Start and finish timestamps.
- Execution duration.
- Requested ingestion date range.
- Received, validated, and loaded record counts.
- Error messages when execution fails.

Supported execution statuses:

- `RUNNING`
- `SUCCESS`
- `FAILED`

### View Recent Pipeline Runs

```sql
SELECT
    run_id,
    mode,
    status,
    started_at,
    duration_seconds,
    records_received,
    records_validated,
    records_loaded
FROM pipeline_runs
ORDER BY started_at DESC
LIMIT 10;
```

## Daily Automation

Run the daily pipeline manually with

```powershell
python src\run_daily.py
```

Execution logs are written to

```text
logs/daily.log
```

View recent logs with

```powershell
Get-Content logs\daily.log -Tail 15
```

### Windows Task Scheduler

Create a daily task that runs the virtual environment's Python executable.

**Program/script**

```text
<PROJECT_DIR>\.venv\Scripts\python.exe
```

**Add arguments**

```text
"<PROJECT_DIR>\src\run_daily.py"
```

**Start in**

```text
<PROJECT_DIR>
```

Replace `<PROJECT_DIR>` with the absolute path to the project directory.

The local machine, Docker Engine, and PostgreSQL container must be running when the task executes.

### Logging and Log Rotation

The pipeline uses Python's logging module with
a rotating file handler.

Log configuration:

- Log file: `logs/daily.log`
- Maximum file size: 5 MB.
- Backup files: 3.
- Encoding: UTF-8.

Each log record includes a pipeline run ID
to help trace individual executions.

View recent logs:

```powershell
Get-Content logs\daily.log -Tail 15
```

## Testing

Install development dependencies:

```powershell
python -m pip install -r requirements-dev.txt
```

### Run Unit Tests

```powershell
python -m pytest -m "not integration" -v
```

### Run Integration Tests

Start the test PostgreSQL container:

```powershell
docker compose -p fx-rate-tests -f compose.test.yaml up -d --wait
```

Enable integration tests:

```powershell
$env:FX_RUN_INTEGRATION = "1"
```

Run integration tests:

```powershell
python -m pytest -m integration -v
```

Disable integration tests:

```powershell
Remove-Item Env:\FX_RUN_INTEGRATION
```

Stop the test database:

```powershell
docker compose -p fx-rate-tests -f compose.test.yaml down
```

Integration tests use an isolated PostgreSQL schema
for each test and remove it after execution.

## Continuous Integration

GitHub Actions automatically runs tests on pushes
and pull requests.

The CI workflow includes:

- Python 3.13 environment setup.
- PostgreSQL 18 service container.
- Dependency installation.
- Unit tests.
- PostgreSQL integration tests.

Workflow configuration:

`.github/workflows/ci.yml`.

## Data Quality and Reliability

The pipeline handles

- Invalid date formats.
- Invalid date ranges.
- Missing required fields.
- Nonpositive exchange rates.
- Unexpected currency codes.
- Duplicate database keys.
- API and database errors through execution logs.

Historical responses are filtered to the requested date range.

## Project Screenshots

### FX Rate Dashboard

![FX Rate Dashboard overview](docs/images/dashboard-overview.png)

### Pipeline Execution

![Successful pipeline execution](docs/images/pipeline-run.png)

### PostgreSQL Data

![Stored exchange rates](docs/images/postgres-data.png)

### Exchange Rate Changes

![SQL exchange rate changes](docs/images/sql-rate-changes.png)

### Monthly Reports and Currency Conversion

![Monthly averages and currency conversion](docs/images/sql-monthly-report.png)

### Automated Tests

![Pytest results](docs/images/pytest-results.png)

### GitHub Actions

![Successful CI workflow](docs/images/github-actions.png)

## Limitations

- Reference rates are published according to the provider's schedule.
- Weekend and holiday observations may be unavailable.
- Monthly averages reflect the observations stored in the database.
- Daily scheduling depends on the local Windows environment.
- A missed daily run may require a historical backfill.

## Future Improvements

- Split the Airflow pipeline into separate tasks for finer-grained monitoring.
- Add alerts for failed pipeline runs.
- Extend TARGET publication calendars to additional years.
- Add monitoring for long-running pipeline executions.

## Author

Your Name

## License

Add your preferred license before publishing the repository.
