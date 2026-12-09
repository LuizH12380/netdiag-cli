"""Testes da orquestração em netdiag.core usando dublês (sem rede)."""

import socket

import pytest

from netdiag import core
from netdiag.adapters import CommandResult


class FakeRunner:
    """Dublê do executor de comandos: devolve uma saída fixa e grava as chamadas."""

    def __init__(self, stdout="", stderr="", returncode=0):
        self.result = CommandResult(returncode, stdout, stderr)
        self.calls = []

    def __call__(self, args, timeout):
        self.calls.append((list(args), timeout))
        return self.result


class FakeConnector:
    """Dublê do conector TCP: cada item é um RTT em ms ou uma exceção."""

    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.calls = []

    def __call__(self, host, port, timeout):
        self.calls.append((host, port, timeout))
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def has_ping(_name):
    return "/usr/bin/ping"


def no_ping(_name):
    return None


def failing_runner(args, timeout):
    raise AssertionError("o ping não deveria ser executado")


def failing_connector(host, port, timeout):
    raise AssertionError("o fallback TCP não deveria ser usado")


# --- resolve_dns ---------------------------------------------------------------


def test_resolve_dns_returns_addresses():
    result = core.resolve_dns("example.com", resolver=lambda host: ["192.0.2.10", "2001:db8::10"])

    assert result.ok
    assert result.addresses == ("192.0.2.10", "2001:db8::10")
    assert result.error is None


def test_resolve_dns_reports_resolver_error():
    def resolver(host):
        raise socket.gaierror(-2, "Name or service not known")

    result = core.resolve_dns("nao-existe.invalid", resolver=resolver)

    assert not result.ok
    assert "Name or service not known" in result.error


def test_resolve_dns_empty_answer_is_failure():
    result = core.resolve_dns("example.com", resolver=lambda host: [])

    assert not result.ok
    assert result.error


@pytest.mark.parametrize("literal", ["192.0.2.10", "2001:db8::1"])
def test_resolve_dns_ip_literal_skips_resolver(literal):
    def resolver(host):
        raise AssertionError("não deveria consultar o DNS")

    result = core.resolve_dns(literal, resolver=resolver)

    assert result.addresses == (literal,)


# --- ping ----------------------------------------------------------------------


def test_ping_uses_system_ping_and_parses_output(fixture_text):
    runner = FakeRunner(fixture_text("ping_ok.txt"))

    result = core.ping(
        "192.0.2.10", count=4, timeout=2, runner=runner, which=has_ping, connector=failing_connector
    )

    assert result.method == "icmp"
    assert result.ok
    assert result.stats.rtt_avg_ms == pytest.approx(23.379)
    args, _ = runner.calls[0]
    assert args[0] == "ping"
    assert "-c" in args and args[args.index("-c") + 1] == "4"
    assert args[-1] == "192.0.2.10"


def test_ping_total_loss_does_not_trigger_fallback(fixture_text):
    runner = FakeRunner(fixture_text("ping_total_loss.txt"), returncode=1)

    result = core.ping("192.0.2.1", runner=runner, which=has_ping, connector=failing_connector)

    assert result.method == "icmp"
    assert not result.ok
    assert result.stats.loss_percent == 100.0


def test_ping_falls_back_to_tcp_when_ping_missing():
    connector = FakeConnector([10.0, 20.0, 30.0, 40.0])

    result = core.ping(
        "192.0.2.10", count=4, port=443, runner=failing_runner, which=no_ping, connector=connector
    )

    assert result.method == "tcp"
    assert result.port == 443
    assert result.stats.received == 4
    assert result.stats.rtt_avg_ms == 25.0
    assert connector.calls[0][:2] == ("192.0.2.10", 443)


def test_ping_falls_back_to_tcp_when_output_is_unparseable(fixture_text):
    runner = FakeRunner(stderr=fixture_text("ping_permission_denied.txt"), returncode=2)
    connector = FakeConnector([5.0, 7.0])

    result = core.ping("192.0.2.10", count=2, runner=runner, which=has_ping, connector=connector)

    assert result.method == "tcp"
    assert result.stats.rtt_avg_ms == 6.0


