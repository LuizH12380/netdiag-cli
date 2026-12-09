"""Agregação pura de amostras de RTT em métricas."""

from __future__ import annotations

from collections.abc import Sequence
from itertools import pairwise

from netdiag.models import Alert, PingStats, Report, WatchSummary


def aggregate(samples: Sequence[float | None]) -> PingStats:
    """Agrega RTTs em milissegundos; ``None`` representa uma sonda perdida."""
    transmitted = len(samples)
    rtts = [s for s in samples if s is not None]
    received = len(rtts)
    loss = 100.0 if transmitted == 0 else (transmitted - received) * 100.0 / transmitted
    if not rtts:
        return PingStats(transmitted, 0, 100.0)
    return PingStats(
        transmitted=transmitted,
        received=received,
        loss_percent=loss,
        rtt_min_ms=min(rtts),
        rtt_avg_ms=sum(rtts) / received,
        rtt_max_ms=max(rtts),
        jitter_ms=jitter(rtts),
    )


def jitter(rtts: Sequence[float]) -> float | None:
    """Jitter em ms: média das diferenças absolutas entre RTTs consecutivos.

    Versão simplificada do RFC 3550 (sem o filtro exponencial de 1/16), detalhada no
    ADR 0002; arredondado a 3 casas. ``rtts`` deve conter só respostas recebidas, na ordem
    de chegada; com menos de duas amostras não há variação e o resultado é ``None``.
    """
    if len(rtts) < 2:
        return None
    diffs = [abs(current - previous) for previous, current in pairwise(rtts)]
    # 3 casas, a mesma precisão do ping; evita ruído de ponto flutuante no JSON
    return round(sum(diffs) / len(diffs), 3)


def summarize_rounds(
    reports: Sequence[Report], alerts: Sequence[Sequence[Alert] | None] = ()
) -> WatchSummary:
    """Agrega os relatórios das rodadas do watch (decisões no ADR 0003).

    - perda: sobre os pacotes somados de todas as rodadas com estatísticas;
    - RTT: min dos mínimos, max dos máximos, média ponderada pelo nº de respostas;
    - jitter: média e máximo dos jitters disponíveis por rodada.

    ``alerts`` traz os alertas de cada rodada (``None`` sem limiares) e só é usado para
    contar as rodadas com alerta.
    """
    stats = [r.ping.stats for r in reports if r.ping.stats is not None]
    transmitted = sum(s.transmitted for s in stats)
    received = sum(s.received for s in stats)
    answered = [s for s in stats if s.received > 0 and s.rtt_avg_ms is not None]
    mins = [s.rtt_min_ms for s in answered if s.rtt_min_ms is not None]
    maxes = [s.rtt_max_ms for s in answered if s.rtt_max_ms is not None]
    jitters = [s.jitter_ms for s in stats if s.jitter_ms is not None]
    weighted = sum(s.rtt_avg_ms * s.received for s in answered if s.rtt_avg_ms is not None)
    weight = sum(s.received for s in answered)
    return WatchSummary(
        rounds=len(reports),
        failed_rounds=sum(not r.ok for r in reports),
        alert_rounds=sum(bool(a) for a in alerts),
        transmitted=transmitted,
        received=received,
        loss_percent=(
            round((transmitted - received) * 100.0 / transmitted, 4) if transmitted else None
        ),
        rtt_min_ms=min(mins) if mins else None,
        rtt_avg_ms=round(weighted / weight, 3) if weight else None,
        rtt_max_ms=max(maxes) if maxes else None,
        jitter_avg_ms=round(sum(jitters) / len(jitters), 3) if jitters else None,
        jitter_max_ms=max(jitters) if jitters else None,
    )
