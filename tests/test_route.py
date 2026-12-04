"""Rota: orquestração (core.trace_route/diagnose), relatório e CLI, sem rede."""

import json

from netdiag import core
from netdiag.adapters import CommandResult
from netdiag.cli import main
from netdiag.models import DnsResult, Hop, PingResult, PingStats, Report, RouteResult
from netdiag.report import render_json, render_text


class RecordingRunner:
    def __init__(self, outputs):
        self.outputs = outputs  # nome do binário -> stdout
        self.calls = []

    def __call__(self, args, timeout):
        self.calls.append(list(args))
        return CommandResult(0, self.outputs.get(args[0], ""), "")


def which_only(*available):
    return lambda name: f"/usr/bin/{name}" if name in available else None


def test_trace_route_prefers_tracepath(fixture_text):
    runner = RecordingRunner({"tracepath": fixture_text("tracepath_reached.txt")})

    route = core.trace_route(
        "192.0.2.10",
        max_hops=10,
        runner=runner,
        which=which_only("tracepath", "traceroute"),
    )

    assert route.tool == "tracepath"
    assert route.reached
    assert len(route.hops) == 5
    assert runner.calls[0][0] == "tracepath"
    assert "-m" in runner.calls[0] and "10" in runner.calls[0]
    assert runner.calls[0][-1] == "192.0.2.10"


def test_trace_route_falls_back_to_traceroute(fixture_text):
    runner = RecordingRunner({"traceroute": fixture_text("traceroute_reached.txt")})

    route = core.trace_route("192.0.2.10", runner=runner, which=which_only("traceroute"))

    assert route.tool == "traceroute"
    assert route.reached
    assert runner.calls[0][0] == "traceroute"


def test_trace_route_without_tools_reports_error():
    def runner(args, timeout):
        raise AssertionError("nada deveria ser executado")

    route = core.trace_route("192.0.2.10", runner=runner, which=which_only())

    assert route.tool is None
    assert route.hops == ()
    assert "tracepath" in route.error and "traceroute" in route.error


def test_trace_route_unparseable_output_is_error():
    runner = RecordingRunner({"tracepath": "tracepath: socket: Operation not permitted\n"})

    route = core.trace_route("192.0.2.10", runner=runner, which=which_only("tracepath"))

    assert route.error
    assert not route.reached


def test_diagnose_without_route_does_not_run_trace(fixture_text):
    runner = RecordingRunner({"ping": fixture_text("ping_ok.txt")})

    report = core.diagnose(
        "example.com",
        resolver=lambda host: ["192.0.2.10"],
        runner=runner,
        which=which_only("ping", "tracepath"),
    )

    assert report.route is None
    assert [c[0] for c in runner.calls] == ["ping"]


def test_diagnose_with_route_traces_first_address(fixture_text):
    runner = RecordingRunner(
        {"ping": fixture_text("ping_ok.txt"), "tracepath": fixture_text("tracepath_reached.txt")}
    )

    report = core.diagnose(
        "example.com",
        route=True,
        max_hops=5,
        resolver=lambda host: ["192.0.2.10", "2001:db8::10"],
        runner=runner,
        which=which_only("ping", "tracepath"),
    )

    assert report.route is not None and report.route.reached
    assert runner.calls[1][0] == "tracepath"
    assert runner.calls[1][-1] == "192.0.2.10"


def test_diagnose_route_skipped_when_dns_fails():
    def resolver(host):
        raise OSError("Name or service not known")

    report = core.diagnose(
        "nao-existe.invalid",
        route=True,
        resolver=resolver,
        runner=RecordingRunner({}),
        which=which_only("ping", "tracepath"),
    )

    assert report.route is None


# --- relatório -----------------------------------------------------------------

UNREACHED_ROUTE = RouteResult(
    "tracepath",
    (Hop(1, "192.0.2.1", 1.639), Hop(2, None, None), Hop(3, "198.51.100.1", 21.682)),
    reached=False,
)


def report_with_route(route):
    return Report(
        "example.com",
        DnsResult("example.com", ("192.0.2.10",)),
        PingResult("icmp", PingStats(4, 4, 0.0, 22.1, 23.4, 25.3)),
        route=route,
    )


def test_route_does_not_change_overall_status():
    assert report_with_route(UNREACHED_ROUTE).ok is True


def test_text_report_lists_hops():
    text = render_text(report_with_route(UNREACHED_ROUTE))

    assert "Rota (tracepath)" in text
    assert "192.0.2.1" in text and "1.639 ms" in text
    assert "sem resposta" in text
    assert "destino não alcançado" in text


def test_text_report_shows_route_error():
    text = render_text(report_with_route(RouteResult(None, error="sem ferramenta")))

    assert "sem ferramenta" in text


def test_json_route_section():
    data = json.loads(render_json(report_with_route(UNREACHED_ROUTE)))

    assert data["route"]["tool"] == "tracepath"
    assert data["route"]["reached"] is False
    assert data["route"]["hops"][1] == {"ttl": 2, "address": None, "rtt_ms": None}


def test_json_route_is_null_when_not_requested():
    data = json.loads(render_json(report_with_route(None)))

    assert data["route"] is None


# --- CLI -----------------------------------------------------------------------


def test_cli_route_flags_are_forwarded():
    calls = []

    def fake_diagnose(target, **kwargs):
        calls.append(kwargs)
        return report_with_route(UNREACHED_ROUTE)

    code = main(["check", "example.com", "--route", "--max-hops", "12"], diagnose=fake_diagnose)

    assert code == 0  # rota não alcançada não muda o código de saída
    assert calls[0]["route"] is True
    assert calls[0]["max_hops"] == 12


def test_cli_route_disabled_by_default():
    calls = []

    def fake_diagnose(target, **kwargs):
        calls.append(kwargs)
        return report_with_route(None)

    main(["check", "example.com"], diagnose=fake_diagnose)

    assert calls[0]["route"] is False
