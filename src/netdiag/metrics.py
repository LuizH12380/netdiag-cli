"""Agregação pura de amostras de RTT em métricas."""

from __future__ import annotations

from collections.abc import Sequence

from netdiag.models import PingStats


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
    )
