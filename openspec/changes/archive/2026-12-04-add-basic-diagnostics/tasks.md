# Tasks

## 1. Projeto

- [x] 1.1 Criar `pyproject.toml` (uv, entry point `netdiag`, pytest, ruff) e verificar que `uv run pytest` executa
- [x] 1.2 Adicionar fixtures reais de saída do `ping` (sucesso, perda parcial, perda total, erro de permissão)

## 2. Núcleo puro (TDD)

- [x] 2.1 Escrever testes do parser de `ping` com as fixtures e depois implementar `parse_ping_output`
- [x] 2.2 Escrever testes da agregação de RTTs (min/avg/max/perda) e depois implementar `metrics.aggregate`
- [x] 2.3 Escrever testes do relatório (texto e JSON, `ok` verdadeiro/falso) e depois implementar `report`

## 3. Orquestração e adaptadores

- [x] 3.1 Escrever testes de `core.resolve_dns` e `core.ping` (ICMP, fallback TCP) com dublês e depois implementar
- [x] 3.2 Implementar adaptadores reais (`subprocess`, `socket`) com `LANG=C`
- [x] 3.3 Escrever testes da CLI (`check`, `--format json`, códigos de saída) e depois implementar `netdiag.cli`

## 4. Entrega

- [x] 4.1 Configurar CI (ruff, pytest, `openspec validate --all --strict`) e verificar execução verde
- [x] 4.2 Documentar uso e API no README e verificar manualmente `uv run netdiag check example.com`
