"""Testes dos adaptadores reais usando apenas recursos locais (sem rede externa)."""

import socket
import sys

import pytest

from netdiag.adapters import run_command, system_resolve, tcp_connect_time


def test_run_command_forces_c_locale():
    result = run_command(
        [sys.executable, "-c", "import os; print(os.environ['LC_ALL'], os.environ['LANG'])"],
        timeout=10,
    )

    assert result.returncode == 0
    assert result.stdout.strip() == "C C"


def test_run_command_missing_binary_returns_error_result():
    result = run_command(["netdiag-comando-que-nao-existe"], timeout=5)

    assert result.returncode != 0
    assert result.stderr


def test_run_command_timeout_returns_error_result():
    result = run_command([sys.executable, "-c", "import time; time.sleep(5)"], timeout=0.2)

    assert result.returncode != 0
    assert "timeout" in result.stderr.lower()


def test_system_resolve_localhost():
    addresses = system_resolve("localhost")

    assert addresses
    assert len(addresses) == len(set(addresses))


def test_tcp_connect_time_to_local_listener():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.bind(("127.0.0.1", 0))
        server.listen()
        port = server.getsockname()[1]

        elapsed = tcp_connect_time("127.0.0.1", port, 2.0)

    assert elapsed >= 0


def test_tcp_connect_time_refused_raises_oserror():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]  # porta livre, ninguém escutando

    with pytest.raises(OSError):
        tcp_connect_time("127.0.0.1", port, 1.0)
