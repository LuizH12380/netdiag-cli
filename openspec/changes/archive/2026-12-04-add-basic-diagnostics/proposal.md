# Proposal

## Why

Quando "a internet não funciona", a primeira triagem costuma ser manual: `dig`/`nslookup`,
depois `ping`, lendo a saída de cada ferramenta e juntando as conclusões de cabeça. Isso é
lento, difícil de repetir e impossível de automatizar. Precisamos de um comando único que faça
essa triagem básica, gere um relatório legível (ou JSON para máquinas) e sinalize falha pelo
código de saída — e de um núcleo reutilizável como biblioteca Python.

## What Changes

- Novo comando `netdiag check <alvo>` que executa, em sequência:
  - resolução DNS do alvo (lista de endereços IPv4/IPv6);
  - teste de latência e perda de pacotes usando o `ping` do sistema, com *fallback* para
    TCP connect quando o `ping` não estiver disponível ou não puder ser usado.
- Relatório em texto (padrão) ou JSON (`--format json`).
- Código de saída `0` quando o alvo está alcançável e diferente de `0` quando falha.
- API Python pública em `netdiag.core` (`resolve_dns`, `ping`, `build_report`, `diagnose`).

Fora de escopo nesta change: rota (traceroute/tracepath), múltiplos alvos, IPv6 forçado,
saída para macOS/BSD.

## Capabilities

### New Capabilities
- `network-diagnostics`: diagnóstico básico de conectividade (DNS, latência/perda) com
  relatório em texto/JSON e código de saída.

### Modified Capabilities
<!-- nenhuma -->

## Impact

- Novo pacote Python `netdiag` com entry point `netdiag`.
- Depende, em tempo de execução, apenas do `ping` do sistema (opcional, graças ao *fallback*).
