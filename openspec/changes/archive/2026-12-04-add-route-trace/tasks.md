# Tasks

## 1. Parsers (TDD)

- [x] 1.1 Adicionar fixtures reais de `tracepath` (alcançado, sem resposta/too many hops, localhost) e de `traceroute`
- [x] 1.2 Escrever testes de `parse_tracepath_output` e `parse_traceroute_output` e depois implementar

## 2. Núcleo e relatório

- [x] 2.1 Escrever testes de `core.trace_route` (tracepath, fallback traceroute, nenhuma ferramenta) com dublês e depois implementar
- [x] 2.2 Escrever testes da seção de rota no relatório texto/JSON (e de que não altera `ok`) e depois implementar
- [x] 2.3 Escrever testes de `diagnose(..., route=True)` e das opções `--route`/`--max-hops` da CLI e depois implementar

## 3. Entrega

- [x] 3.1 Atualizar README (uso de `--route`, roadmap) e verificar manualmente `uv run netdiag check example.com --route`
