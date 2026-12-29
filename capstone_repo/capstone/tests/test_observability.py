from __future__ import annotations

import pybreaker
import pytest

from src.ops.observability import jitter_ms


def test_circuit_breaker_transitions_closed_open_half_open_closed():
    breaker = pybreaker.CircuitBreaker(fail_max=2, reset_timeout=0)

    def fail():
        raise RuntimeError("downstream unavailable")

    assert breaker.current_state == "closed"
    with pytest.raises(RuntimeError, match="downstream unavailable"):
        breaker.call(fail)
    assert breaker.current_state == "closed"

    with pytest.raises(pybreaker.CircuitBreakerError):
        breaker.call(fail)
    assert breaker.current_state == "open"

    def recover():
        assert breaker.current_state == "half-open"
        return "ok"

    assert breaker.call(recover) == "ok"
    assert breaker.current_state == "closed"


@pytest.mark.parametrize(
    ("base", "spread"),
    [(-1, 0.2), (100, -0.1)],
)
def test_jitter_ms_rejects_negative_inputs(base, spread):
    with pytest.raises(ValueError):
        jitter_ms(base, spread)
