"""Testes da CLI com um diagnose falso (sem rede)."""

import io
import json
from datetime import UTC, datetime, timedelta

import pytest

from netdiag.cli import main
from netdiag.models import DnsResult, PingResult, PingStats, Report


def make_report(target="example.com", received=4):
    loss = 100.0 * (4 - received) / 4
    rtts = (22.143, 23.379, 25.287) if received else (None, None, None)
    return Report(
        target,
        DnsResult(target, ("192.0.2.10",)),
        PingResult("icmp", PingStats(4, received, loss, *rtts)),
    )


class FakeDiagnose:
    def __init__(self, report):
        self.report = report
        self.calls = []

    def __call__(self, target, **kwargs):
        self.calls.append((target, kwargs))
        return self.report


def test_check_prints_text_report_and_exits_zero(capsys):
    fake = FakeDiagnose(make_report())

    code = main(["check", "example.com"], diagnose=fake)

    out = capsys.readouterr().out
    assert code == 0
    assert "example.com" in out
    assert "avg 23.379 ms" in out


def test_check_json_format(capsys):
    code = main(["check", "example.com", "--format", "json"], diagnose=FakeDiagnose(make_report()))

    data = json.loads(capsys.readouterr().out)
    assert code == 0
    assert data["target"] == "example.com"
    assert data["ok"] is True


def test_check_exits_one_on_total_loss(capsys):
    code = main(["check", "example.com"], diagnose=FakeDiagnose(make_report(received=0)))

    assert code == 1
    assert "FALHA" in capsys.readouterr().out


def test_check_exits_one_when_dns_fails():
    report = Report(
        "nao-existe.invalid",
        DnsResult("nao-existe.invalid", error="Name or service not known"),
        PingResult(None, skipped=True),
    )
    assert main(["check", "nao-existe.invalid"], diagnose=FakeDiagnose(report)) == 1


def test_check_forwards_options_to_diagnose():
    fake = FakeDiagnose(make_report())

    main(
        [
            "check",
            "example.com",
            "--count",
            "2",
            "--timeout",
            "1.5",
            "--method",
            "tcp",
            "--port",
            "80",
        ],
        diagnose=fake,
    )

    target, kwargs = fake.calls[0]
    assert target == "example.com"
    assert kwargs == {
        "count": 2,
        "timeout": 1.5,
        "method": "tcp",
        "port": 80,
        "route": False,
        "max_hops": 30,
    }


def test_defaults_forwarded_to_diagnose():
    fake = FakeDiagnose(make_report())

    main(["check", "example.com"], diagnose=fake)

    assert fake.calls[0][1] == {
        "count": 4,
        "timeout": 2.0,
        "method": "auto",
        "port": 443,
        "route": False,
        "max_hops": 30,
    }


@pytest.mark.parametrize(
    "argv",
    [
        [],
        ["check"],
        ["check", "example.com", "--count", "0"],
        ["check", "example.com", "--port", "70000"],
        ["check", "example.com", "--format", "xml"],
        ["check", "example.com", "--timeout", "-1"],
    ],
)
def test_usage_errors_exit_two(argv):
    with pytest.raises(SystemExit) as exc:
        main(argv, diagnose=FakeDiagnose(make_report()))
    assert exc.value.code == 2


# --- modo watch -------------------------------------------------------------------------

T0 = datetime(2026, 12, 7, 14, 0, 0, tzinfo=UTC)


class FakeClock:
    """Relógio e sleep falsos: o sleep avança o relógio em vez de esperar."""

    def __init__(self, interrupt_after_sleeps=None):
        self.current = T0
        self.sleeps = []
        self.interrupt_after_sleeps = interrupt_after_sleeps

    def now(self):
        return self.current

    def sleep(self, seconds):
        if self.interrupt_after_sleeps is not None and (
            len(self.sleeps) >= self.interrupt_after_sleeps
        ):
            raise KeyboardInterrupt
        self.sleeps.append(seconds)
        self.current += timedelta(seconds=seconds)


class SequenceDiagnose(FakeDiagnose):
    """Devolve um relatório diferente a cada chamada (o último se repete)."""

    def __init__(self, reports):
        super().__init__(reports[0])
        self.reports = list(reports)

    def __call__(self, target, **kwargs):
        self.calls.append((target, kwargs))
        return self.reports[min(len(self.calls), len(self.reports)) - 1]


def run_watch(argv, diagnose, clock):
    out = io.StringIO()
    code = main(argv, diagnose=diagnose, stdout=out, sleep=clock.sleep, now=clock.now)
    return code, out.getvalue()


def test_watch_runs_limited_rounds_and_does_not_sleep_after_last():
    fake, clock = FakeDiagnose(make_report()), FakeClock()

    code, _ = run_watch(["check", "example.com", "--watch", "5", "--rounds", "3"], fake, clock)

    assert code == 0
    assert len(fake.calls) == 3
    assert clock.sleeps == [5.0, 5.0]


def test_watch_text_has_header_per_round_with_number_and_time():
    clock = FakeClock()

    _, text = run_watch(
        ["check", "example.com", "--watch", "5", "--rounds", "2"],
        FakeDiagnose(make_report()),
        clock,
    )

    assert "=== rodada 1/2 · 2026-12-07T14:00:00+00:00 ===" in text
    assert "=== rodada 2/2 · 2026-12-07T14:00:05+00:00 ===" in text
    assert text.count("netdiag check: example.com") == 2


def test_watch_json_lines_with_round_and_timestamp():
    _, output = run_watch(
        ["check", "example.com", "--watch", "5", "--rounds", "2", "--format", "json"],
        FakeDiagnose(make_report()),
        FakeClock(),
    )

    lines = output.splitlines()
    assert len(lines) == 2
    docs = [json.loads(line) for line in lines]
    assert [d["round"] for d in docs] == [1, 2]
    assert docs[1]["timestamp"] == "2026-12-07T14:00:05+00:00"
    for doc in docs:
        assert {"target", "ok", "dns", "ping"} <= doc.keys()


def test_watch_exits_one_if_any_round_failed():
    fake = SequenceDiagnose([make_report(), make_report(received=0), make_report()])

    code, _ = run_watch(
        ["check", "example.com", "--watch", "1", "--rounds", "3"], fake, FakeClock()
    )

    assert code == 1


def test_watch_stops_cleanly_on_ctrl_c():
    fake, clock = FakeDiagnose(make_report()), FakeClock(interrupt_after_sleeps=2)

    code, text = run_watch(["check", "example.com", "--watch", "1"], fake, clock)

    assert code == 0
    assert len(fake.calls) == 3
    assert "=== rodada 3 · " in text


def test_without_watch_runs_once_without_header():
    fake, clock = FakeDiagnose(make_report()), FakeClock()

    _, text = run_watch(["check", "example.com"], fake, clock)

    assert len(fake.calls) == 1
    assert clock.sleeps == []
    assert "rodada" not in text


@pytest.mark.parametrize(
    "argv",
    [
        ["check", "example.com", "--watch", "0"],
        ["check", "example.com", "--watch", "5", "--rounds", "0"],
        ["check", "example.com", "--rounds", "2"],
    ],
)
def test_watch_usage_errors_exit_two(argv):
    with pytest.raises(SystemExit) as exc:
        main(argv, diagnose=FakeDiagnose(make_report()))
    assert exc.value.code == 2
