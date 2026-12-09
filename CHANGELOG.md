# Changelog

Todas as mudanças relevantes deste projeto são documentadas aqui.

O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e o projeto
adota o [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [Não lançado]

## [0.3.0] - 2026-12-09

### Adicionado

- Limiares de alerta `--max-loss PCT`, `--max-jitter MS` e `--max-latency MS` (RTT médio):
  com o alvo alcançável e alguma métrica acima do limite, o status vira `ALERTA`, o
  relatório lista os alertas (texto: seção `Alertas:`; JSON: chave `alerts`) e o comando
  termina com o novo código de saída **3**.
- Resumo agregado ao final do `--watch` (também após Ctrl+C): rodadas com falha/alerta,
  pacotes e perda somados, RTT min/avg/max e jitter médio/máximo de todas as rodadas. Em
  JSON Lines é a última linha, `{"summary": {...}}`.
- API: `Thresholds`, `Alert`, `WatchSummary`, `evaluate_thresholds` e `summarize_rounds`
  em `netdiag.core`.
- ADR 0003 sobre o código de saída de alerta e a agregação do resumo.

### Alterado

- No watch, o código de saída é o pior entre as rodadas (1 > 3 > 0).
- `render_text`/`render_json` aceitam `alerts` opcional; sem limiares a saída não muda.
- CI: `actions/checkout` v7, `actions/setup-node` v7, `astral-sh/setup-uv` v7 e
  `uv_build` 0.13 (Dependabot).

## [0.2.0] - 2026-12-07

### Adicionado

- Jitter da latência no relatório texto e JSON (`ping.jitter_ms`): média das diferenças
  absolutas entre RTTs consecutivos (RFC 3550 simplificado), para ICMP e fallback TCP.
- Modo `--watch S` que repete o diagnóstico a cada `S` segundos, com limite `--rounds N`;
  em JSON a saída é JSON Lines com `round` e `timestamp`.
- ADR 0002 sobre o cálculo de jitter.
- CHANGELOG, política de segurança, Dependabot e templates de issue/PR.

### Alterado

- `PingStats` ganha o campo opcional `jitter_ms` (compatível com o uso anterior).
- README com destaques, diagrama de arquitetura e exemplos com saída real.

## [0.1.0] - 2026-12-04

### Adicionado

- Comando `netdiag check <alvo>` com resolução DNS, latência/perda via `ping` e fallback
  para TCP connect.
- Relatório em texto e JSON, com código de saída refletindo o diagnóstico.
- Rota opcional (`--route`, `--max-hops`) com `tracepath` ou `traceroute`.
- API Python reutilizável em `netdiag.core` com dependências injetáveis.
- Specs OpenSpec, ADR 0001 e CI com ruff, pytest (Python 3.12–3.14) e validação OpenSpec.

[Não lançado]: https://github.com/LuizH12380/netdiag-cli/compare/v0.3.0...HEAD
[0.3.0]: https://github.com/LuizH12380/netdiag-cli/releases/tag/v0.3.0
[0.2.0]: https://github.com/LuizH12380/netdiag-cli/releases/tag/v0.2.0
[0.1.0]: https://github.com/LuizH12380/netdiag-cli/commit/aac6788
