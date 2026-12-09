"""Testes da avaliação de limiares de alerta (função pura)."""

import pytest

from netdiag.models import Alert, DnsResult, PingResult, PingStats, Report, Thresholds
from netdiag.thresholds import evaluate_thresholds


def report_with(stats, *, dns_ok=True):
    dns = DnsResult("example.com", ("192.0.2.10",) if dns_ok else (), None if dns_ok else "x")
    ping = PingResult("icmp", stats) if dns_ok else PingResult(None, skipped=True)
    return Report("example.com", dns, ping)


# 4 enviados, 3 recebidos (25% de perda), avg 40 ms, jitter 12 ms
DEGRADED = PingStats(4, 3, 25.0, 30.0, 40.0, 55.0, 12.0)


def test_no_thresholds_means_no_alerts():
    assert Thresholds().enabled is False
    assert evaluate_thresholds(report_with(DEGRADED), Thresholds()) == ()


def test_loss_above_threshold_raises_alert():
    alerts = evaluate_thresholds(report_with(DEGRADED), Thresholds(max_loss_percent=10))

    assert alerts == (Alert("loss", 25.0, 10.0),)


def test_jitter_and_latency_above_threshold():
    alerts = evaluate_thresholds(
        report_with(DEGRADED), Thresholds(max_jitter_ms=5, max_latency_ms=35)
    )

    assert alerts == (Alert("jitter", 12.0, 5.0), Alert("latency", 40.0, 35.0))


def test_values_equal_to_limit_do_not_alert():
    thresholds = Thresholds(max_loss_percent=25, max_jitter_ms=12, max_latency_ms=40)

    assert evaluate_thresholds(report_with(DEGRADED), thresholds) == ()


def test_unavailable_jitter_does_not_alert():
    one_reply = PingStats(4, 1, 75.0, 20.0, 20.0, 20.0, None)

    alerts = evaluate_thresholds(report_with(one_reply), Thresholds(max_jitter_ms=1))

    assert alerts == ()


@pytest.mark.parametrize(
    "report",
    [
        report_with(PingStats(4, 0, 100.0)),
        report_with(None, dns_ok=False),
    ],
)
def test_failed_target_raises_no_alerts(report):
    thresholds = Thresholds(max_loss_percent=10, max_jitter_ms=1, max_latency_ms=1)

    assert evaluate_thresholds(report, thresholds) == ()


def test_alert_to_dict():
    assert Alert("loss", 25.0, 10.0).to_dict() == {"metric": "loss", "value": 25.0, "limit": 10.0}
