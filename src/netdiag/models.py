"""Modelos de dados imutáveis compartilhados pelo núcleo (sem I/O)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class PingStats:
    """Métricas agregadas de uma sequência de sondas (ICMP ou TCP)."""

    transmitted: int
    received: int
    loss_percent: float
    rtt_min_ms: float | None = None
    rtt_avg_ms: float | None = None
    rtt_max_ms: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "transmitted": self.transmitted,
            "received": self.received,
            "loss_percent": self.loss_percent,
            "rtt_min_ms": self.rtt_min_ms,
            "rtt_avg_ms": self.rtt_avg_ms,
            "rtt_max_ms": self.rtt_max_ms,
        }


@dataclass(frozen=True)
class DnsResult:
    """Resultado da resolução de nome do alvo."""

    target: str
    addresses: tuple[str, ...] = ()
    error: str | None = None

    @property
    def ok(self) -> bool:
        return bool(self.addresses) and self.error is None

    def to_dict(self) -> dict[str, Any]:
        return {"ok": self.ok, "addresses": list(self.addresses), "error": self.error}


@dataclass(frozen=True)
class PingResult:
    """Resultado do teste de latência/perda.

    ``method`` é ``"icmp"`` (ping do sistema), ``"tcp"`` (fallback por TCP connect)
    ou ``None`` quando o teste foi ignorado.
    """

    method: str | None
    stats: PingStats | None = None
    port: int | None = None
    error: str | None = None
    skipped: bool = False

    @property
    def ok(self) -> bool:
        return self.stats is not None and self.stats.received > 0

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "ok": self.ok,
            "skipped": self.skipped,
            "method": self.method,
            "port": self.port,
            "error": self.error,
        }
        stats = self.stats.to_dict() if self.stats else dict.fromkeys(_STATS_KEYS)
        data.update(stats)
        return data


_STATS_KEYS = (
    "transmitted",
    "received",
    "loss_percent",
    "rtt_min_ms",
    "rtt_avg_ms",
    "rtt_max_ms",
)


@dataclass(frozen=True)
class Report:
    """Relatório completo de diagnóstico de um alvo."""

    target: str
    dns: DnsResult
    ping: PingResult
    extras: dict[str, Any] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return self.dns.ok and self.ping.ok

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "target": self.target,
            "ok": self.ok,
            "dns": self.dns.to_dict(),
            "ping": self.ping.to_dict(),
        }
        data.update(self.extras)
        return data
