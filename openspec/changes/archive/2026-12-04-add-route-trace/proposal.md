# Proposal

## Why

DNS e latência dizem *se* o alvo responde, mas não *onde* o caminho quebra. Para separar
"problema na rede local" de "problema no meio do caminho" é preciso ver a rota (saltos e
tempos), hoje obtida rodando `tracepath`/`traceroute` à parte e lendo a saída manualmente.

## What Changes

- Nova opção `netdiag check <alvo> --route` (e `--max-hops N`, padrão 30) que adiciona ao
  relatório a rota até o alvo usando `tracepath` ou, na falta dele, `traceroute`.
- O relatório (texto e JSON) ganha a seção `route` com a ferramenta usada, a lista de saltos
  (TTL, endereço ou "sem resposta", RTT) e se o destino foi alcançado.
- A rota é **informativa**: não altera o status geral nem o código de saída.
- Nova função pública `netdiag.core.trace_route`.

Fora de escopo: resolução reversa dos saltos, MTR contínuo, ASN/geolocalização.

## Capabilities

### New Capabilities
<!-- nenhuma -->

### Modified Capabilities
- `network-diagnostics`: adiciona o requisito de rota opcional ao diagnóstico.

## Impact

- Novos parsers (`parse_tracepath_output`, `parse_traceroute_output`) e fixtures.
- `Report` ganha o campo opcional `route` (JSON: `null` quando não solicitado).
