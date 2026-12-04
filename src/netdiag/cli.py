"""Interface de linha de comando: ``netdiag check <alvo>``."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Sequence
from typing import TextIO

from netdiag import __version__, core
from netdiag.models import Report
from netdiag.report import render_json, render_text

EXIT_OK = 0
EXIT_TARGET_FAILED = 1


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
    return parser


def main(
    argv: Sequence[str] | None = None,
    *,
    diagnose: Callable[..., Report] = core.diagnose,
    stdout: TextIO | None = None,
) -> int:
    """Ponto de entrada. Devolve o código de saída (0 = alvo OK, 1 = falha, 2 = uso)."""
    args = build_parser().parse_args(argv)
    out = stdout or sys.stdout

    report = diagnose(
        args.target,
        count=args.count,
        timeout=args.timeout,
        method=args.method,
        port=args.port,
        route=args.route,
        max_hops=args.max_hops,
    )
    render = render_json if args.format == "json" else render_text
    out.write(render(report))
    return EXIT_OK if report.ok else EXIT_TARGET_FAILED


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
