# Proposal

## Why

Perda e RTT min/avg/max mostram *quanto* o alvo demora, mas não *quão estável* é essa
latência. Para voz, vídeo e jogos o que mais degrada a experiência é a **variação** entre
pacotes (jitter), e problemas intermitentes só aparecem quando a checagem é repetida ao
longo do tempo — hoje isso exige rodar o comando em loop no shell.

## What Changes

- O relatório (texto e JSON) ganha o **jitter** em ms, calculado a partir dos RTTs
  individuais de cada resposta (ICMP: linhas `time=` do `ping`; TCP: amostras medidas).
  JSON: nova chave `ping.jitter_ms` (`null` com menos de 2 respostas).
- Nova opção `--watch SEGUNDOS` que repete o diagnóstico a cada N segundos, com limite
  opcional `--rounds N` (sem limite, roda até Ctrl+C). Em texto, cada rodada tem um
  cabeçalho com número e horário; em JSON, a saída vira **JSON Lines** (um objeto por rodada
  com `round` e `timestamp`). O código de saída é 1 se qualquer rodada falhar.
- `PingStats` ganha o campo `jitter_ms` e `netdiag.metrics` ganha a função pura `jitter`.

Fora de escopo: jitter suavizado do RFC 3550 (filtro exponencial), histórico/gráficos,
alertas por limiar.

## Capabilities

### New Capabilities
<!-- nenhuma -->

### Modified Capabilities
- `network-diagnostics`: adiciona os requisitos de jitter e de modo watch.

## Impact

- `parsers.parse_ping_output` passa a ler as linhas de resposta individuais.
- `models.PingStats.to_dict` ganha `jitter_ms` (adição compatível no JSON).
- `cli` ganha `--watch`/`--rounds`; `main` recebe `sleep` e `now` injetáveis para testes.
