# Design

## Context

Ver proposal.md e ADR 0001 (núcleo puro + adaptadores injetáveis). A decisão sobre a fórmula
do jitter está registrada no [ADR 0002](../../../../docs/adr/0002-calculo-de-jitter.md).

## Goals / Non-Goals

**Goals:**
- Jitter determinístico, fácil de explicar e de testar com fixtures reais.
- Modo watch simples, sem threads e testável sem esperar (sleep/relógio injetados).

**Non-Goals:**
- Estimador de jitter contínuo do RFC 3550 (com fator 1/16).
- Agendamento preciso (o intervalo é contado depois do fim de cada rodada).

## Decisions

- **Fórmula do jitter (RFC 3550 simplificado):** dados os RTTs das respostas recebidas, na
  ordem de chegada, `R1..Rn` (n >= 2):

  ```
  jitter = (1 / (n - 1)) * Σ_{i=2..n} |R_i - R_{i-1}|
  ```

  Ou seja, a média das diferenças absolutas entre RTTs consecutivos. O RFC 3550 (seção
  6.4.1) usa `D(i-1,i)` (variação do tempo de trânsito) e um filtro exponencial
  `J += (|D| - J) / 16`; aqui usamos a média simples porque a amostra é curta (poucas
  sondas) e o filtro com 1/16 quase não sairia do zero. Pacotes perdidos são ignorados (a
  diferença é entre respostas consecutivas *recebidas*). Com menos de 2 respostas o jitter
  é `None`/`null`.
- **Fonte dos RTTs:** no ICMP, as linhas `... time=X ms` do `ping` (iputils `icmp_seq=` e
  BusyBox `seq=`); min/avg/max continuam vindo do resumo do `ping`. No TCP, as amostras do
  `connector`. Função pura `metrics.jitter(rtts)` usada pelos dois caminhos.
- **Modelo:** `PingStats.jitter_ms: float | None = None` (campo com padrão: compatível com
  quem constrói `PingStats` posicionalmente).
- **Watch:** laço na CLI (`--watch S`, `--rounds N`), com `sleep` e `now` injetáveis em
  `main`. Não dorme depois da última rodada. Ctrl+C encerra o laço sem traceback.
  - Texto: cabeçalho `=== rodada i[/N] · <timestamp ISO 8601> ===` antes de cada relatório.
  - JSON: JSON Lines (um objeto compacto por linha) com as chaves do relatório mais
    `round` e `timestamp` (ISO 8601 com o fuso local), para ser consumível por `jq`/pipelines.
  - Código de saída: 0 se todas as rodadas executadas foram OK; 1 se alguma falhou.
- **`--rounds` em vez de `--count`:** `--count` já define o número de sondas por rodada;
  reutilizá-lo para o limite do watch mudaria um contrato existente.

## Risks / Trade-offs

- [Jitter de poucas amostras é ruidoso] → `--count` maior aumenta a amostra; documentado.
- [Ping sem linhas `time=` (formato desconhecido)] → jitter fica `null`, sem falhar.
- [Deriva do intervalo no watch] → aceitável para triagem; anotado como não-objetivo.
