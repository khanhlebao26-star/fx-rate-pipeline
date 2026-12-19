# FX Rate Pipeline

A Python data pipeline that collects daily foreign exchange reference rates from the European Central Bank (ECB) through the Frankfurter API, stores them in PostgreSQL, and generates SQL reports.

## Project Overview

This project demonstrates an end-to-end data engineering workflow, including API ingestion, data validation, database loading, historical backfill, SQL reporting, and scheduled execution.

### Features

- Fetch the latest exchange rates.
- Backfill historical exchange rates for a specified date range.
- Validate dates, currencies, and exchange rate values.
- Store exchange rates in PostgreSQL.
- Prevent duplicate records using primary keys and upserts.
- Generate SQL reports for rate changes, monthly averages, and currency conversion.
- Run the pipeline automatically using Windows Task Scheduler.
- Record execution results and errors in log files.

## Architecture

```text
Frankfurter API (ECB)
         |
         v
    Python Fetcher
         |
         v
   Data Validation
         |
         v
  PostgreSQL Loader
         |
         v
     PostgreSQL
         |
         v
     SQL Reports

Windows Task Scheduler
         |
         v
    Daily Pipeline
```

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

## Project Structure

```text
fx-rate-pipeline/
├── src/
│   ├── fetch_rates.py
│   ├── load_rates.py
│   └── run_daily.py
├── sql/
│   ├── 01_create_table.sql
│   └── 02_reports.sql
├── docs/
├── logs/
├── .env
├── .gitignore
├── compose.yaml
├── requirements.txt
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

## Limitations

- Reference rates are published according to the provider's schedule.
- Weekend and holiday observations may be unavailable.
- Monthly averages reflect the observations stored in the database.
- Daily scheduling depends on the local Windows environment.
- A missed daily run may require a historical backfill.

## Future Improvements

- Add automated unit and integration tests.
- Add retry handling for temporary API failures.
- Introduce log rotation.
- Add a dashboard for exchange rate trends.
- Add Airflow orchestration.

## Author

Your Name

## License

Add your preferred license before publishing the repository.
