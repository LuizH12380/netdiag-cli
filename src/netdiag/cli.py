"""Interface de linha de comando: ``netdiag check <alvo>``."""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections.abc import Callable, Sequence
from datetime import datetime
from typing import TextIO

from netdiag import __version__, core
from netdiag.metrics import summarize_rounds
from netdiag.models import Alert, Report, Thresholds
from netdiag.report import (
    render_json,
    render_summary_json,
    render_summary_text,
    render_text,
    report_dict,
)
from netdiag.thresholds import evaluate_thresholds

EXIT_OK = 0
EXIT_TARGET_FAILED = 1
EXIT_ALERT = 3


def _positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("deve ser >= 1")
    return number


def _positive_float(value: str) -> float:
    number = float(value)
    if number <= 0:
        raise argparse.ArgumentTypeError("deve ser > 0")
    return number


def _non_negative_float(value: str) -> float:
    number = float(value)
    if number < 0:
        raise argparse.ArgumentTypeError("deve ser >= 0")
    return number


def _percent(value: str) -> float:
    number = float(value)
    if not 0 <= number <= 100:
        raise argparse.ArgumentTypeError("deve estar entre 0 e 100")
    return number


def _port(value: str) -> int:
    number = int(value)
    if not 1 <= number <= 65535:
        raise argparse.ArgumentTypeError("deve estar entre 1 e 65535")
    return number


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="netdiag",
        description="Diagnóstico de rede: DNS, latência/perda de pacotes e rota.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True, metavar="COMANDO")

    check = sub.add_parser(
        "check", help="diagnostica um alvo (DNS + latência/perda, rota opcional)"
    )
    check.add_argument("target", help="nome ou IP do alvo (ex.: example.com)")
    check.add_argument("--format", choices=("text", "json"), default="text", help="saída")
    check.add_argument("--count", type=_positive_int, default=4, help="sondas (padrão: 4)")
    check.add_argument(
        "--timeout", type=_positive_float, default=2.0, help="timeout por sonda em s (padrão: 2)"
    )
    check.add_argument(
        "--method",
        choices=core.METHODS,
        default="auto",
        help="icmp, tcp ou auto (ICMP com fallback TCP; padrão)",
    )
    check.add_argument(
        "--port", type=_port, default=443, help="porta do fallback TCP (padrão: 443)"
    )
    check.add_argument(
        "--route", action="store_true", help="inclui a rota (tracepath/traceroute) no relatório"
    )
    check.add_argument(
        "--max-hops", type=_positive_int, default=30, help="limite de saltos da rota (padrão: 30)"
    )
    check.add_argument(
        "--watch",
        type=_positive_float,
        metavar="S",
        help="repete o diagnóstico a cada S segundos (Ctrl+C para parar)",
    )
    check.add_argument(
        "--rounds",
        type=_positive_int,
        metavar="N",
        help="com --watch, para depois de N rodadas (padrão: sem limite)",
    )
    alerts = check.add_argument_group(
        "limiares de alerta", "alvo alcançável com métrica acima do limiar termina com código 3"
    )
    alerts.add_argument(
        "--max-loss", type=_percent, metavar="PCT", help="perda máxima aceita, em %% (0-100)"
    )
    alerts.add_argument(
        "--max-jitter", type=_non_negative_float, metavar="MS", help="jitter máximo aceito, em ms"
    )
    alerts.add_argument(
        "--max-latency",
        type=_non_negative_float,
        metavar="MS",
        help="latência média (RTT avg) máxima aceita, em ms",
    )
    return parser


def _exit_code(report: Report, alerts: Sequence[Alert] | None) -> int:
    if not report.ok:
        return EXIT_TARGET_FAILED
    return EXIT_ALERT if alerts else EXIT_OK


def _local_now() -> datetime:
    return datetime.now().astimezone()


def main(
    argv: Sequence[str] | None = None,
    *,
    diagnose: Callable[..., Report] = core.diagnose,
    stdout: TextIO | None = None,
    sleep: Callable[[float], None] = time.sleep,
    now: Callable[[], datetime] = _local_now,
) -> int:
    """Ponto de entrada. Devolve o código de saída (0 OK, 1 falha, 2 uso, 3 alerta).

    ``sleep`` e ``now`` são injetáveis para testar o modo ``--watch`` sem esperar.
    """
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.rounds is not None and args.watch is None:
        parser.error("--rounds exige --watch")
    out = stdout or sys.stdout
    thresholds = Thresholds(args.max_loss, args.max_jitter, args.max_latency)

    def alerts_for(report: Report) -> tuple[Alert, ...] | None:
        return evaluate_thresholds(report, thresholds) if thresholds.enabled else None

    def run_once() -> Report:
        return diagnose(
            args.target,
            count=args.count,
            timeout=args.timeout,
            method=args.method,
            port=args.port,
            route=args.route,
            max_hops=args.max_hops,
        )

    if args.watch is None:
        report = run_once()
        alerts = alerts_for(report)
        render = render_json if args.format == "json" else render_text
        out.write(render(report, alerts))
        return _exit_code(report, alerts)

    return _watch(args, run_once, alerts_for, out, sleep, now)


def _watch(
    args: argparse.Namespace,
    run_once: Callable[[], Report],
    alerts_for: Callable[[Report], tuple[Alert, ...] | None],
    out: TextIO,
    sleep: Callable[[float], None],
    now: Callable[[], datetime],
) -> int:
    """Repete o diagnóstico e imprime o resumo no fim (também após Ctrl+C).

    O código de saída é o pior entre as rodadas concluídas (1 > 3 > 0).
    """
    codes: list[int] = []
    reports: list[Report] = []
    round_alerts: list[tuple[Alert, ...] | None] = []
    current = 0
    try:
        while args.rounds is None or current < args.rounds:
            current += 1
            timestamp = now().isoformat(timespec="seconds")
            report = run_once()
            alerts = alerts_for(report)
            codes.append(_exit_code(report, alerts))
            reports.append(report)
            round_alerts.append(alerts)
            if args.format == "json":
                line = {"round": current, "timestamp": timestamp, **report_dict(report, alerts)}
                out.write(json.dumps(line, ensure_ascii=False) + "\n")
            else:
                total = f"/{args.rounds}" if args.rounds is not None else ""
                prefix = "\n" if current > 1 else ""
                out.write(f"{prefix}=== rodada {current}{total} · {timestamp} ===\n")
                out.write(render_text(report, alerts))
            out.flush()
            if args.rounds is None or current < args.rounds:
                sleep(args.watch)
    except KeyboardInterrupt:
        pass
    if reports:
        summary = summarize_rounds(reports, round_alerts)
        if args.format == "json":
            out.write(render_summary_json(summary))
        else:
            out.write("\n" + render_summary_text(summary))
        out.flush()
    return _worst(codes)


def _worst(codes: Sequence[int]) -> int:
    if EXIT_TARGET_FAILED in codes:
        return EXIT_TARGET_FAILED
    return EXIT_ALERT if EXIT_ALERT in codes else EXIT_OK


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
