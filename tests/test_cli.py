"""Testes da CLI com um diagnose falso (sem rede)."""

import json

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
