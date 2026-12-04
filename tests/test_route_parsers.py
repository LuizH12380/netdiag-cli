import pytest

from netdiag.parsers import RouteParseError, parse_tracepath_output, parse_traceroute_output


def test_tracepath_reached_keeps_one_line_per_ttl(fixture_text):
    hops, reached = parse_tracepath_output(fixture_text("tracepath_reached.txt"))

    assert reached is True
    assert [h.ttl for h in hops] == [1, 2, 3, 4, 5]
    assert hops[0].address == "192.0.2.1"
    assert hops[0].rtt_ms == pytest.approx(1.639)
    assert hops[-1].address == "192.0.2.10"


def test_tracepath_no_reply_hop_has_no_address(fixture_text):
    hops, _ = parse_tracepath_output(fixture_text("tracepath_reached.txt"))

    no_reply = hops[3]
    assert no_reply.ttl == 4
    assert no_reply.address is None
    assert no_reply.rtt_ms is None


def test_tracepath_too_many_hops_is_not_reached(fixture_text):
    hops, reached = parse_tracepath_output(fixture_text("tracepath_too_many_hops.txt"))

    assert reached is False
    assert len(hops) == 8
    assert hops[5].address == "198.51.100.2"


def test_tracepath_localhost(fixture_text):
    hops, reached = parse_tracepath_output(fixture_text("tracepath_localhost.txt"))

    assert reached is True
    assert hops[0].address == "127.0.0.1"
    assert hops[0].rtt_ms == pytest.approx(0.075)


def test_traceroute_reached_when_last_hop_is_destination(fixture_text):
    hops, reached = parse_traceroute_output(fixture_text("traceroute_reached.txt"))

    assert reached is True
    assert [h.ttl for h in hops] == [1, 2, 3, 4, 5]
    assert hops[2].address is None
    assert hops[4].rtt_ms == pytest.approx(22.105)


def test_traceroute_not_reached_with_annotations(fixture_text):
    hops, reached = parse_traceroute_output(fixture_text("traceroute_not_reached.txt"))

    assert reached is False
    assert hops[1].address == "192.0.2.1"
    assert hops[1].rtt_ms == pytest.approx(3002.112)
    assert hops[3].address is None


@pytest.mark.parametrize(
    "parser", [parse_tracepath_output, parse_traceroute_output], ids=["tracepath", "traceroute"]
)
def test_route_parsers_reject_output_without_hops(parser):
    with pytest.raises(RouteParseError):
        parser("tracepath: socket: Operation not permitted\n")
