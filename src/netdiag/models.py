"""Modelos de dados imutáveis compartilhados pelo núcleo (sem I/O)."""

from __future__ import annotations

from dataclasses import dataclass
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
    jitter_ms: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "transmitted": self.transmitted,
            "received": self.received,
            "loss_percent": self.loss_percent,
            "rtt_min_ms": self.rtt_min_ms,
            "rtt_avg_ms": self.rtt_avg_ms,
            "rtt_max_ms": self.rtt_max_ms,
            "jitter_ms": self.jitter_ms,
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
    "jitter_ms",
)


@dataclass(frozen=True)
class Hop:
    """Um salto da rota. ``address``/``rtt_ms`` são ``None`` quando o salto não respondeu."""

    ttl: int
    address: str | None = None
    rtt_ms: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"ttl": self.ttl, "address": self.address, "rtt_ms": self.rtt_ms}


@dataclass(frozen=True)
class RouteResult:
    """Rota até o alvo. ``tool`` é ``"tracepath"``, ``"traceroute"`` ou ``None``."""

    tool: str | None
    hops: tuple[Hop, ...] = ()
    reached: bool = False
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "tool": self.tool,
            "reached": self.reached,
            "error": self.error,
            "hops": [hop.to_dict() for hop in self.hops],
        }


@dataclass(frozen=True)
class Report:
    """Relatório completo de diagnóstico de um alvo."""

    target: str
    dns: DnsResult
    ping: PingResult
    route: RouteResult | None = None

    @property
    def ok(self) -> bool:
        # a rota é informativa e não participa do status geral (ver spec)
        return self.dns.ok and self.ping.ok

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "target": self.target,
            "ok": self.ok,
            "dns": self.dns.to_dict(),
            "ping": self.ping.to_dict(),
            "route": self.route.to_dict() if self.route else None,
        }
        return data


@dataclass(frozen=True)
class Thresholds:
    """Limiares de alerta; ``None`` desliga o limiar correspondente."""

    max_loss_percent: float | None = None
    max_jitter_ms: float | None = None
    max_latency_ms: float | None = None

    @property
    def enabled(self) -> bool:
        return any(
            limit is not None
            for limit in (self.max_loss_percent, self.max_jitter_ms, self.max_latency_ms)
        )


@dataclass(frozen=True)
class Alert:
    """Métrica acima do limiar. ``metric`` é ``"loss"``, ``"jitter"`` ou ``"latency"``."""

    metric: str
    value: float
    limit: float

    def to_dict(self) -> dict[str, Any]:
        return {"metric": self.metric, "value": self.value, "limit": self.limit}


@dataclass(frozen=True)
class WatchSummary:
    """Resumo agregado de todas as rodadas do modo watch (ver ADR 0003)."""

    rounds: int
    failed_rounds: int
    alert_rounds: int
    transmitted: int
    received: int
    loss_percent: float | None = None
    rtt_min_ms: float | None = None
    rtt_avg_ms: float | None = None
    rtt_max_ms: float | None = None
    jitter_avg_ms: float | None = None
    jitter_max_ms: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "rounds": self.rounds,
            "failed_rounds": self.failed_rounds,
            "alert_rounds": self.alert_rounds,
            "transmitted": self.transmitted,
            "received": self.received,
            "loss_percent": self.loss_percent,
            "rtt_min_ms": self.rtt_min_ms,
            "rtt_avg_ms": self.rtt_avg_ms,
            "rtt_max_ms": self.rtt_max_ms,
            "jitter_avg_ms": self.jitter_avg_ms,
            "jitter_max_ms": self.jitter_max_ms,
        }
