from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta

from src.ops.observability import traced
from src.time_utils import IST, ISTFormatter, now_ist_iso


def test_now_ist_iso_has_india_offset():
    timestamp = datetime.fromisoformat(now_ist_iso())

    assert IST.key == "Asia/Kolkata"
    assert timestamp.utcoffset() == timedelta(hours=5, minutes=30)


def test_ist_formatter_emits_iso_timestamp_with_india_offset():
    record = logging.LogRecord("test", logging.INFO, "", 1, "message", (), None)
    record.created = 0

    formatted = ISTFormatter("%(asctime)s %(message)s").format(record)

    assert formatted.startswith("1970-01-01T05:30:00.000+05:30")


def test_traced_logs_include_ist_timestamps(caplog):
    @traced("test-operation")
    def operation():
        return "ok"

    with caplog.at_level(logging.INFO, logger="capstone.resilience"):
        assert operation() == "ok"

    events = [
        json.loads(record.message)
        for record in caplog.records
        if record.name == "capstone.resilience"
    ]
    assert len(events) == 2
    assert all(
        datetime.fromisoformat(event["timestamp"]).utcoffset()
        == timedelta(hours=5, minutes=30)
        for event in events
    )