def test_tcp_failures_count_as_loss():
    connector = FakeConnector([12.0, ConnectionRefusedError("refused"), TimeoutError("timeout")])

    result = core.ping("192.0.2.10", count=3, method="tcp", connector=connector)

    assert result.stats.received == 1
    assert result.stats.loss_percent == pytest.approx(66.667, abs=1e-3)
    assert result.ok


def test_tcp_total_failure_reports_last_error():
    connector = FakeConnector([ConnectionRefusedError("refused")] * 2)

    result = core.ping("192.0.2.10", count=2, method="tcp", connector=connector)

    assert not result.ok
    assert "refused" in result.error


def test_icmp_method_does_not_fall_back(fixture_text):
    runner = FakeRunner(stderr=fixture_text("ping_permission_denied.txt"), returncode=2)

    result = core.ping(
        "192.0.2.10", method="icmp", runner=runner, which=has_ping, connector=failing_connector
    )

    assert result.method == "icmp"
    assert not result.ok
    assert "Operation not permitted" in result.error


def test_icmp_method_without_ping_binary_is_error():
    result = core.ping("192.0.2.10", method="icmp", which=no_ping, connector=failing_connector)

    assert not result.ok
    assert "ping" in result.error


def test_ping_rejects_unknown_method():
    with pytest.raises(ValueError):
        core.ping("192.0.2.10", method="udp")


# --- diagnose ------------------------------------------------------------------


def test_diagnose_healthy_target(fixture_text):
    runner = FakeRunner(fixture_text("ping_ok.txt"))

    report = core.diagnose(
        "example.com",
        resolver=lambda host: ["192.0.2.10"],
        runner=runner,
        which=has_ping,
        connector=failing_connector,
    )

    assert report.ok
    assert report.dns.addresses == ("192.0.2.10",)
    assert report.ping.stats.loss_percent == 0.0
    # pinga o primeiro endereço resolvido (evita uma segunda resolução)
    assert runner.calls[0][0][-1] == "192.0.2.10"


def test_diagnose_skips_ping_when_dns_fails():
    def resolver(host):
        raise socket.gaierror(-2, "Name or service not known")

    report = core.diagnose(
        "nao-existe.invalid",
        resolver=resolver,
        runner=failing_runner,
        which=has_ping,
        connector=failing_connector,
    )

    assert not report.ok
    assert report.ping.skipped


def test_public_api_exports():
    for name in ("resolve_dns", "ping", "build_report", "diagnose"):
        assert callable(getattr(core, name))


def test_tcp_ping_reports_jitter_from_samples():
    connector = FakeConnector([10.0, 14.0, 12.0])

    result = core.ping("192.0.2.10", count=3, method="tcp", connector=connector)

    assert result.stats.jitter_ms == pytest.approx(3.0)


def test_icmp_ping_reports_jitter_from_reply_lines(fixture_text):
    runner = FakeRunner(stdout=fixture_text("ping_ok.txt"))

    result = core.ping("192.0.2.10", runner=runner, which=lambda name: "/usr/bin/ping")

    assert result.method == "icmp"
    assert result.stats.jitter_ms == pytest.approx(2.1)


def test_core_exposes_thresholds_and_watch_summary_api():
    from netdiag import core

    for name in ("Alert", "Thresholds", "WatchSummary", "evaluate_thresholds", "summarize_rounds"):
        assert name in core.__all__
        assert hasattr(core, name)

    report = core.diagnose(
        "192.0.2.10",
        which=lambda name: None,
        connector=lambda host, port, timeout: 12.5,
        count=2,
    )
    assert core.evaluate_thresholds(report, core.Thresholds(max_latency_ms=10)) == (
        core.Alert("latency", 12.5, 10),
    )
    assert core.summarize_rounds([report, report]).transmitted == 4
