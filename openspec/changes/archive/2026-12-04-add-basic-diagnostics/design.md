# Design

## Context

Ver proposal.md (Why). Stack e arquitetura decididas no ADR 0001
(`docs/adr/0001-escolha-de-stack.md`): Python ≥ 3.12, uv, argparse, pytest, ruff.

## Goals / Non-Goals

**Goals:**
- Fatia vertical funcional: `netdiag check example.com` com DNS + ping + relatório + código de saída.
- 100% da lógica de decisão testável sem rede (parsers, agregação, relatório, orquestração).
- API `netdiag.core` estável para reuso por um servidor MCP.

**Non-Goals:**
- Rota (fica para a change seguinte).
- ICMP via socket raw (exige privilégios).

## Decisions

- **Módulos puros vs. adaptadores.** `parsers`, `metrics` e `report` não fazem I/O.
  `adapters` concentra `subprocess.run`, `socket.getaddrinfo`, `socket.create_connection`
  e `shutil.which`. `core` orquestra e recebe os adaptadores como parâmetros com padrão
  (injeção de dependência), então os testes passam dublês sem `monkeypatch`.
- **Modelos como `dataclass(frozen=True)`** (`DnsResult`, `PingResult`, `Report`) com
  `to_dict()` para serialização JSON estável (chaves em inglês, `snake_case`, unidades no nome:
  `rtt_avg_ms`, `loss_percent`).
- **Saída do ping:** executado com `LANG=C`/`LC_ALL=C` e argumentos `-c <n> -W <timeout>`.
  O parser lê a linha de resumo (`N packets transmitted, M received, ... X% packet loss`) e
  a linha `rtt|round-trip min/avg/max/mdev = a/b/c/d ms`. Sem linha de resumo = saída inválida.
- **Fallback TCP:** usado quando o método é `auto` e (a) não existe `ping` no `PATH` ou
  (b) a saída do `ping` não é parseável (ex.: `Operation not permitted`). Faz `count`
  conexões TCP na porta `--port` (padrão 443), medindo o tempo de cada handshake; falhas
  contam como perda. A agregação (`metrics.aggregate`) é a mesma para ambos os métodos.
  100% de perda via ICMP **não** dispara o fallback: é um resultado legítimo.
- **Falha do alvo:** DNS sem endereços **ou** perda de 100% ⇒ `Report.ok = False` ⇒
  código de saída `1`. Erros de uso (argparse) ⇒ código `2`.
- **Se o DNS falhar**, o ping não é executado (registrado como `skipped`).

## Risks / Trade-offs

- [Formato do ping varia entre implementações] → fixtures do iputils (Linux); parser
  tolerante a `rtt`/`round-trip` e perda decimal; outros formatos ficam no roadmap.
- [Fallback TCP mede handshake, não ICMP] → o relatório mostra `method: tcp` e a porta.
- [`ping` com `-W` muito curto em redes lentas] → timeout configurável por `--timeout`.
