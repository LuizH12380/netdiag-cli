"""API pública do netdiag.

Funções de alto nível reutilizáveis como biblioteca (ex.: por um servidor MCP). As
dependências do sistema são injetadas por parâmetro, com os adaptadores reais como padrão::

    from netdiag import core

    report = core.diagnose("example.com", count=4)
    print(report.ok, report.to_dict())
"""

from __future__ import annotations

import ipaddress
import shutil

from netdiag.adapters import (
    Connector,
    Resolver,
    Runner,
    Which,
    run_command,
    system_resolve,
    tcp_connect_time,
)
from netdiag.metrics import aggregate, summarize_rounds
from netdiag.models import (
    Alert,
    DnsResult,
    Hop,
    PingResult,
    PingStats,
    Report,
    RouteResult,
    Thresholds,
    WatchSummary,
)
from netdiag.parsers import (
    PingParseError,
    RouteParseError,
    parse_ping_output,
    parse_tracepath_output,
    parse_traceroute_output,
)
from netdiag.report import build_report, render_json, render_text
from netdiag.thresholds import evaluate_thresholds

__all__ = [
    "METHODS",
    "Alert",
    "DnsResult",
    "Hop",
    "PingResult",
    "PingStats",
    "Report",
    "RouteResult",
    "Thresholds",
    "WatchSummary",
    "build_report",
    "diagnose",
    "evaluate_thresholds",
    "ping",
    "render_json",
    "render_text",
    "resolve_dns",
    "summarize_rounds",
    "trace_route",
]

METHODS = ("auto", "icmp", "tcp")


def resolve_dns(target: str, *, resolver: Resolver = system_resolve) -> DnsResult:
    """Resolve ``target`` para endereços IP. Literais IP são devolvidos sem consultar o DNS."""
    try:
        return DnsResult(target, (str(ipaddress.ip_address(target)),))
    except ValueError:
        pass
    try:
        addresses = tuple(resolver(target))
    except OSError as exc:
        return DnsResult(target, error=_describe(exc))
    if not addresses:
        return DnsResult(target, error="nenhum endereço encontrado")
    return DnsResult(target, addresses)


def ping(
    host: str,
    *,
    count: int = 4,
    timeout: float = 2.0,
    method: str = "auto",
    port: int = 443,
    runner: Runner = run_command,
    which: Which = shutil.which,
    connector: Connector = tcp_connect_time,
) -> PingResult:
    """Mede latência e perda para ``host``.

    ``method``: ``"icmp"`` usa só o ``ping`` do sistema; ``"tcp"`` usa só TCP connect em
    ``port``; ``"auto"`` tenta ICMP e cai para TCP se o ``ping`` não existir ou sua saída
    não for parseável. 100% de perda via ICMP é um resultado válido e não aciona o fallback.
    """
    if method not in METHODS:
        raise ValueError(f"método inválido: {method!r} (use um de {', '.join(METHODS)})")

    if method in ("auto", "icmp"):
        icmp = _icmp_ping(host, count=count, timeout=timeout, runner=runner, which=which)
        if icmp.stats is not None or method == "icmp":
            return icmp

    return _tcp_ping(host, count=count, timeout=timeout, port=port, connector=connector)


def trace_route(
    host: str,
    *,
    max_hops: int = 30,
    timeout: float = 2.0,
    runner: Runner = run_command,
    which: Which = shutil.which,
) -> RouteResult:
    """Traça a rota até ``host`` com ``tracepath`` (preferido) ou ``traceroute``."""
    if which("tracepath") is not None:
        tool, parser = "tracepath", parse_tracepath_output
        args = ["tracepath", "-n", "-m", str(max_hops), host]
    elif which("traceroute") is not None:
        tool, parser = "traceroute", parse_traceroute_output
        args = ["traceroute", "-n", "-q", "1", "-w", f"{timeout:g}", "-m", str(max_hops), host]
    else:
        return RouteResult(
            None, error="nenhuma ferramenta de rota encontrada (tracepath/traceroute)"
        )

    result = runner(args, max_hops * (timeout + 1.0) + 5.0)
    try:
        hops, reached = parser(result.stdout)
    except RouteParseError:
        message = (result.stderr or result.stdout).strip() or f"{tool} saiu com {result.returncode}"
        return RouteResult(tool, error=message)
    return RouteResult(tool, tuple(hops), reached)


def diagnose(
    target: str,
    *,
    count: int = 4,
    timeout: float = 2.0,
    method: str = "auto",
    port: int = 443,
    route: bool = False,
    max_hops: int = 30,
    resolver: Resolver = system_resolve,
    runner: Runner = run_command,
    which: Which = shutil.which,
    connector: Connector = tcp_connect_time,
) -> Report:
    """Executa DNS + latência (+ rota, se ``route=True``) e devolve o :class:`Report`."""
    dns = resolve_dns(target, resolver=resolver)
    route_result: RouteResult | None = None
    if not dns.ok:
        result = PingResult(None, skipped=True, error="DNS falhou; teste de latência ignorado")
    else:
        result = ping(
            dns.addresses[0],
            count=count,
            timeout=timeout,
            method=method,
            port=port,
            runner=runner,
            which=which,
            connector=connector,
        )
        if route:
            route_result = trace_route(
                dns.addresses[0], max_hops=max_hops, timeout=timeout, runner=runner, which=which
            )
    return build_report(target, dns, result, route_result)


def _icmp_ping(host: str, *, count: int, timeout: float, runner: Runner, which: Which):
    if which("ping") is None:
        return PingResult("icmp", error="comando ping não encontrado no PATH")
    args = ["ping", "-n", "-c", str(count), "-W", f"{timeout:g}", host]
    # margem: intervalo de 1s entre pacotes + timeout do último
    result = runner(args, count * 1.0 + timeout + 5.0)
    try:
        stats = parse_ping_output(result.stdout)
    except PingParseError:
        message = (result.stderr or result.stdout).strip() or f"ping saiu com {result.returncode}"
        return PingResult("icmp", error=message)
    return PingResult("icmp", stats)


def _tcp_ping(host: str, *, count: int, timeout: float, port: int, connector: Connector):
    samples: list[float | None] = []
    last_error: str | None = None
    for _ in range(count):
        try:
            samples.append(connector(host, port, timeout))
        except OSError as exc:
            samples.append(None)
            last_error = _describe(exc)
    stats = aggregate(samples)
    return PingResult("tcp", stats, port=port, error=last_error if stats.received == 0 else None)


def _describe(exc: OSError) -> str:
    return exc.strerror or str(exc) or type(exc).__name__
