# ADR 0001 — Escolha de stack e arquitetura

- **Status:** Aceito
- **Data:** 2026-12-04

## Contexto

O netdiag-cli é uma ferramenta de linha de comando para diagnosticar conectividade de rede
(resolução DNS, latência/perda de pacotes e rota). O projeto existe para exercitar
**engenharia de requisitos com OpenSpec + TDD**, então a stack precisa:

- permitir testar toda a lógica **sem acesso à rede** (CI determinístico);
- reaproveitar ferramentas já presentes no sistema (`ping`, `tracepath`/`traceroute`), sem
  exigir privilégios de root para abrir sockets ICMP;
- expor uma API Python reutilizável, porque um servidor MCP futuro deve importar o mesmo núcleo;
- ser simples de instalar e rodar (`uv run netdiag ...`).

## Decisão

- **Python ≥ 3.12**, gerenciado com **uv** (lockfile, ambientes e execução).
- **pyproject.toml** com build backend `uv_build` e entry point de console `netdiag`.
- **argparse** (biblioteca padrão) para a CLI: zero dependências de runtime.
- **pytest** para testes e **ruff** para lint/format.
- **Arquitetura núcleo puro + adaptadores finos (ports & adapters leve):**
  - `netdiag.parsers`: transforma a saída textual de `ping`/`tracepath` em dados (funções puras);
  - `netdiag.metrics`: agrega amostras de RTT em métricas (min/avg/max/perda);
  - `netdiag.report`: monta e formata o relatório (texto e JSON);
  - `netdiag.adapters`: única camada que toca o sistema (`subprocess`, `socket`, `shutil.which`);
  - `netdiag.core`: fachada pública (`resolve_dns`, `ping`, `build_report`, ...) que recebe os
    adaptadores por **injeção de dependência** (parâmetros com valor padrão).
- Comandos externos são executados com `LANG=C`/`LC_ALL=C` para que a saída seja estável e
  parseável independentemente do idioma do sistema.
- Fixtures em `tests/fixtures/` com saídas reais de `ping`/`tracepath` do Linux (iputils),
  com endereços trocados por faixas de documentação (RFC 5737).

## Alternativas consideradas

- **typer/click** para a CLI: ergonomia melhor, mas adiciona dependência para uma interface
  pequena; argparse é suficiente e mantém o pacote sem dependências.
- **ICMP próprio via socket raw (ou bibliotecas como icmplib)**: evita depender do binário
  `ping`, mas exige root/capabilities; preferimos o `ping` do sistema com *fallback* de
  TCP connect, que funciona sem privilégios.
- **scapy**: poderoso, porém pesado e também dependente de privilégios.
- **Mocks de `subprocess` espalhados nos testes** em vez de injeção de dependência: mais
  frágil e acoplado à implementação; a injeção deixa os testes explícitos.
- **Poetry/pip-tools**: funcionariam, mas uv é mais rápido e unifica versão do Python, venv e lock.

## Consequências

- Positivas: testes rápidos e determinísticos; núcleo reaproveitável pelo servidor MCP;
  nenhuma dependência de runtime.
- Negativas: os parsers dependem do formato textual do iputils (Linux); outros formatos
  (macOS/BSD, BusyBox) precisam de fixtures e ajustes próprios.
- O *fallback* TCP mede tempo de handshake, não ICMP; o relatório indica o método usado.
