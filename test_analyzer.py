from pathlib import Path
from analyzer.cli import run_diagnostic
from analyzer.database import DiagnosticDatabase
from analyzer.parser import parse_line, parse_lines


def test_parse_valid_error_line_with_code():
    line = "2026-12-04 08:01:15 [ERROR] [AuthApi] (ERR_401) Token validation failed"
    entry = parse_line(line)
    assert entry is not None
    assert entry.timestamp == "2026-12-04 08:01:15"
    assert entry.level == "ERROR"
    assert entry.service == "AuthApi"
    assert entry.error_code == "ERR_401"
    assert entry.message == "Token validation failed"


def test_parse_normalizes_warning_and_handles_missing_error_code():
    line = "2026-12-04 08:02:44 [WARNING] [Worker] High memory utilization detected"
    entry = parse_line(line)
    assert entry is not None
    assert entry.level == "WARN"
    assert entry.error_code is None


def test_parse_lines_skips_malformed_and_blank_lines():
    raw_lines = [
        "",
        "   ",
        "2026-12-04 08:00:01 [INFO] [AuthApi] Startup complete",
        "UNSTRUCTURED_CORRUPT_LOG_LINE",
    ]
    entries, skipped = parse_lines(raw_lines)
    assert len(entries) == 1
    assert skipped == 1


def test_database_aggregation_and_error_rate_calculation():
    raw_lines = [
        "2026-12-04 08:00:01 [INFO] [AuthApi] OK",
        "2026-12-04 08:01:01 [ERROR] [AuthApi] (ERR_401) Unauthorized",
        "2026-12-04 08:02:01 [CRITICAL] [AuthApi] (ERR_500) Signing key missing",
        "2026-12-04 08:03:01 [INFO] [Worker] Healthy",
    ]
    entries, _ = parse_lines(raw_lines)
    db = DiagnosticDatabase(":memory:")
    db.ingest_entries(entries)

    summary = db.get_service_health_summary()
    assert len(summary) == 2

    auth_stats = summary[0]
    assert auth_stats["service_name"] == "AuthApi"
    assert auth_stats["total_events"] == 3
    assert auth_stats["error_count"] == 2
    assert auth_stats["error_rate_pct"] == 66.67

    top_errors = db.get_top_error_codes()
    assert len(top_errors) == 2
    db.close()


def test_end_to_end_cli_report(tmp_path: Path):
    log_file = tmp_path / "sample.log"
    log_file.write_text(
        "2026-12-04 09:00:00 [ERROR] [Billing] (DB_LOCK) Deadlock detected\n"
        "2026-12-04 09:01:00 [ERROR] [Billing] (DB_LOCK) Deadlock detected\n"
        "BAD_ENTRY\n",
        encoding="utf-8",
    )

    report = run_diagnostic(log_file)
    assert report["records_ingested"] == 2
    assert report["malformed_lines_skipped"] == 1
    assert report["top_error_codes"][0]["error_code"] == "DB_LOCK"
    assert report["top_error_codes"][0]["occurrences"] == 2
