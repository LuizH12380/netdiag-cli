# network-diagnostics Specification

## Purpose

Permite diagnosticar a conectividade de um alvo em um único comando — resolução DNS, latência e perda de pacotes (ICMP com fallback TCP) e, opcionalmente, a rota — produzindo um relatório em texto ou JSON, um código de saída que reflete o resultado e uma API Python reutilizável (`netdiag.core`).

## Requirements

### Requirement: Resolver o alvo via DNS
O sistema SHALL resolve the target hostname to its IP addresses (IPv4 and IPv6) before any other check and SHALL include the resolved addresses in the report. Se o alvo já for um endereço IP, ele é usado como resultado da resolução.

#### Scenario: Nome resolvido com sucesso
- **WHEN** o usuário executa `netdiag check example.com` e o DNS retorna `192.0.2.10`
- **THEN** o relatório lista `192.0.2.10` como endereço resolvido e marca o DNS como OK

#### Scenario: Nome inexistente
- **WHEN** o usuário executa `netdiag check nao-existe.invalid` e o DNS não encontra o nome
- **THEN** o relatório marca o DNS como falho com a mensagem de erro
- **THEN** o teste de latência não é executado e aparece como ignorado

### Requirement: Medir latência e perda de pacotes
O sistema MUST measure round-trip latency (min/avg/max in milliseconds) and packet loss percentage for the target using the system `ping` command, sending a configurable number of probes (padrão 4, opção `--count`).

#### Scenario: Alvo respondendo a todos os pacotes
- **WHEN** o `ping` envia 4 pacotes e recebe 4 respostas com RTT entre 22.143 e 25.287 ms
- **THEN** o relatório mostra perda de 0%, mínimo 22.143 ms, média 23.379 ms e máximo 25.287 ms

#### Scenario: Perda parcial
- **WHEN** o `ping` envia 3 pacotes e recebe 2 respostas
- **THEN** o relatório mostra perda de 33.3% e as métricas de latência das respostas recebidas

#### Scenario: Nenhuma resposta
- **WHEN** o `ping` envia pacotes e não recebe nenhuma resposta
- **THEN** o relatório mostra perda de 100% e latências ausentes

### Requirement: Fallback para TCP connect
O sistema SHALL fall back to timing TCP connections to a configurable port (padrão 443, opção `--port`) when the `ping` command is not available or its output cannot be parsed, and SHALL record which method was used in the report.

#### Scenario: Ping ausente no sistema
- **WHEN** o comando `ping` não existe no `PATH`
- **THEN** o sistema mede a latência com conexões TCP na porta 443 e o relatório indica o método `tcp`

#### Scenario: Ping sem permissão
- **WHEN** o `ping` termina com "Operation not permitted" e sem estatísticas
- **THEN** o sistema usa o fallback TCP e o relatório indica o método `tcp`

#### Scenario: Perda total via ICMP não aciona fallback
- **WHEN** o `ping` executa normalmente e informa 100% de perda
- **THEN** o sistema mantém o resultado ICMP e não tenta TCP

### Requirement: Relatório em texto ou JSON
O sistema SHALL print a human-readable text report by default and SHALL print a single JSON document when invoked with `--format json`, containing the target, an overall `ok` flag, the DNS result and the latency result.

#### Scenario: Relatório em texto
- **WHEN** o usuário executa `netdiag check example.com`
- **THEN** a saída contém o alvo, os endereços resolvidos, a perda e as latências min/avg/max em ms

#### Scenario: Relatório em JSON
- **WHEN** o usuário executa `netdiag check example.com --format json`
- **THEN** a saída é um JSON válido com as chaves `target`, `ok`, `dns` e `ping`

### Requirement: Código de saída reflete o diagnóstico
O sistema MUST exit with status code 0 when the target is resolved and at least one probe succeeds, and MUST exit with a non-zero status code when DNS resolution fails or packet loss is 100%.

#### Scenario: Alvo saudável
- **WHEN** o DNS resolve o alvo e a perda é menor que 100%
- **THEN** o comando termina com código 0

#### Scenario: Alvo inalcançável
- **WHEN** a perda é de 100%
- **THEN** o comando termina com código 1

#### Scenario: DNS falhou
- **WHEN** o DNS não resolve o alvo
- **THEN** o comando termina com código 1

### Requirement: API Python reutilizável
O sistema SHALL expose a public Python API in the module `netdiag.core` with the functions `resolve_dns`, `ping`, `build_report` and `diagnose`, whose system dependencies (resolver, command runner, TCP connector) can be injected as parameters.

#### Scenario: Uso como biblioteca com dublês
- **WHEN** um programa chama `netdiag.core.diagnose("example.com", resolver=fake, runner=fake)`
- **THEN** recebe um objeto de relatório com DNS e latência sem acessar a rede

### Requirement: Rota opcional até o alvo
O sistema SHALL trace the route to the first resolved address of the target when invoked with `--route`, using `tracepath` when available and `traceroute` otherwise, limited to `--max-hops` hops (padrão 30), and SHALL include each hop (TTL, address or no reply, RTT in ms) and whether the destination was reached in the report.

#### Scenario: Rota alcança o destino
- **WHEN** o usuário executa `netdiag check example.com --route` e o `tracepath` alcança `192.0.2.10` no salto 5
- **THEN** o relatório lista 5 saltos e indica que o destino foi alcançado

#### Scenario: Saltos sem resposta
- **WHEN** um salto da rota não responde
- **THEN** o relatório mostra esse salto como "sem resposta", sem endereço nem RTT

#### Scenario: Sem tracepath, usa traceroute
- **WHEN** o `tracepath` não existe no `PATH` e o `traceroute` existe
- **THEN** o sistema usa o `traceroute` e o relatório indica a ferramenta usada

#### Scenario: Nenhuma ferramenta de rota disponível
- **WHEN** nem `tracepath` nem `traceroute` existem no `PATH`
- **THEN** a seção de rota mostra um erro explicativo e o restante do diagnóstico continua

#### Scenario: Rota não solicitada
- **WHEN** o usuário executa `netdiag check example.com` sem `--route`
- **THEN** nenhuma ferramenta de rota é executada e o JSON traz `route` igual a `null`

### Requirement: Rota não altera o código de saída
O sistema MUST NOT change the overall status or the exit code based on the route result; only DNS and latency determine them.

#### Scenario: Destino não alcançado pela rota mas respondendo ao ping
- **WHEN** a rota termina sem alcançar o destino e o ping tem perda menor que 100%
- **THEN** o status geral é OK e o comando termina com código 0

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
