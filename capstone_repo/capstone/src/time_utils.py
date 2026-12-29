from __future__ import annotations

import logging
from datetime import datetime
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def now_ist_iso() -> str:
    return datetime.now(IST).isoformat()


def format_ist_timestamp(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp, IST).isoformat(timespec="milliseconds")


class ISTFormatter(logging.Formatter):
    def formatTime(self, record: logging.LogRecord, datefmt: str | None = None):
        return format_ist_timestamp(record.created)


def configure_ist_logging(level: str) -> None:
    log_format = "%(asctime)s %(levelname)s %(name)s %(message)s"
    logging.basicConfig(level=level, format=log_format)
    formatter = ISTFormatter(log_format)
    for handler in logging.getLogger().handlers:
        handler.setFormatter(formatter)
