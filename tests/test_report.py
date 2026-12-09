import json

from netdiag.models import Alert, DnsResult, PingResult, PingStats
from netdiag.report import build_report, render_json, render_text

HEALTHY_STATS = PingStats(4, 4, 0.0, 22.143, 23.379, 25.287)


def healthy_report():
    return build_report(
        "example.com",
        DnsResult("example.com", ("192.0.2.10", "2001:db8::10")),
        PingResult("icmp", HEALTHY_STATS),
    )


def test_report_is_ok_when_dns_resolves_and_some_probe_succeeds():
    assert healthy_report().ok is True


def test_report_fails_on_total_loss():
    report = build_report(
        "example.com",
        DnsResult("example.com", ("192.0.2.10",)),
        PingResult("icmp", PingStats(3, 0, 100.0)),
    )
    assert report.ok is False


def test_report_fails_when_dns_fails():
    report = build_report(
        "nao-existe.invalid",
        DnsResult("nao-existe.invalid", error="Name or service not known"),
        PingResult(None, skipped=True, error="DNS falhou"),
    )
    assert report.ok is False


def test_text_report_contains_target_addresses_loss_and_rtts():
    text = render_text(healthy_report())

    assert "example.com" in text
    assert "192.0.2.10" in text
    assert "2001:db8::10" in text
    assert "perda 0.0%" in text
    assert "min 22.143 ms" in text
    assert "avg 23.379 ms" in text
    assert "max 25.287 ms" in text
    assert "OK" in text


def test_text_report_rounds_partial_loss_to_one_decimal():
    report = build_report(
        "example.com",
        DnsResult("example.com", ("192.0.2.10",)),
        PingResult("icmp", PingStats(3, 2, 33.3333, 31.402, 33.201, 35.0)),
    )
    assert "perda 33.3%" in render_text(report)


def test_text_report_shows_skipped_ping_and_dns_error():
    report = build_report(
        "nao-existe.invalid",
        DnsResult("nao-existe.invalid", error="Name or service not known"),
        PingResult(None, skipped=True, error="DNS falhou"),
    )
    text = render_text(report)

    assert "FALHA" in text
    assert "Name or service not known" in text
    assert "IGNORADO" in text


def test_text_report_shows_tcp_method_and_port():
    report = build_report(
        "example.com",
        DnsResult("example.com", ("192.0.2.10",)),
        PingResult("tcp", PingStats(2, 2, 0.0, 10.0, 11.0, 12.0), port=443),
    )
    assert "tcp:443" in render_text(report)


def test_text_report_total_loss_has_no_rtt_line():
    report = build_report(
        "example.com",
        DnsResult("example.com", ("192.0.2.10",)),
        PingResult("icmp", PingStats(3, 0, 100.0)),
    )
    text = render_text(report)
    assert "perda 100.0%" in text
    assert "rtt: sem respostas" in text


def test_json_report_has_expected_shape():
    data = json.loads(render_json(healthy_report()))

    assert set(data) >= {"target", "ok", "dns", "ping"}
    assert data["target"] == "example.com"
    assert data["ok"] is True
    assert data["dns"] == {
        "ok": True,
        "addresses": ["192.0.2.10", "2001:db8::10"],
        "error": None,
    }
    assert data["ping"]["method"] == "icmp"
    assert data["ping"]["loss_percent"] == 0.0
    assert data["ping"]["rtt_avg_ms"] == 23.379


def test_json_report_for_skipped_ping_keeps_all_keys():
    report = build_report(
        "nao-existe.invalid",
        DnsResult("nao-existe.invalid", error="Name or service not known"),
        PingResult(None, skipped=True, error="DNS falhou"),
    )
    data = json.loads(render_json(report))

    assert data["ok"] is False
    assert data["ping"]["skipped"] is True
    assert data["ping"]["rtt_avg_ms"] is None


def _report_with(stats):
    return build_report(
        "example.com", DnsResult("example.com", ("192.0.2.10",)), PingResult("icmp", stats)
    )


def test_text_report_shows_jitter():
    stats = PingStats(4, 4, 0.0, 22.143, 23.379, 25.287, jitter_ms=2.1)

    assert "jitter: 2.100 ms" in render_text(_report_with(stats))


def test_text_report_marks_jitter_unavailable_with_single_reply():
    stats = PingStats(4, 1, 75.0, 22.0, 22.0, 22.0)

    assert "jitter: indisponível (menos de 2 respostas)" in render_text(_report_with(stats))


def test_json_report_contains_jitter_key():
    with_jitter = json.loads(render_json(_report_with(PingStats(2, 2, 0.0, 1, 2, 3, 0.5))))
    without = json.loads(render_json(_report_with(PingStats(3, 0, 100.0))))

    assert with_jitter["ping"]["jitter_ms"] == 0.5
    assert without["ping"]["jitter_ms"] is None


def test_json_report_has_null_jitter_when_ping_skipped():
    report = build_report(
        "x.invalid", DnsResult("x.invalid", error="falhou"), PingResult(None, skipped=True)
    )
    assert json.loads(render_json(report))["ping"]["jitter_ms"] is None


# --- alertas de limiar ------------------------------------------------------------------

DEGRADED = PingStats(4, 3, 25.0, 30.0, 40.0, 55.0, 12.0)
ALERTS = (Alert("loss", 25.0, 10.0), Alert("jitter", 12.0, 5.0), Alert("latency", 40.0, 35.0))


def test_text_report_without_thresholds_has_no_alert_section():
    assert "Alertas" not in render_text(_report_with(DEGRADED))


def test_text_report_lists_alerts_and_marks_status():
    text = render_text(_report_with(DEGRADED), alerts=ALERTS)

    assert "Status geral: ALERTA" in text
    assert "Alertas: 3" in text
    assert "  perda 25.0% > limite 10.0%" in text
    assert "  jitter 12.000 ms > limite 5.000 ms" in text
    assert "  latência média 40.000 ms > limite 35.000 ms" in text


def test_text_report_with_thresholds_but_no_alerts():
    text = render_text(_report_with(DEGRADED), alerts=())

    assert "Status geral: OK" in text
    assert "Alertas: nenhum" in text


def test_json_report_alerts_key_only_with_thresholds():
    without = json.loads(render_json(_report_with(DEGRADED)))
    empty = json.loads(render_json(_report_with(DEGRADED), alerts=()))
    with_alerts = json.loads(render_json(_report_with(DEGRADED), alerts=ALERTS[:1]))

    assert "alerts" not in without
    assert empty["alerts"] == []
    assert with_alerts["alerts"] == [{"metric": "loss", "value": 25.0, "limit": 10.0}]
    assert with_alerts["ok"] is True
