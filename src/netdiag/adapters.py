"""Adaptadores finos que tocam o sistema operacional.

Esta é a única camada com I/O (processos e sockets). Tudo aqui é pequeno de propósito:
a lógica de decisão vive no núcleo puro e é testada com dublês.
"""

from __future__ import annotations

import os
import socket
import subprocess
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class CommandResult:
    returncode: int
    stdout: str
    stderr: str


# Assinaturas das dependências injetáveis em netdiag.core
Resolver = Callable[[str], Sequence[str]]
Runner = Callable[[Sequence[str], float], CommandResult]
Which = Callable[[str], str | None]
Connector = Callable[[str, int, float], float]


def run_command(args: Sequence[str], timeout: float) -> CommandResult:
    """Executa um comando com locale ``C`` (saída estável para os parsers).

    Nunca levanta exceção para falhas comuns: binário ausente ou timeout viram um
    :class:`CommandResult` com ``returncode`` diferente de zero e motivo em ``stderr``.
    """
    env = {**os.environ, "LANG": "C", "LC_ALL": "C"}
    try:
        completed = subprocess.run(
            list(args),
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
            check=False,
        )
    except FileNotFoundError as exc:
        return CommandResult(127, "", f"comando não encontrado: {exc.filename}")
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout.decode() if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        return CommandResult(124, stdout, f"timeout após {timeout:g}s")
    return CommandResult(completed.returncode, completed.stdout, completed.stderr)


def system_resolve(host: str) -> list[str]:
    """Resolve ``host`` com o resolvedor do sistema (IPv4 e IPv6, sem duplicatas)."""
    infos = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
    addresses: list[str] = []
    for _family, _type, _proto, _canon, sockaddr in infos:
        address = str(sockaddr[0])
        if address not in addresses:
            addresses.append(address)
    return addresses


def tcp_connect_time(host: str, port: int, timeout: float) -> float:
    """Mede, em ms, quanto leva para completar o handshake TCP. Levanta ``OSError`` se falhar."""
    start = time.perf_counter()
    with socket.create_connection((host, port), timeout=timeout):
        elapsed = time.perf_counter() - start
    return elapsed * 1000.0
