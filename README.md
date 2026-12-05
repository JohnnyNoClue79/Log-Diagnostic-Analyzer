# Log Diagnostic Analyzer (Python + SQLite + Pytest)

A lightweight command-line diagnostic utility that parses structured service and application logs, normalizes events into a relational SQLite database, and executes SQL aggregation queries to isolate recurring fault codes and per-service error rates.

## Features
- **Structured Log Parsing:** Extracts timestamps, normalized severity levels (`INFO`, `WARN`, `ERROR`, `CRITICAL`), service names, and fault codes while safely isolating malformed log lines.
- **Relational SQLite Storage:** Normalizes services and log events into indexed tables (`services`, `log_events`) with foreign-key enforcement.
- **Diagnostic SQL Reporting:** Calculates per-service failure rates (`JOIN` + `GROUP BY`) and surfaces top recurring error codes with last-seen timestamps.
- **JSON & Console Output:** Supports human-readable triage summaries or `--json` output for downstream automation pipelines.
- **Automated QA Test Suite:** Includes `pytest` unit and integration tests covering parser edge cases, database aggregations, and end-to-end CLI execution.

## Tech Stack
- **Language:** Python 3.10+ (Standard Library: `sqlite3`, `re`, `argparse`, `dataclasses`, `json`)
- **Database:** SQLite
- **Testing:** `pytest`

## Project Structure
```text
Log-Diagnostic-Analyzer/
├── analyzer/
│   ├── __init__.py
│   ├── parser.py        # Regex log parser and malformed-line handling
│   ├── database.py      # SQLite schema, ingestion, and SQL diagnostic queries
│   └── cli.py           # CLI entry point and JSON/text reporting
├── sample_data/
│   └── system_events.log
├── tests/
│   └── test_analyzer.py # Automated pytest suite
├── requirements.txt
└── README.md
```

## Quick Start

1. **Clone the repository**
   ```bash
   git clone https://github.com/JohnnyNoClue79/Log-Diagnostic-Analyzer.git
   cd Log-Diagnostic-Analyzer
   ```

2. **Run a diagnostic scan on the sample log**
   ```bash
   python -m analyzer.cli sample_data/system_events.log
   ```

3. **Export results as JSON or persist to a SQLite file**
   ```bash
   python -m analyzer.cli sample_data/system_events.log --db diagnostics.db --json
   ```

4. **Run the automated test suite**
   ```bash
   pip install -r requirements.txt
   pytest -v
   ```

## Sample Output
```text
=== Diagnostic Report: sample_data/system_events.log ===
Ingested: 7 | Skipped Malformed: 1

Service Health Summary:
  - AuthApi            Total: 3    Errors: 2    Error Rate: 66.67%
  - ServiceMonitorWorker Total: 3    Errors: 2    Error Rate: 66.67%
  - DatabasePool       Total: 1    Errors: 0    Error Rate: 0.0%

Top Recurring Error Codes:
  - ERR_401      (AuthApi) -> 2x (Last seen: 2026-12-04 08:03:10)
  - NET_504      (ServiceMonitorWorker) -> 2x (Last seen: 2026-12-04 08:07:30)
```
