"""Teste opcional contra a rede real. Fora do CI: rode com `uv run pytest -m network`."""

import pytest

from netdiag import core

pytestmark = pytest.mark.network


def test_diagnose_example_com_real_network():
    report = core.diagnose("example.com", count=2, method="tcp")

    assert report.dns.ok
    assert report.ping.method == "tcp"
