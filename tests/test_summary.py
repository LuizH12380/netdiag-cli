"""Testes do resumo agregado do modo watch (funções puras)."""

import json

from netdiag.metrics import summarize_rounds
from netdiag.models import Alert, DnsResult, PingResult, PingStats, Report, WatchSummary
from netdiag.report import render_summary_json, render_summary_text


def round_report(stats):
    return Report(
        "example.com", DnsResult("example.com", ("192.0.2.10",)), PingResult("icmp", stats)
    )


DNS_FAILED = Report(
    "example.com", DnsResult("example.com", error="falhou"), PingResult(None, skipped=True)
)


def test_loss_is_aggregated_over_packets_not_percentages():
    summary = summarize_rounds(
        [
            round_report(PingStats(4, 4, 0.0, 10.0, 20.0, 30.0, 2.0)),
            round_report(PingStats(4, 2, 50.0, 15.0, 40.0, 60.0, 6.0)),
        ]
    )

    assert summary.rounds == 2
    assert summary.failed_rounds == 0
    assert summary.transmitted == 8
    assert summary.received == 6
    assert summary.loss_percent == 25.0


def test_rtt_min_max_and_weighted_average():
    summary = summarize_rounds(
        [
            round_report(PingStats(4, 3, 25.0, 10.0, 20.0, 30.0)),
            round_report(PingStats(4, 1, 75.0, 50.0, 50.0, 50.0)),
        ]
    )

    assert summary.rtt_min_ms == 10.0
    assert summary.rtt_max_ms == 50.0
    assert summary.rtt_avg_ms == 27.5  # (3 * 20 + 1 * 50) / 4


def test_jitter_mean_and_max_ignore_unavailable_rounds():
    summary = summarize_rounds(
        [
            round_report(PingStats(4, 4, 0.0, 1, 2, 3, 2.0)),
            round_report(PingStats(4, 4, 0.0, 1, 2, 3, 6.0)),
            round_report(PingStats(4, 1, 75.0, 2, 2, 2, None)),
        ]
    )

    assert summary.jitter_avg_ms == 4.0
    assert summary.jitter_max_ms == 6.0


def test_round_without_stats_counts_as_failed_but_not_in_packets():
    summary = summarize_rounds([round_report(PingStats(4, 4, 0.0, 1, 2, 3, 1.0)), DNS_FAILED])

    assert summary.rounds == 2
    assert summary.failed_rounds == 1
    assert summary.transmitted == 4
    assert summary.loss_percent == 0.0


def test_total_loss_round_counts_packets_and_failure():
    summary = summarize_rounds(
        [round_report(PingStats(4, 4, 0.0, 1, 2, 3)), round_report(PingStats(4, 0, 100.0))]
    )

    assert summary.failed_rounds == 1
    assert summary.loss_percent == 50.0
    assert summary.rtt_avg_ms == 2.0


def test_all_rounds_without_stats_have_null_metrics():
    summary = summarize_rounds([DNS_FAILED])

    assert summary.transmitted == 0
    assert summary.loss_percent is None
    assert summary.rtt_avg_ms is None
    assert summary.jitter_avg_ms is None


def test_alert_rounds_counted_from_per_round_alerts():
    reports = [round_report(PingStats(4, 4, 0.0, 1, 2, 3))] * 3
    alerts = [(Alert("loss", 25.0, 10.0),), (), None]

    assert summarize_rounds(reports, alerts).alert_rounds == 1


def sample_summary():
    return WatchSummary(
        rounds=3,
        failed_rounds=1,
        alert_rounds=1,
        transmitted=12,
        received=10,
        loss_percent=16.6667,
        rtt_min_ms=10.0,
        rtt_avg_ms=27.5,
        rtt_max_ms=50.0,
        jitter_avg_ms=4.0,
        jitter_max_ms=6.0,
    )


def test_summary_text():
    text = render_summary_text(sample_summary())

    assert text.startswith("=== resumo · 3 rodadas ===\n")
    assert "rodadas: 3 (1 com falha, 1 com alerta)" in text
    assert "pacotes: 12 enviados, 10 recebidos, perda 16.7%" in text
    assert "rtt: min 10.000 ms / avg 27.500 ms / max 50.000 ms" in text
    assert "jitter: médio 4.000 ms / máx 6.000 ms" in text


def test_summary_text_without_data():
    text = render_summary_text(summarize_rounds([DNS_FAILED]))

    assert "=== resumo · 1 rodada ===" in text
    assert "pacotes: nenhuma sonda enviada" in text
    assert "rtt: sem respostas" in text
    assert "jitter: indisponível" in text


def test_summary_json_line_has_single_summary_key():
    line = render_summary_json(sample_summary())

    assert line.endswith("\n") and line.count("\n") == 1
    data = json.loads(line)
    assert list(data) == ["summary"]
    assert data["summary"] == {
        "rounds": 3,
        "failed_rounds": 1,
        "alert_rounds": 1,
        "transmitted": 12,
        "received": 10,
        "loss_percent": 16.6667,
        "rtt_min_ms": 10.0,
        "rtt_avg_ms": 27.5,
        "rtt_max_ms": 50.0,
        "jitter_avg_ms": 4.0,
        "jitter_max_ms": 6.0,
    }
