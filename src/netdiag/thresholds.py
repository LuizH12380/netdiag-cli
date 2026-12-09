"""Avaliação pura de limiares de alerta sobre um relatório (ver ADR 0003)."""

from __future__ import annotations

from netdiag.models import Alert, Report, Thresholds


def evaluate_thresholds(report: Report, thresholds: Thresholds) -> tuple[Alert, ...]:
    """Devolve um :class:`Alert` por métrica com ``valor > limite``.

    Alvo com falha (DNS ou perda total) não gera alertas: a falha já é sinalizada pelo
    status geral. Métricas indisponíveis (p.ex. jitter com menos de 2 respostas) são
    ignoradas.
    """
    stats = report.ping.stats
    if not report.ok or stats is None:
        return ()
    checks = (
        ("loss", stats.loss_percent, thresholds.max_loss_percent),
        ("jitter", stats.jitter_ms, thresholds.max_jitter_ms),
        ("latency", stats.rtt_avg_ms, thresholds.max_latency_ms),
    )
    return tuple(
        Alert(metric, value, limit)
        for metric, value, limit in checks
        if value is not None and limit is not None and value > limit
    )
