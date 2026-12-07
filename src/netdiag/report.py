"""Montagem e formatação do relatório (funções puras)."""

from __future__ import annotations

import json

from netdiag.models import DnsResult, PingResult, Report, RouteResult


def build_report(
    target: str, dns: DnsResult, ping: PingResult, route: RouteResult | None = None
) -> Report:
    """Combina os resultados individuais num :class:`Report`."""
    return Report(target=target, dns=dns, ping=ping, route=route)


def _status(ok: bool) -> str:
    return "OK" if ok else "FALHA"


def _ms(value: float) -> str:
    return f"{value:.3f} ms"


def render_text(report: Report) -> str:
    """Formata o relatório para leitura humana."""
    lines = [f"netdiag check: {report.target}", f"Status geral: {_status(report.ok)}", ""]

    dns = report.dns
    lines.append(f"DNS: {_status(dns.ok)}")
    if dns.ok:
        lines.append(f"  endereços: {', '.join(dns.addresses)}")
    else:
        lines.append(f"  erro: {dns.error or 'nenhum endereço encontrado'}")

    ping = report.ping
    if ping.skipped:
        lines.append("Latência: IGNORADO")
        if ping.error:
            lines.append(f"  motivo: {ping.error}")
    else:
        method = f"{ping.method}:{ping.port}" if ping.port else str(ping.method)
        lines.append(f"Latência ({method}): {_status(ping.ok)}")
        if ping.stats is not None:
            s = ping.stats
            lines.append(
                f"  pacotes: {s.transmitted} enviados, {s.received} recebidos, "
                f"perda {s.loss_percent:.1f}%"
            )
            if s.rtt_min_ms is not None and s.rtt_avg_ms is not None and s.rtt_max_ms is not None:
                lines.append(
                    f"  rtt: min {_ms(s.rtt_min_ms)} / avg {_ms(s.rtt_avg_ms)} / "
                    f"max {_ms(s.rtt_max_ms)}"
                )
            else:
                lines.append("  rtt: sem respostas")
            if s.jitter_ms is not None:
                lines.append(f"  jitter: {_ms(s.jitter_ms)}")
            else:
                lines.append("  jitter: indisponível (menos de 2 respostas)")
        if ping.error:
            lines.append(f"  erro: {ping.error}")

    if report.route is not None:
        lines.extend(_route_lines(report.route))

    return "\n".join(lines) + "\n"


def render_json(report: Report) -> str:
    """Serializa o relatório como um único documento JSON."""
    return json.dumps(report.to_dict(), ensure_ascii=False, indent=2) + "\n"


def _route_lines(route: RouteResult) -> list[str]:
    lines = ["", f"Rota ({route.tool or 'indisponível'}):"]
    for hop in route.hops:
        if hop.address is None:
            lines.append(f"  {hop.ttl:>2}  sem resposta")
        else:
            rtt = _ms(hop.rtt_ms) if hop.rtt_ms is not None else "-"
            lines.append(f"  {hop.ttl:>2}  {hop.address:<39} {rtt}")
    if route.error:
        lines.append(f"  erro: {route.error}")
    elif route.reached:
        lines.append("  destino alcançado")
    else:
        lines.append("  destino não alcançado (saltos finais podem filtrar o rastreio)")
    return lines
