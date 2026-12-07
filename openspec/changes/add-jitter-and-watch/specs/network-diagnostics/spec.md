# Spec Delta

## ADDED Requirements

### Requirement: Medir jitter da latência
O sistema SHALL compute the jitter, in milliseconds, as the mean of the absolute differences between consecutive round-trip times of the received replies (simplified RFC 3550), and SHALL include it in the text and JSON reports (key `jitter_ms`). When fewer than two replies are received the jitter MUST be reported as unavailable (`null` in JSON).

#### Scenario: Jitter com todas as respostas
- **WHEN** o `ping` recebe respostas com RTT 22.1, 25.3, 23.9 e 22.2 ms
- **THEN** o relatório mostra jitter de 2.100 ms (média de 3.2, 1.4 e 1.7)

#### Scenario: Pacote perdido no meio
- **WHEN** o `ping` recebe respostas com RTT 31.4 e 35.0 ms e perde o pacote entre elas
- **THEN** o jitter é calculado só entre as respostas recebidas e vale 3.6 ms

#### Scenario: Menos de duas respostas
- **WHEN** o `ping` recebe zero ou uma resposta
- **THEN** o relatório mostra o jitter como indisponível e o JSON traz `jitter_ms` igual a `null`

#### Scenario: Jitter no fallback TCP
- **WHEN** a latência é medida por TCP connect com amostras 10, 14 e 12 ms
- **THEN** o relatório mostra jitter de 3.0 ms

### Requirement: Modo watch com repetição periódica
O sistema SHALL repeat the full diagnosis every `--watch` seconds when that option is given, stopping after `--rounds` rounds when provided or when interrupted by the user, and MUST NOT wait after the last round. In JSON format each round SHALL be printed as one JSON object per line (JSON Lines) including the keys `round` and `timestamp`. The exit code MUST be non-zero if any executed round failed.

#### Scenario: Número limitado de rodadas
- **WHEN** o usuário executa `netdiag check example.com --watch 5 --rounds 3`
- **THEN** o diagnóstico é executado 3 vezes, com espera de 5 s entre as rodadas e nenhuma espera depois da última
- **THEN** cada rodada no texto começa com um cabeçalho com o número da rodada e o horário

#### Scenario: Watch em JSON Lines
- **WHEN** o usuário executa `netdiag check example.com --watch 5 --rounds 2 --format json`
- **THEN** a saída tem 2 linhas, cada uma um JSON válido com `round`, `timestamp`, `target`, `ok`, `dns` e `ping`

#### Scenario: Uma rodada falha
- **WHEN** uma das rodadas do watch tem perda de 100% e as outras estão OK
- **THEN** o comando termina com código 1

#### Scenario: Interrompido pelo usuário
- **WHEN** o usuário pressiona Ctrl+C durante o watch sem `--rounds`
- **THEN** o laço termina sem traceback e o código de saída reflete as rodadas concluídas

#### Scenario: Sem watch
- **WHEN** o usuário executa `netdiag check example.com` sem `--watch`
- **THEN** o diagnóstico roda uma única vez, sem cabeçalho de rodada, e o JSON mantém o formato de documento único
