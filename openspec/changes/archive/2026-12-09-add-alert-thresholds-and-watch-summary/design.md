# Design

## Context

Ver proposal.md, ADR 0001 (núcleo puro + adaptadores injetáveis) e ADR 0002 (jitter). As
decisões sobre o código de saída de alerta e a agregação do resumo estão no
[ADR 0003](../../../../docs/adr/0003-limiares-e-resumo-do-watch.md).

## Goals / Non-Goals

**Goals:**
- Permitir usar o netdiag como checagem automática com limiares simples.
- Diferenciar "inalcançável" (1) de "alcançável, mas degradado" (3) no código de saída.
- Resumo do watch calculado só a partir dos relatórios das rodadas (função pura).

**Non-Goals:**
- Limiares sobre o resumo agregado; histerese ou "N rodadas seguidas".
- Mudar o formato do JSON quando nenhum limiar é usado.

## Decisions

- **Semântica do limiar:** alerta quando `valor > limite` (o limite é o máximo aceito).
  Métricas: `loss` → `loss_percent`; `jitter` → `jitter_ms`; `latency` → `rtt_avg_ms`.
- **Métrica indisponível não alerta:** jitter `null` (menos de 2 respostas) não é avaliado;
  perda de 100% ou DNS falho já são falha (código 1) e não geram alertas.
- **Códigos de saída:** `0` OK · `1` falha (DNS ou perda total) · `2` uso · `3` alerta.
  Falha tem precedência sobre alerta. No watch: `1` se alguma rodada falhou; senão `3` se
  alguma rodada teve alerta; senão `0`.
- **Validação:** `--max-loss` entre 0 e 100; `--max-jitter`/`--max-latency` >= 0.
- **Onde ficam os alertas:** `Report` não muda (API estável). `evaluate_thresholds(report,
  thresholds) -> tuple[Alert, ...]` é pura; a CLI passa os alertas ao renderizador.
  - Texto: seção `Alertas:` com `nenhum` ou uma linha por alerta, p.ex.
    `perda 25.0% > limite 10.0%`.
  - JSON: chave `alerts` (lista) apenas quando algum limiar foi configurado.
- **Resumo do watch (`summarize_rounds`):**
  - `rounds`, `failed_rounds`, `alert_rounds`.
  - Perda agregada pelos **pacotes** de todas as rodadas com estatísticas:
    `(Σ enviados − Σ recebidos) / Σ enviados` (não a média das porcentagens, que daria o
    mesmo peso a rodadas com `--count` diferentes ou ignoradas).
  - RTT: min dos mínimos, max dos máximos e média dos `rtt_avg` ponderada por recebidos.
  - Jitter: média e máximo dos jitters por rodada disponíveis (`null` se nenhum). Não se
    recalcula o jitter entre rodadas porque a diferença entre a última resposta de uma
    rodada e a primeira da seguinte inclui o intervalo do watch e não é variação de rede.
  - Rodadas com DNS falho ou latência ignorada contam em `rounds`/`failed_rounds`, mas não
    em pacotes.
- **Saída do resumo:** texto `=== resumo · N rodadas ===` seguido das métricas; JSON Lines
  com uma última linha `{"summary": {...}}`. Emitido também após Ctrl+C se ao menos uma
  rodada terminou.

## Risks / Trade-offs

- [Código 3 novo pode surpreender scripts que tratam `!= 0` como falha] → só aparece quando
  o usuário pede limiares; documentado no README e CHANGELOG.
- [Linha de resumo no JSON Lines com formato diferente das rodadas] → chave de topo
  `summary` permite filtrar com `jq 'select(.summary)'`.
