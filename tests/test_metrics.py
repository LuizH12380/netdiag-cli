import pytest

from netdiag.metrics import aggregate


def test_aggregate_all_successful_samples():
    stats = aggregate([10.0, 20.0, 30.0])

    assert stats.transmitted == 3
    assert stats.received == 3
    assert stats.loss_percent == 0.0
    assert stats.rtt_min_ms == 10.0
    assert stats.rtt_avg_ms == 20.0
    assert stats.rtt_max_ms == 30.0


def test_aggregate_counts_none_as_lost():
    stats = aggregate([10.0, None, 20.0])

    assert stats.transmitted == 3
    assert stats.received == 2
    assert stats.loss_percent == pytest.approx(33.333, abs=1e-3)
    assert stats.rtt_avg_ms == 15.0


def test_aggregate_all_lost():
    stats = aggregate([None, None])

    assert stats.received == 0
    assert stats.loss_percent == 100.0
    assert stats.rtt_min_ms is None
    assert stats.rtt_avg_ms is None
    assert stats.rtt_max_ms is None


def test_aggregate_empty_is_total_loss():
    stats = aggregate([])

    assert stats.transmitted == 0
    assert stats.loss_percent == 100.0
