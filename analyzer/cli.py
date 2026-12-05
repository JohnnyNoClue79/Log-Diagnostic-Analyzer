import argparse
import json
from pathlib import Path
from analyzer.database import DiagnosticDatabase
from analyzer.parser import parse_lines


def run_diagnostic(log_file: Path, db_path: str = ":memory:") -> dict:
    with log_file.open("r", encoding="utf-8") as f:
        entries, skipped = parse_lines(f)

    db = DiagnosticDatabase(db_path=db_path)
    try:
        ingested = db.ingest_entries(entries)
        summary = db.get_service_health_summary()
        top_errors = db.get_top_error_codes()
    finally:
        db.close()

    return {
        "source_file": str(log_file),
        "records_ingested": ingested,
        "malformed_lines_skipped": skipped,
        "service_health": summary,
        "top_error_codes": top_errors,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Parse system/application logs into SQLite and generate diagnostic fault reports."
    )
    parser.add_argument("logfile", type=Path, help="Path to input .log file")
    parser.add_argument(
        "--db",
        default=":memory:",
        help="Optional SQLite file path to persist parsed events (defaults to in-memory)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output diagnostic report as formatted JSON",
    )
    args = parser.parse_args()

    report = run_diagnostic(args.logfile, db_path=args.db)

    if args.json:
        print(json.dumps(report, indent=2))
        return

    print(f"=== Diagnostic Report: {report['source_file']} ===")
    print(
        f"Ingested: {report['records_ingested']} | Skipped Malformed: {report['malformed_lines_skipped']}\n"
    )
    print("Service Health Summary:")
    for row in report["service_health"]:
        print(
            f"  - {row['service_name']:<18} Total: {row['total_events']:<4} "
            f"Errors: {row['error_count']:<4} Error Rate: {row['error_rate_pct']}%"
        )

    print("\nTop Recurring Error Codes:")
    for err in report["top_error_codes"]:
        print(
            f"  - {err['error_code']:<12} ({err['service_name']}) -> "
            f"{err['occurrences']}x (Last seen: {err['last_seen']})"
        )


if __name__ == "__main__":
    main()
