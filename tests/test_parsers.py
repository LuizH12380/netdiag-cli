import pytest

from netdiag.parsers import PingParseError, parse_ping_output


def test_parse_ping_all_replies(fixture_text):
    stats = parse_ping_output(fixture_text("ping_ok.txt"))

    assert stats.transmitted == 4
    assert stats.received == 4
    assert stats.loss_percent == 0.0
    assert stats.rtt_min_ms == pytest.approx(22.143)
    assert stats.rtt_avg_ms == pytest.approx(23.379)
    assert stats.rtt_max_ms == pytest.approx(25.287)


def test_parse_ping_localhost_sub_millisecond(fixture_text):
    stats = parse_ping_output(fixture_text("ping_localhost.txt"))

    assert (stats.transmitted, stats.received) == (3, 3)
    assert stats.rtt_min_ms == pytest.approx(0.031)
    assert stats.rtt_max_ms == pytest.approx(0.059)


def test_parse_ping_partial_loss_with_decimal_percentage(fixture_text):
    stats = parse_ping_output(fixture_text("ping_partial_loss.txt"))

    assert stats.transmitted == 3
    assert stats.received == 2
    assert stats.loss_percent == pytest.approx(33.3333)
    assert stats.rtt_avg_ms == pytest.approx(33.201)


def test_parse_ping_total_loss_has_no_rtt(fixture_text):
    stats = parse_ping_output(fixture_text("ping_total_loss.txt"))

    assert stats.received == 0
    assert stats.loss_percent == 100.0
    assert stats.rtt_min_ms is None
    assert stats.rtt_avg_ms is None
    assert stats.rtt_max_ms is None


def test_parse_ping_with_errors_field(fixture_text):
    stats = parse_ping_output(fixture_text("ping_unreachable.txt"))

    assert (stats.transmitted, stats.received) == (3, 0)
    assert stats.loss_percent == 100.0


def test_parse_ping_busybox_round_trip_format(fixture_text):
    stats = parse_ping_output(fixture_text("ping_busybox.txt"))

    assert (stats.transmitted, stats.received) == (2, 2)
    assert stats.rtt_min_ms == pytest.approx(12.345)
    assert stats.rtt_max_ms == pytest.approx(14.010)


@pytest.mark.parametrize("name", ["ping_permission_denied.txt"])
def test_parse_ping_without_statistics_raises(fixture_text, name):
    with pytest.raises(PingParseError):
        parse_ping_output(fixture_text(name))


def test_parse_ping_empty_output_raises():
    with pytest.raises(PingParseError):
        parse_ping_output("")


def test_parse_ping_jitter_from_individual_replies(fixture_text):
    stats = parse_ping_output(fixture_text("ping_ok.txt"))

    # RTTs 22.1, 25.3, 23.9, 22.2 -> média de 3.2, 1.4 e 1.7
    assert stats.jitter_ms == pytest.approx(2.1)


def test_parse_ping_jitter_skips_lost_packet(fixture_text):
    stats = parse_ping_output(fixture_text("ping_partial_loss.txt"))

    assert stats.jitter_ms == pytest.approx(3.6)


def test_parse_ping_jitter_busybox_format(fixture_text):
    stats = parse_ping_output(fixture_text("ping_busybox.txt"))

    assert stats.jitter_ms == pytest.approx(1.665)


@pytest.mark.parametrize("name", ["ping_total_loss.txt", "ping_unreachable.txt"])
def test_parse_ping_jitter_unavailable_without_replies(fixture_text, name):
    assert parse_ping_output(fixture_text(name)).jitter_ms is None
