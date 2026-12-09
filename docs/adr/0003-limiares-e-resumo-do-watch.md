# ADR 0003 — Limiares de alerta e resumo do watch

- **Status:** Aceito
- **Data:** 2026-12-09

## Contexto

A v0.3.0 adiciona limiares (`--max-loss`, `--max-jitter`, `--max-latency`) para que o
netdiag possa ser usado como checagem automática, e um resumo ao final do `--watch`. Era
preciso decidir (1) como os alertas aparecem no código de saída sem confundir com falha e
(2) como agregar perda, latência e jitter de várias rodadas.

## Decisão

1. **Código de saída 3 para alerta.** `0` OK · `1` falha (DNS ou perda total) · `2` erro de
   uso (argparse) · `3` alvo alcançável, mas com pelo menos um limiar excedido. Falha tem
   precedência sobre alerta; no watch vale o pior resultado entre as rodadas (1 > 3 > 0).
   O alerta dispara quando `valor > limite`; métrica indisponível (jitter `null`) não
   alerta.
2. **Alertas fora do `Report`.** `evaluate_thresholds(report, thresholds)` é uma função
   pura que devolve `Alert`s; o `Report` e o JSON padrão não mudam. A chave `alerts` só
   aparece no JSON quando algum limiar foi pedido.
3. **Agregação do resumo:**
   - perda pelos pacotes somados de todas as rodadas (não média de porcentagens);
   - RTT: min dos mínimos, max dos máximos, média ponderada pelo nº de respostas;
   - jitter: média e máximo dos jitters por rodada (não se recalcula entre rodadas).

## Alternativas consideradas

- **Usar o código 1 também para alerta**: mais simples, mas o script que chama não saberia
  distinguir "fora do ar" de "degradado", que pedem reações diferentes.
- **Códigos estilo Nagios (1 = warning, 2 = critical)**: conflitaria com o `2` que o
  argparse já usa para erro de uso e com o `1` já documentado para falha.
- **Média das porcentagens de perda**: dá o mesmo peso a rodadas com quantidades diferentes
  de sondas e a rodadas ignoradas; somar pacotes é o que um `ping` longo mostraria.
- **Jitter recalculado sobre todos os RTTs concatenados**: a diferença entre a última
  resposta de uma rodada e a primeira da seguinte mistura o intervalo do watch e não é
  variação de rede.

## Consequências

- Positivas: o netdiag serve como checagem de cron/CI com três estados úteis; o resumo é
  reprodutível a partir das linhas JSON das rodadas.
- Negativas: scripts que tratam qualquer código != 0 como "fora do ar" precisam considerar
  o 3 quando usam limiares; o resumo não carrega os RTTs individuais (só o que cada rodada
  já expõe).
