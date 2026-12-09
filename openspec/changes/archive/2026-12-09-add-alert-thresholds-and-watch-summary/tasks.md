# Tasks

## 1. Limiares de alerta (TDD)

- [x] 1.1 Escrever testes de `evaluate_thresholds` (perda, jitter, latência, métrica indisponível, alvo com falha) e depois implementar
- [x] 1.2 Escrever testes da seção de alertas no texto e da chave `alerts` no JSON e depois implementar
- [x] 1.3 Escrever testes das opções `--max-loss`/`--max-jitter`/`--max-latency` (validação e código 3) e depois implementar

## 2. Resumo do watch (TDD)

- [x] 2.1 Escrever testes de `summarize_rounds` (perda agregada, RTT ponderado, jitter médio/máximo, rodadas sem estatísticas) e depois implementar
- [x] 2.2 Escrever testes do resumo no fim do watch em texto e JSON Lines (inclusive após Ctrl+C) e do código de saída do watch com alertas e depois implementar

## 3. Entrega

- [x] 3.1 Registrar ADR 0003 e atualizar o índice
- [x] 3.2 Exportar a nova API em `netdiag.core`
- [x] 3.3 Atualizar README, CHANGELOG e versão 0.3.0; verificar manualmente com `127.0.0.1`
