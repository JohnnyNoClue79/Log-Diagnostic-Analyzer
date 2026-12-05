import sqlite3
from typing import Any, Dict, Iterable, List
from analyzer.parser import LogEntry

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS services (
    service_id INTEGER PRIMARY KEY AUTOINCREMENT,
    service_name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS log_events (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    level TEXT NOT NULL,
    service_id INTEGER NOT NULL,
    error_code TEXT,
    message TEXT NOT NULL,
    FOREIGN KEY (service_id) REFERENCES services(service_id)
);

CREATE INDEX IF NOT EXISTS idx_log_events_level ON log_events(level);
CREATE INDEX IF NOT EXISTS idx_log_events_service ON log_events(service_id);
"""


class DiagnosticDatabase:
    def __init__(self, db_path: str = ":memory:") -> None:
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON;")
        self.conn.executescript(SCHEMA_SQL)

    def ingest_entries(self, entries: Iterable[LogEntry]) -> int:
        """Insert parsed LogEntry records into normalized SQLite tables."""
        inserted = 0
        with self.conn:
            for entry in entries:
                self.conn.execute(
                    "INSERT OR IGNORE INTO services (service_name) VALUES (?);",
                    (entry.service,),
                )
                row = self.conn.execute(
                    "SELECT service_id FROM services WHERE service_name = ?;",
                    (entry.service,),
                ).fetchone()
                service_id = row["service_id"]

                self.conn.execute(
                    """
                    INSERT INTO log_events (timestamp, level, service_id, error_code, message)
                    VALUES (?, ?, ?, ?, ?);
                    """,
                    (
                        entry.timestamp,
                        entry.level,
                        service_id,
                        entry.error_code,
                        entry.message,
                    ),
                )
                inserted += 1
        return inserted

    def get_service_health_summary(self) -> List[Dict[str, Any]]:
        """Aggregate total events, errors, and error rate (%) per service via SQL JOIN."""
        query = """
        SELECT
            s.service_name,
            COUNT(e.event_id) AS total_events,
            SUM(CASE WHEN e.level IN ('ERROR', 'CRITICAL') THEN 1 ELSE 0 END) AS error_count,
            ROUND(
                100.0 * SUM(CASE WHEN e.level IN ('ERROR', 'CRITICAL') THEN 1 ELSE 0 END) / COUNT(e.event_id),
                2
            ) AS error_rate_pct
        FROM services s
        JOIN log_events e ON s.service_id = e.service_id
        GROUP BY s.service_id, s.service_name
        ORDER BY error_count DESC, s.service_name ASC;
        """
        rows = self.conn.execute(query).fetchall()
        return [dict(r) for r in rows]

    def get_top_error_codes(self, limit: int = 5) -> List[Dict[str, Any]]:
        """Return the most frequent recurring error codes across all services."""
        query = """
        SELECT
            e.error_code,
            s.service_name,
            COUNT(*) AS occurrences,
            MAX(e.timestamp) AS last_seen
        FROM log_events e
        JOIN services s ON e.service_id = s.service_id
        WHERE e.error_code IS NOT NULL
        GROUP BY e.error_code, s.service_name
        ORDER BY occurrences DESC, last_seen DESC
        LIMIT ?;
        """
        rows = self.conn.execute(query, (limit,)).fetchall()
        return [dict(r) for r in rows]

    def close(self) -> None:
        self.conn.close()
