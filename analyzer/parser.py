from dataclasses import dataclass
import re
from typing import Iterable, List, Optional

# Matches lines like:
# 2026-12-04 14:22:01 [ERROR] [AuthService] (ERR_401) Invalid JWT signature from 10.0.0.14
LOG_PATTERN = re.compile(
    r"^(?P<timestamp>\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2})\s+"
    r"\[(?P<level>INFO|WARN|WARNING|ERROR|CRITICAL)\]\s+"
    r"\[(?P<service>[A-Za-z0-9_.-]+)\]\s+"
    r"(?:\((?P<error_code>[A-Z0-9_]+)\)\s+)?"
    r"(?P<message>.+)$"
)


@dataclass(frozen=True)
class LogEntry:
    timestamp: str
    level: str
    service: str
    error_code: Optional[str]
    message: str


def parse_line(line: str) -> Optional[LogEntry]:
    """Parse a single structured log line into a LogEntry, or None if invalid/blank."""
    cleaned = line.strip()
    if not cleaned:
        return None

    match = LOG_PATTERN.match(cleaned)
    if not match:
        return None

    level = match.group("level")
    if level == "WARNING":
        level = "WARN"

    return LogEntry(
        timestamp=match.group("timestamp"),
        level=level,
        service=match.group("service"),
        error_code=match.group("error_code"),
        message=match.group("message").strip(),
    )


def parse_lines(lines: Iterable[str]) -> tuple[List[LogEntry], int]:
    """Parse an iterable of log lines. Returns (valid_entries, skipped_malformed_count)."""
    entries: List[LogEntry] = []
    skipped = 0

    for line in lines:
        if not line.strip():
            continue
        parsed = parse_line(line)
        if parsed is None:
            skipped += 1
        else:
            entries.append(parsed)

    return entries, skipped
