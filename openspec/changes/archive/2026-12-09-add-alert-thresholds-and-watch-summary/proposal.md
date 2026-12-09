# Proposal

## Why

Hoje o código de saída só distingue "alcançável" de "inalcançável": um alvo com 40% de
perda ou 300 ms de jitter termina com `0`, o que impede usar o netdiag como checagem
automática (cron, CI, scripts de monitoramento). E no `--watch` o usuário precisa somar as
rodadas de cabeça (ou com `jq`) para saber como a conexão se comportou no período.

## What Changes

- Novas opções de **limiar de alerta**: `--max-loss PCT`, `--max-jitter MS` e
  `--max-latency MS` (RTT médio). Quando o alvo está alcançável mas alguma métrica passa do
  limiar, o relatório lista os alertas e o comando termina com o novo código **3**
  (alerta). Falha (código 1) continua tendo precedência.
- Texto: nova seção `Alertas:` (só quando há limiar configurado). JSON: nova chave
  `alerts` (lista de `{metric, value, limit}`), presente só quando há limiar configurado,
  para manter o JSON padrão inalterado.
- **Resumo agregado ao final do `--watch`** (também ao interromper com Ctrl+C): rodadas
  executadas, com falha e com alerta, pacotes enviados/recebidos e perda agregada, RTT
  min/avg/max e jitter médio/máximo de todas as rodadas. Em texto, um bloco
  `=== resumo ===`; em JSON Lines, uma última linha `{"summary": {...}}`.
- Novos modelos `Thresholds`, `Alert` e `WatchSummary`; funções puras
  `evaluate_thresholds` e `summarize_rounds`, expostas em `netdiag.core`.

Fora de escopo: limiares sobre o resumo agregado (os limiares valem por rodada), alertas
para a rota, notificações externas.

## Capabilities

### New Capabilities
<!-- nenhuma -->

### Modified Capabilities
- `network-diagnostics`: adiciona os requisitos de limiares de alerta e de resumo do watch;
  o código de saída ganha o valor 3.

## Impact

- `cli`: novas opções, código de saída 3 e resumo no fim do laço do watch.
- `models`: `Thresholds`, `Alert`, `WatchSummary` (adições; `Report` não muda).
- Novo módulo puro `netdiag.thresholds`; `metrics` ganha `summarize_rounds`.
- `report`: `render_text`/`render_json` aceitam `alerts` opcional; renderização do resumo.
- ADR 0003 registra o código de saída 3 e a forma de agregar o resumo.
