"""Resilience + observability scaffolding: circuit breaker, retry, structured logs."""
from __future__ import annotations

import json
import logging
import random
import time
import uuid
from functools import wraps
from typing import Callable

import pybreaker
from tenacity import (
    Retrying, retry_if_exception_type, stop_after_attempt,
    wait_exponential_jitter,
)

from src.time_utils import now_ist_iso

log = logging.getLogger("capstone.resilience")


def traced(coro_name: str):
    """Decorator: emit a structured log line per call with a trace_id."""
    def deco(fn: Callable):
        @wraps(fn)
        def w(*args, **kwargs):
            trace_id = kwargs.pop("trace_id", uuid.uuid4().hex[:12])
            t0 = time.perf_counter()
            log.info(json.dumps({"event": "start", "fn": coro_name,
                                 "trace_id": trace_id,
                                 "timestamp": now_ist_iso()}))
            try:
                res = fn(*args, **kwargs)
                log.info(json.dumps({"event": "ok", "fn": coro_name,
                                     "trace_id": trace_id,
                                     "timestamp": now_ist_iso(),
                                     "duration_ms": int((time.perf_counter() - t0) * 1000)}))
                return res
            except Exception as exc:
                log.error(json.dumps({"event": "err", "fn": coro_name,
                                      "trace_id": trace_id,
                                      "timestamp": now_ist_iso(),
                                      "msg": str(exc)}))
                raise
        return w
    return deco


# Circuit breaker for downstream services
db_breaker = pybreaker.CircuitBreaker(fail_max=5, reset_timeout=30)


def with_breaker(fn: Callable):
    return db_breaker(fn)


def retry_with_backoff(fn: Callable, *, attempts: int = 5):
    """Retry w/ exponential backoff and jitter. Demonstrates 'retries + exp backoff'."""
    for attempt in Retrying(
        stop=stop_after_attempt(attempts),
        wait=wait_exponential_jitter(initial=0.1, max=2.0),
        retry=retry_if_exception_type(Exception),
        reraise=True,
    ):
        with attempt:
            return fn()


def jitter_ms(base: float, spread: float = 0.2) -> float:
    """Random jitter around base, +/- spread."""
    if base < 0:
        raise ValueError("base must be non-negative")
    if spread < 0:
        raise ValueError("spread must be non-negative")
    return base * (1.0 + random.uniform(-spread, spread))
