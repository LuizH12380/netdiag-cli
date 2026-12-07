import pytest

from netdiag.metrics import aggregate, jitter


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


def test_jitter_is_mean_of_absolute_consecutive_differences():
    # |25.3-22.1| = 3.2, |23.9-25.3| = 1.4, |22.2-23.9| = 1.7 -> 6.3 / 3
    assert jitter([22.1, 25.3, 23.9, 22.2]) == pytest.approx(2.1)


def test_jitter_of_constant_rtts_is_zero():
    assert jitter([5.0, 5.0, 5.0]) == 0.0


@pytest.mark.parametrize("rtts", [[], [12.0]])
def test_jitter_needs_at_least_two_samples(rtts):
    assert jitter(rtts) is None


def test_aggregate_computes_jitter_ignoring_lost_probes():
    stats = aggregate([10.0, None, 14.0, 12.0])

    assert stats.jitter_ms == pytest.approx(3.0)


def test_aggregate_without_replies_has_no_jitter():
    assert aggregate([None, None]).jitter_ms is None


def test_jitter_is_rounded_to_microseconds():
    # 0.065 - 0.051 em ponto flutuante dá 0.013999999999999999
    assert jitter([0.051, 0.065]) == 0.014
