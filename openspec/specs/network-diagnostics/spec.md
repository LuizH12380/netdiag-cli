# network-diagnostics Specification

## Purpose

TBD - created by archiving change add-basic-diagnostics. Update Purpose after archive.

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
