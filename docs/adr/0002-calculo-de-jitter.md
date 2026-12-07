# ADR 0002 — Cálculo de jitter

- **Status:** Aceito
- **Data:** 2026-12-07

## Contexto

O relatório passou a mostrar o **jitter** (variação da latência entre pacotes), métrica que
importa mais que a média para voz, vídeo e jogos. Não existe uma única definição: o `ping`
do iputils mostra `mdev` (desvio médio), ferramentas de VoIP usam o estimador do RFC 3550 e
outras usam desvio padrão. O netdiag precisa de um valor estável com poucas amostras
(padrão de 4 sondas), igual para ICMP e para o fallback TCP, e fácil de verificar à mão.

## Decisão

Jitter = **média das diferenças absolutas entre RTTs consecutivos** das respostas recebidas,
em ms, arredondada a 3 casas (RFC 3550 simplificado):

```
jitter = (1 / (n - 1)) * Σ_{i=2..n} |R_i - R_{i-1}|      (n >= 2 respostas)
```

- Pacotes perdidos são ignorados (a diferença é entre respostas recebidas consecutivas).
- Com menos de 2 respostas o jitter é indisponível (`null` no JSON).
- ICMP: RTTs das linhas `time=X ms` do `ping`; TCP: tempos de handshake medidos.
- Implementado como função pura `netdiag.metrics.jitter`.

## Alternativas consideradas

- **Estimador do RFC 3550 (`J += (|D| - J) / 16`)**: é o padrão para fluxos RTP longos, mas
  com 4 amostras o filtro quase não sai do zero e o valor depende da ordem de forma pouco
  intuitiva.
- **`mdev` do próprio `ping`**: já vem pronto no iputils, mas não existe no BusyBox nem no
  fallback TCP, e mede dispersão em torno da média, não variação entre pacotes seguidos.
- **Desvio padrão dos RTTs**: mesma crítica do `mdev`; uma rota estável com uma subida
  gradual teria desvio alto e jitter baixo.

## Consequências

- Positivas: valor reprodutível com papel e lápis; mesma métrica para ICMP e TCP; testável
  com as fixtures existentes.
- Negativas: não é diretamente comparável ao jitter de ferramentas RTP; com poucas sondas o
  valor é ruidoso (mitigação: aumentar `--count`).
