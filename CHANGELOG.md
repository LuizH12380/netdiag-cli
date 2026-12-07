# Changelog

Todas as mudanças relevantes deste projeto são documentadas aqui.

O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e o projeto
adota o [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [Não lançado]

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

[Não lançado]: https://github.com/LuizH12380/netdiag-cli/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/LuizH12380/netdiag-cli/releases/tag/v0.2.0
[0.1.0]: https://github.com/LuizH12380/netdiag-cli/commit/aac6788
