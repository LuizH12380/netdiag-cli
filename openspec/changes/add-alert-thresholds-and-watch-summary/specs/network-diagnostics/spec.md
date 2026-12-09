# Spec Delta

## ADDED Requirements

### Requirement: Limiares de alerta
O sistema SHALL accept the optional thresholds `--max-loss` (percent, 0 to 100), `--max-jitter` (ms) and `--max-latency` (average RTT in ms) and SHALL raise an alert for each metric whose value is greater than its threshold. Alerts SHALL be listed in the text report and, in JSON, in the key `alerts` as objects with `metric`, `value` and `limit`. A metric that is unavailable MUST NOT raise an alert. When no threshold is given the report MUST keep its previous format.

#### Scenario: Perda acima do limiar
- **WHEN** o usuário executa `netdiag check example.com --max-loss 10` e a perda é de 25%
- **THEN** o relatório lista o alerta de perda com valor 25.0 e limite 10.0

#### Scenario: Métricas dentro dos limiares
- **WHEN** o usuário executa `netdiag check example.com --max-loss 10 --max-jitter 5 --max-latency 100` e perda, jitter e latência média ficam abaixo dos limites
- **THEN** o texto mostra a seção de alertas sem alertas e o JSON traz `alerts` como lista vazia

#### Scenario: Jitter indisponível
- **WHEN** o usuário informa `--max-jitter 5` e só uma resposta é recebida
- **THEN** nenhum alerta de jitter é gerado

#### Scenario: Sem limiares
- **WHEN** o usuário executa `netdiag check example.com --format json` sem limiares
- **THEN** o JSON não contém a chave `alerts`

#### Scenario: Limiar inválido
- **WHEN** o usuário executa `netdiag check example.com --max-loss 150`
- **THEN** o comando termina com código 2

### Requirement: Código de saída para alertas
O sistema MUST exit with status code 3 when the target is reachable (overall status OK) but at least one threshold alert was raised. A failure (DNS failure or 100% loss) MUST take precedence and keep exit code 1. In watch mode the exit code MUST be 1 if any round failed, otherwise 3 if any round raised an alert, otherwise 0.

#### Scenario: Alvo alcançável com alerta
- **WHEN** o alvo responde e o jitter de 12 ms excede `--max-jitter 5`
- **THEN** o comando termina com código 3

#### Scenario: Falha tem precedência
- **WHEN** a perda é de 100% e o usuário informou `--max-loss 10`
- **THEN** o comando termina com código 1

#### Scenario: Watch com alerta em uma rodada
- **WHEN** no watch uma rodada excede um limiar e nenhuma rodada falha
- **THEN** o comando termina com código 3

### Requirement: Resumo agregado do watch
O sistema SHALL print, at the end of watch mode (after the last round or after an interruption with at least one completed round), a summary with the counts of rounds, failed rounds and rounds with alerts, total probes, packet loss aggregated over all probes, overall RTT min/avg/max (avg weighted by replies) and the mean and maximum per-round jitter. Text output SHALL use a `=== resumo` header; JSON output SHALL be a last line with the single key `summary`.

#### Scenario: Perda agregada por pacotes
- **WHEN** o watch roda 2 rodadas, uma com 4 de 4 respostas e outra com 2 de 4
- **THEN** o resumo mostra 8 enviados, 6 recebidos e perda agregada de 25.0%

#### Scenario: Jitter médio e máximo
- **WHEN** as rodadas têm jitter de 2.0 ms, 6.0 ms e indisponível
- **THEN** o resumo mostra jitter médio de 4.0 ms e máximo de 6.0 ms

#### Scenario: Resumo em JSON Lines
- **WHEN** o usuário executa `netdiag check example.com --watch 5 --rounds 2 --format json`
- **THEN** a saída tem 3 linhas JSON válidas e a última contém apenas a chave `summary`

#### Scenario: Resumo após Ctrl+C
- **WHEN** o usuário interrompe o watch depois de 2 rodadas concluídas
- **THEN** o resumo é impresso com 2 rodadas

#### Scenario: Rodada sem estatísticas
- **WHEN** uma rodada tem DNS falho e a latência ignorada
- **THEN** ela conta como rodada com falha no resumo, mas não entra no total de pacotes

## MODIFIED Requirements

### Requirement: Modo watch com repetição periódica
O sistema SHALL repeat the full diagnosis every `--watch` seconds when that option is given, stopping after `--rounds` rounds when provided or when interrupted by the user, and MUST NOT wait after the last round. In JSON format each round SHALL be printed as one JSON object per line (JSON Lines) including the keys `round` and `timestamp`, followed by a final summary line. The exit code MUST be non-zero if any executed round failed.

#### Scenario: Número limitado de rodadas
- **WHEN** o usuário executa `netdiag check example.com --watch 5 --rounds 3`
- **THEN** o diagnóstico é executado 3 vezes, com espera de 5 s entre as rodadas e nenhuma espera depois da última
- **THEN** cada rodada no texto começa com um cabeçalho com o número da rodada e o horário

#### Scenario: Watch em JSON Lines
- **WHEN** o usuário executa `netdiag check example.com --watch 5 --rounds 2 --format json`
- **THEN** as 2 primeiras linhas são JSON válidos com `round`, `timestamp`, `target`, `ok`, `dns` e `ping`, seguidas da linha de resumo

#### Scenario: Uma rodada falha
- **WHEN** uma das rodadas do watch tem perda de 100% e as outras estão OK
- **THEN** o comando termina com código 1

#### Scenario: Interrompido pelo usuário
- **WHEN** o usuário pressiona Ctrl+C durante o watch sem `--rounds`
- **THEN** o laço termina sem traceback e o código de saída reflete as rodadas concluídas

#### Scenario: Sem watch
- **WHEN** o usuário executa `netdiag check example.com` sem `--watch`
- **THEN** o diagnóstico roda uma única vez, sem cabeçalho de rodada nem resumo, e o JSON mantém o formato de documento único
