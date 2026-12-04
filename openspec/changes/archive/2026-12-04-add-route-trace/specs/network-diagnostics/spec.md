# Spec Delta

## ADDED Requirements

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
