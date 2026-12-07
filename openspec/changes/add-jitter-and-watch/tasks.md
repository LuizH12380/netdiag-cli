# Tasks

## 1. Jitter (TDD)

- [ ] 1.1 Escrever testes de `metrics.jitter` e do jitter em `aggregate` e depois implementar
- [ ] 1.2 Escrever testes do jitter extraído pelo `parse_ping_output` (iputils, BusyBox, perda parcial, perda total) e depois implementar
- [ ] 1.3 Escrever testes do jitter no relatório texto/JSON e depois implementar

## 2. Modo watch (TDD)

- [ ] 2.1 Escrever testes de `--watch`/`--rounds` (rodadas, sleep, cabeçalhos, JSON Lines, código de saída, Ctrl+C) com dublês e depois implementar

## 3. Entrega

- [ ] 3.1 Registrar ADR 0002 (fórmula do jitter) e atualizar o índice
- [ ] 3.2 Atualizar README e verificar manualmente `uv run netdiag check 127.0.0.1 --watch 1 --rounds 2`
