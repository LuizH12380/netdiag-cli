"""Agregação pura de amostras de RTT em métricas."""

from __future__ import annotations

from collections.abc import Sequence
from itertools import pairwise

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
