# Política de segurança

## Versões suportadas

Apenas a versão mais recente (`main` e a última release) recebe correções.

## Como reportar uma vulnerabilidade

Não abra uma issue pública. Use o
[reporte privado de vulnerabilidades do GitHub](https://github.com/LuizH12380/netdiag-cli/security/advisories/new)
com a descrição do problema, os passos para reproduzir e o impacto esperado. A resposta
inicial é feita em até 7 dias.

## Escopo

O netdiag executa `ping`, `tracepath` e `traceroute` do sistema com argumentos em lista
(sem shell) e não exige privilégios de root. Relatos sobre injeção de argumentos,
execução de comandos ou vazamento de dados no relatório são especialmente bem-vindos.
