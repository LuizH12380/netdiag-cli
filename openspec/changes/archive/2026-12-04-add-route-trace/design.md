# Design

## Context

Ver proposal.md (Why) e a arquitetura do ADR 0001 (núcleo puro + adaptadores injetáveis).

## Goals / Non-Goals

**Goals:**
- Rota opcional reaproveitando os binários do sistema, sem privilégios.
- Parsers testados com saídas reais (fixtures) e orquestração testada com dublês.

**Non-Goals:**
- Implementar traceroute próprio (UDP/ICMP raw).

## Decisions

- **Preferência por `tracepath`** (iputils, não exige root e vem na maioria das distros);
  `traceroute` é o segundo candidato. Comandos: `tracepath -n -m <max>` e
  `traceroute -n -q 1 -w <timeout> -m <max>`, ambos com `LANG=C`.
- **Modelo:** `Hop(ttl, address | None, rtt_ms | None)` e
  `RouteResult(tool, hops, reached, error)`; `Report.route` é opcional (`None` = não pedido).
- **Parser do tracepath:** ignora linhas `N?:` (`[LOCALHOST]`, pmtu), mantém apenas a
  primeira linha de cada TTL (o tracepath repete o TTL 1), `no reply` vira salto sem
  endereço e `reached` marca o destino alcançado.
- **Parser do traceroute:** salto com `*` vira sem resposta; usa o primeiro RTT da linha;
  alcançado quando o endereço do último salto é o IP do cabeçalho `traceroute to X (IP)`.
- **Rota não afeta `Report.ok`:** muitos destinos filtram os pacotes de TTL excedido e
  continuam alcançáveis; misturar os dois sinais geraria falsos negativos no código de saída.
- A rota é traçada para o primeiro endereço resolvido (mesmo alvo do ping) e é
  ignorada se o DNS falhar.

## Risks / Trade-offs

- [Rota lenta em destinos que não respondem] → `--max-hops` configurável e timeout total do
  processo proporcional ao número de saltos.
- [Formatos diferentes de traceroute (BSD/macOS)] → fora do escopo; documentado no roadmap.
