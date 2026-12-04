"""Parsers puros da saída textual de ferramentas de rede (formato iputils/BusyBox)."""

from __future__ import annotations

import re

from netdiag.models import PingStats

_SUMMARY_RE = re.compile(
    r"(?P<tx>\d+) packets transmitted, (?P<rx>\d+)(?: packets)? received,"
    r"(?:.*?,)? (?P<loss>[\d.]+)% packet loss"
)
_RTT_RE = re.compile(
    r"(?:rtt|round-trip) min/avg/max(?:/[a-z]+)? = "
    r"(?P<min>[\d.]+)/(?P<avg>[\d.]+)/(?P<max>[\d.]+)"
)


class PingParseError(ValueError):
    """A saída do ping não contém as estatísticas esperadas."""


def parse_ping_output(output: str) -> PingStats:
    """Extrai transmitidos/recebidos/perda e RTT min/avg/max da saída do ``ping``.

    Levanta :class:`PingParseError` se a linha de resumo não existir (ex.: erro de
    permissão), permitindo ao chamador decidir por um fallback.
    """
    summary = _SUMMARY_RE.search(output)
    if summary is None:
        first_line = output.strip().splitlines()[0] if output.strip() else "saída vazia"
        raise PingParseError(f"estatísticas do ping não encontradas: {first_line}")

    rtt = _RTT_RE.search(output)
    return PingStats(
        transmitted=int(summary["tx"]),
        received=int(summary["rx"]),
        loss_percent=float(summary["loss"]),
        rtt_min_ms=float(rtt["min"]) if rtt else None,
        rtt_avg_ms=float(rtt["avg"]) if rtt else None,
        rtt_max_ms=float(rtt["max"]) if rtt else None,
    )
