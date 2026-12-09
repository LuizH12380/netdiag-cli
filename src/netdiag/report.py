"""Montagem e formatação do relatório (funções puras)."""

from __future__ import annotations

import json
from collections.abc import Sequence
from typing import Any

from netdiag.models import Alert, DnsResult, PingResult, Report, RouteResult, WatchSummary


def build_report(
    target: str, dns: DnsResult, ping: PingResult, route: RouteResult | None = None
) -> Report:
    """Combina os resultados individuais num :class:`Report`."""
    return Report(target=target, dns=dns, ping=ping, route=route)


def _status(ok: bool) -> str:
    return "OK" if ok else "FALHA"


def _ms(value: float) -> str:
    return f"{value:.3f} ms"


def render_text(report: Report, alerts: Sequence[Alert] | None = None) -> str:
    """Formata o relatório para leitura humana.

    ``alerts`` é ``None`` quando nenhum limiar foi configurado (sem seção de alertas);
    uma sequência, mesmo vazia, acrescenta a seção ``Alertas:``.
    """
    status = "ALERTA" if report.ok and alerts else _status(report.ok)
    lines = [f"netdiag check: {report.target}", f"Status geral: {status}", ""]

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

    if alerts is not None:
        lines.extend(_alert_lines(alerts))

    if report.route is not None:
        lines.extend(_route_lines(report.route))

    return "\n".join(lines) + "\n"


def report_dict(report: Report, alerts: Sequence[Alert] | None = None) -> dict[str, Any]:
    """Dicionário do relatório; com ``alerts`` (mesmo vazio) ganha a chave ``alerts``."""
    data = report.to_dict()
    if alerts is not None:
        data["alerts"] = [alert.to_dict() for alert in alerts]
    return data


def render_json(report: Report, alerts: Sequence[Alert] | None = None) -> str:
    """Serializa o relatório como um único documento JSON."""
    return json.dumps(report_dict(report, alerts), ensure_ascii=False, indent=2) + "\n"


def _alert_lines(alerts: Sequence[Alert]) -> list[str]:
    if not alerts:
        return ["Alertas: nenhum"]
    lines = [f"Alertas: {len(alerts)}"]
    for alert in alerts:
        lines.append(f"  {_describe_alert(alert)}")
    return lines


def _describe_alert(alert: Alert) -> str:
    if alert.metric == "loss":
        return f"perda {alert.value:.1f}% > limite {alert.limit:.1f}%"
    label = {"jitter": "jitter", "latency": "latência média"}.get(alert.metric, alert.metric)
    return f"{label} {_ms(alert.value)} > limite {_ms(alert.limit)}"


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


def render_summary_text(summary: WatchSummary) -> str:
    """Bloco de resumo impresso ao final do modo watch."""
    plural = "rodada" if summary.rounds == 1 else "rodadas"
    lines = [
        f"=== resumo · {summary.rounds} {plural} ===",
        f"rodadas: {summary.rounds} ({summary.failed_rounds} com falha, "
        f"{summary.alert_rounds} com alerta)",
    ]
    if summary.transmitted and summary.loss_percent is not None:
        lines.append(
            f"pacotes: {summary.transmitted} enviados, {summary.received} recebidos, "
            f"perda {summary.loss_percent:.1f}%"
        )
    else:
        lines.append("pacotes: nenhuma sonda enviada")
    if (
        summary.rtt_min_ms is not None
        and summary.rtt_avg_ms is not None
        and summary.rtt_max_ms is not None
    ):
        lines.append(
            f"rtt: min {_ms(summary.rtt_min_ms)} / avg {_ms(summary.rtt_avg_ms)} / "
            f"max {_ms(summary.rtt_max_ms)}"
        )
    else:
        lines.append("rtt: sem respostas")
    if summary.jitter_avg_ms is not None and summary.jitter_max_ms is not None:
        lines.append(
            f"jitter: médio {_ms(summary.jitter_avg_ms)} / máx {_ms(summary.jitter_max_ms)}"
        )
    else:
        lines.append("jitter: indisponível")
    return "\n".join(lines) + "\n"


def render_summary_json(summary: WatchSummary) -> str:
    """Linha JSON Lines final do watch, com a única chave ``summary``."""
    return json.dumps({"summary": summary.to_dict()}, ensure_ascii=False) + "\n"
