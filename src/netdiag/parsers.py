"""Parsers puros da saída textual de ferramentas de rede (formato iputils/BusyBox)."""

from __future__ import annotations

import re

from netdiag.metrics import jitter
from netdiag.models import Hop, PingStats

_SUMMARY_RE = re.compile(
    r"(?P<tx>\d+) packets transmitted, (?P<rx>\d+)(?: packets)? received,"
    r"(?:.*?,)? (?P<loss>[\d.]+)% packet loss"
)
_RTT_RE = re.compile(
    r"(?:rtt|round-trip) min/avg/max(?:/[a-z]+)? = "
    r"(?P<min>[\d.]+)/(?P<avg>[\d.]+)/(?P<max>[\d.]+)"
)

# linha de resposta individual: iputils (icmp_seq=) e BusyBox (seq=)
_REPLY_RE = re.compile(r"^\d+ bytes from .*?seq=\d+ .*?\btime=(?P<time>[\d.]+) ms", re.MULTILINE)


class PingParseError(ValueError):
    """A saída do ping não contém as estatísticas esperadas."""


def parse_ping_output(output: str) -> PingStats:
    """Extrai transmitidos/recebidos/perda, RTT min/avg/max e jitter da saída do ``ping``.

    O jitter é calculado a partir das linhas de resposta individuais (``time=X ms``);
    min/avg/max vêm da linha de resumo, que tem mais precisão.

    Levanta :class:`PingParseError` se a linha de resumo não existir (ex.: erro de
    permissão), permitindo ao chamador decidir por um fallback.
    """
    summary = _SUMMARY_RE.search(output)
    if summary is None:
        raise PingParseError(f"estatísticas do ping não encontradas: {_first_line(output)}")

    rtt = _RTT_RE.search(output)
    return PingStats(
        transmitted=int(summary["tx"]),
        received=int(summary["rx"]),
        loss_percent=float(summary["loss"]),
        rtt_min_ms=float(rtt["min"]) if rtt else None,
        rtt_avg_ms=float(rtt["avg"]) if rtt else None,
        rtt_max_ms=float(rtt["max"]) if rtt else None,
        jitter_ms=jitter([float(m["time"]) for m in _REPLY_RE.finditer(output)]),
    )


class RouteParseError(ValueError):
    """A saída do tracepath/traceroute não contém nenhum salto."""


_TRACEPATH_HOP_RE = re.compile(
    r"^\s*(?P<ttl>\d+):\s+(?:(?P<noreply>no reply)|(?P<addr>\S+)\s+(?P<rtt>[\d.]+)ms)"
)
_TRACEROUTE_HEADER_RE = re.compile(r"^traceroute to \S+ \((?P<dest>[^)]+)\)")
_TRACEROUTE_HOP_RE = re.compile(
    r"^\s*(?P<ttl>\d+)\s+(?:(?P<star>\*)|(?P<addr>\S+)\s+(?P<rtt>[\d.]+) ms)"
)


def parse_tracepath_output(output: str) -> tuple[list[Hop], bool]:
    """Converte a saída de ``tracepath -n`` em (saltos, destino_alcançado).

    Linhas ``N?:`` (``[LOCALHOST]``/pmtu) são ignoradas e só a primeira linha de cada TTL
    é mantida (o tracepath costuma repetir o TTL 1).
    """
    hops: dict[int, Hop] = {}
    reached = False
    for line in output.splitlines():
        match = _TRACEPATH_HOP_RE.match(line)
        if match is None:
            continue
        ttl = int(match["ttl"])
        if line.rstrip().endswith("reached"):
            reached = True
        if ttl in hops:
            continue
        if match["noreply"]:
            hops[ttl] = Hop(ttl)
        else:
            hops[ttl] = Hop(ttl, match["addr"], float(match["rtt"]))
    if not hops:
        raise RouteParseError(_first_line(output))
    return [hops[ttl] for ttl in sorted(hops)], reached


def parse_traceroute_output(output: str) -> tuple[list[Hop], bool]:
    """Converte a saída de ``traceroute -n -q 1`` em (saltos, destino_alcançado)."""
    destination: str | None = None
    hops: list[Hop] = []
    for line in output.splitlines():
        header = _TRACEROUTE_HEADER_RE.match(line)
        if header is not None:
            destination = header["dest"]
            continue
        match = _TRACEROUTE_HOP_RE.match(line)
        if match is None:
            continue
        ttl = int(match["ttl"])
        if match["star"]:
            hops.append(Hop(ttl))
        else:
            hops.append(Hop(ttl, match["addr"], float(match["rtt"])))
    if not hops:
        raise RouteParseError(_first_line(output))
    reached = destination is not None and hops[-1].address == destination
    return hops, reached


def _first_line(output: str) -> str:
    stripped = output.strip()
    return stripped.splitlines()[0] if stripped else "saída vazia"
