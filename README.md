# netdiag-cli

[![CI](https://github.com/LuizH12380/netdiag-cli/actions/workflows/ci.yml/badge.svg)](https://github.com/LuizH12380/netdiag-cli/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/LuizH12380/netdiag-cli)](https://github.com/LuizH12380/netdiag-cli/releases)
[![Python](https://img.shields.io/python/required-version-toml?tomlFilePath=https%3A%2F%2Fraw.githubusercontent.com%2FLuizH12380%2Fnetdiag-cli%2Fmain%2Fpyproject.toml)](pyproject.toml)
[![Licença](https://img.shields.io/github/license/LuizH12380/netdiag-cli)](LICENSE)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)

CLI (e biblioteca Python) que faz a triagem básica de rede de um alvo em um único comando:
**resolução DNS**, **latência, jitter e perda de pacotes** (via `ping` do sistema, com
*fallback* para TCP connect) e **rota** (via `tracepath`/`traceroute`, quando disponível),
gerando um relatório em texto ou JSON e sinalizando falha pelo código de saída. Com
limiares (`--max-loss`, `--max-jitter`, `--max-latency`) vira uma checagem para cron/CI, e
com `--watch` um monitor simples que repete a checagem e fecha com um resumo agregado.

## Destaques

- **Um comando, triagem completa:** DNS → latência/perda/jitter → rota, em texto ou JSON.
- **Jitter** (RFC 3550 simplificado) calculado a partir dos RTTs individuais, com a fórmula
  documentada em [ADR 0002](docs/adr/0002-calculo-de-jitter.md).
- **Modo `--watch`** com saída em JSON Lines, pronta para `jq` ou para alimentar um log, e
  **resumo agregado** (perda, RTT e jitter de todas as rodadas) ao final.
- **Limiares de alerta** de perda, jitter e latência média com código de saída próprio
  (`3`), separando "degradado" de "fora do ar" — decisão no
  [ADR 0003](docs/adr/0003-limiares-e-resumo-do-watch.md).
- **Sem root e sem dependências de runtime:** usa `ping`/`tracepath` do sistema e cai para
  TCP connect quando o ICMP não está disponível.
- **Spec-driven + TDD:** requisitos em [OpenSpec](openspec/specs/), testes antes do código
  e suíte 100% offline, rodando em CI com Python 3.12, 3.13 e 3.14.

## Por que existe

É um projeto de portfólio para exercitar **engenharia de requisitos + TDD**:

- **Requisitos primeiro, com OpenSpec.** Cada funcionalidade nasce como uma *change* em
  [`openspec/changes/`](openspec/changes/) (proposta, design, tarefas e spec delta com
  requisitos `SHALL/MUST` e cenários `WHEN/THEN`). Depois de implementada, a change é
  arquivada e a spec viva fica em [`openspec/specs/`](openspec/specs/).
- **TDD.** Cada cenário da spec virou teste antes do código (veja o histórico de commits:
  `test:` vem antes de `feat:`). Os testes **nunca acessam a rede**: o núcleo é puro e os
  efeitos colaterais ficam em adaptadores injetáveis.
- **Fixtures reais.** Os parsers são testados contra saídas reais do `ping` e do
  `tracepath` do Linux (iputils), com endereços trocados por faixas de documentação
  (RFC 5737).

## Instalação

Requisitos: Linux, Python ≥ 3.12 e [uv](https://docs.astral.sh/uv/). O `ping` do sistema é
opcional (sem ele, a latência é medida por TCP connect).

```bash
git clone https://github.com/LuizH12380/netdiag-cli.git
cd netdiag-cli
uv sync
uv run netdiag --help
```

Para instalar o comando globalmente: `uv tool install .`

## Uso

Saída real (rede doméstica instável, por isso o jitter alto):

```text
$ uv run netdiag check 1.1.1.1 --count 5
netdiag check: 1.1.1.1
Status geral: OK

DNS: OK
  endereços: 1.1.1.1
Latência (icmp): OK
  pacotes: 5 enviados, 5 recebidos, perda 0.0%
  rtt: min 300.390 ms / avg 1285.060 ms / max 2909.190 ms
  jitter: 1171.750 ms
```

```bash
uv run netdiag check example.com --format json      # relatório JSON
uv run netdiag check example.com --count 10         # 10 sondas
uv run netdiag check example.com --method tcp --port 80   # força TCP connect na porta 80
uv run netdiag check 192.0.2.1 --timeout 1; echo $?  # alvo inalcançável -> código 1
uv run netdiag check example.com --route --max-hops 15   # inclui a rota
uv run netdiag check example.com --watch 10              # repete a cada 10 s até Ctrl+C
uv run netdiag check example.com --watch 5 --rounds 3 --format json | jq .ping.jitter_ms
uv run netdiag check example.com --max-loss 5 --max-jitter 30; echo $?   # 3 se passar do limiar
uv run netdiag check example.com --watch 60 --rounds 10 --format json | jq 'select(.summary)'
```

### Jitter

O jitter é a **média das diferenças absolutas entre RTTs consecutivos** das respostas
recebidas (RFC 3550 simplificado, sem o filtro exponencial):

```text
jitter = (1 / (n - 1)) * Σ |RTT_i - RTT_(i-1)|      para i = 2..n, com n >= 2 respostas
```

Pacotes perdidos são ignorados; com menos de 2 respostas o jitter aparece como
indisponível (`null` no JSON). O porquê da escolha está no
[ADR 0002](docs/adr/0002-calculo-de-jitter.md).

### Modo watch

`--watch S` repete o diagnóstico a cada `S` segundos; `--rounds N` limita o número de
rodadas (sem ele, roda até Ctrl+C). Em texto, cada rodada ganha um cabeçalho
`=== rodada i/N · <horário> ===`; em JSON, a saída vira **JSON Lines** (um objeto por linha
com `round` e `timestamp`). O código de saída é o pior entre as rodadas (`1` se
**qualquer** rodada falhar; senão `3` se alguma teve alerta). Ao final (ou ao interromper
com Ctrl+C) sai um **resumo agregado** — em JSON, como última linha `{"summary": {...}}`.
Saída real:

```text
$ uv run netdiag check 1.1.1.1 --count 3 --watch 2 --rounds 2 --format json
{"round": 1, "timestamp": "2026-12-07T14:21:11-03:00", "target": "1.1.1.1", "ok": true, "dns": {"ok": true, "addresses": ["1.1.1.1"], "error": null}, "ping": {"ok": true, "skipped": false, "method": "icmp", "port": null, "error": null, "transmitted": 3, "received": 2, "loss_percent": 33.3333, "rtt_min_ms": 599.819, "rtt_avg_ms": 653.276, "rtt_max_ms": 706.733, "jitter_ms": 107.0}, "route": null}
{"round": 2, "timestamp": "2026-12-07T14:21:16-03:00", "target": "1.1.1.1", "ok": true, "dns": {"ok": true, "addresses": ["1.1.1.1"], "error": null}, "ping": {"ok": true, "skipped": false, "method": "icmp", "port": null, "error": null, "transmitted": 3, "received": 3, "loss_percent": 0.0, "rtt_min_ms": 70.863, "rtt_avg_ms": 425.744, "rtt_max_ms": 913.563, "jitter_ms": 421.55}, "route": null}
```

> Exemplo gerado na v0.2.0; a partir da v0.3.0 a saída ganha ainda a linha final de resumo.

### Limiares de alerta e resumo do watch

`--max-loss PCT`, `--max-jitter MS` e `--max-latency MS` (RTT médio) definem o máximo
aceito para cada métrica. Se o alvo responde mas alguma métrica **passa** do limite, o
status vira `ALERTA`, o relatório lista os alertas e o comando termina com **código 3**
(falha continua sendo `1` e tem precedência). Métrica indisponível (jitter com menos de 2
respostas) não alerta. No JSON, a chave `alerts` (lista de `{metric, value, limit}`) só
aparece quando algum limiar foi pedido. Saída real:

```text
$ uv run netdiag check 127.0.0.1 --count 3 --watch 1 --rounds 2 --max-latency 0.001
=== rodada 1/2 · 2026-12-09T14:10:26-03:00 ===
netdiag check: 127.0.0.1
Status geral: ALERTA

DNS: OK
  endereços: 127.0.0.1
Latência (icmp): OK
  pacotes: 3 enviados, 3 recebidos, perda 0.0%
  rtt: min 0.050 ms / avg 0.058 ms / max 0.063 ms
  jitter: 0.012 ms
Alertas: 1
  latência média 0.058 ms > limite 0.001 ms

=== rodada 2/2 · 2026-12-09T14:10:29-03:00 ===
(...)

=== resumo · 2 rodadas ===
rodadas: 2 (0 com falha, 2 com alerta)
pacotes: 6 enviados, 6 recebidos, perda 0.0%
rtt: min 0.047 ms / avg 0.057 ms / max 0.063 ms
jitter: médio 0.010 ms / máx 0.012 ms
$ echo $?
3
```

Linha final do resumo em JSON (mesma execução com `--format json --max-loss 5`):

```json
{"summary": {"rounds": 2, "failed_rounds": 0, "alert_rounds": 0, "transmitted": 6, "received": 6, "loss_percent": 0.0, "rtt_min_ms": 0.043, "rtt_avg_ms": 0.058, "rtt_max_ms": 0.079, "jitter_avg_ms": 0.014, "jitter_max_ms": 0.019}}
```

No resumo, a perda é calculada sobre os **pacotes** somados de todas as rodadas, a latência
média é ponderada pelo número de respostas e o jitter é a média (e o máximo) dos jitters de
cada rodada — o porquê está no [ADR 0003](docs/adr/0003-limiares-e-resumo-do-watch.md).

Com `--route`, o relatório ganha a seção de rota (via `tracepath`, ou `traceroute` se o
primeiro não existir). A rota é **informativa**: não altera o status geral nem o código de
saída, porque muitos destinos filtram o rastreio e continuam alcançáveis.

```text
Rota (tracepath):
   1  192.0.2.1                               1.639 ms
   2  192.0.2.2                               4.442 ms
   3  198.51.100.1                            21.682 ms
   4  sem resposta
   5  192.0.2.10                              22.697 ms
  destino alcançado
```

Exemplo de JSON de uma execução única (saída real de
`uv run netdiag check 127.0.0.1 --count 2 --format json`, compactada):

```json
{
  "target": "127.0.0.1",
  "ok": true,
  "dns": { "ok": true, "addresses": ["127.0.0.1"], "error": null },
  "ping": {
    "ok": true, "skipped": false, "method": "icmp", "port": null, "error": null,
    "transmitted": 2, "received": 2, "loss_percent": 0.0,
    "rtt_min_ms": 0.062, "rtt_avg_ms": 0.063, "rtt_max_ms": 0.064, "jitter_ms": 0.002
  },
  "route": null
}
```

| Opção | Padrão | Descrição |
|-------|--------|-----------|
| `--format {text,json}` | `text` | formato do relatório |
| `--count N` | `4` | número de sondas |
| `--timeout S` | `2` | timeout por sonda, em segundos |
| `--method {auto,icmp,tcp}` | `auto` | `auto` usa `ping` e cai para TCP se o `ping` não existir ou falhar por permissão |
| `--port P` | `443` | porta usada pelo método TCP |
| `--route` | desligado | inclui a rota até o alvo |
| `--max-hops N` | `30` | limite de saltos da rota |
| `--watch S` | desligado | repete o diagnóstico a cada `S` segundos |
| `--rounds N` | sem limite | com `--watch`, número máximo de rodadas |
| `--max-loss PCT` | desligado | alerta se a perda passar de `PCT`% (0–100) |
| `--max-jitter MS` | desligado | alerta se o jitter passar de `MS` ms |
| `--max-latency MS` | desligado | alerta se a latência média passar de `MS` ms |

**Códigos de saída:** `0` alvo OK · `1` DNS falhou ou perda de 100% (no watch: em qualquer
rodada) · `2` erro de uso · `3` alvo alcançável, mas com limiar excedido (no watch: em
alguma rodada, sem nenhuma falha).

## Uso como biblioteca (API `netdiag.core`)

O pacote expõe uma API Python estável em `netdiag.core`, pensada para ser reaproveitada por
outros projetos — em particular, um **servidor MCP** futuro poderá importar essas funções em
vez de chamar a CLI:

```python
from netdiag import core

dns = core.resolve_dns("example.com")  # DnsResult
lat = core.ping("192.0.2.10", count=4)  # PingResult (icmp ou tcp)
report = core.build_report("example.com", dns, lat)
print(report.ok, report.to_dict())

route = core.trace_route("192.0.2.10", max_hops=15)  # RouteResult

report = core.diagnose("example.com", route=True)  # tudo de uma vez
print(core.render_text(report))

alerts = core.evaluate_thresholds(report, core.Thresholds(max_loss_percent=5))  # (Alert, ...)
summary = core.summarize_rounds([report, report])  # WatchSummary agregado
```

Todas as dependências do sistema são **injetáveis** (`resolver`, `runner`, `which`,
`connector`), o que permite usar a API com dublês em testes, sem rede:

```python
report = core.diagnose(
    "example.com",
    resolver=lambda host: ["192.0.2.10"],
    which=lambda name: None,  # finge que não há ping
    connector=lambda host, port, timeout: 12.5,  # RTT fixo em ms
)
```

## Testes e qualidade

```bash
uv run pytest                 # suíte completa, sem rede
uv run pytest -m network      # teste opcional contra a rede real (fora do CI)
uv run ruff check . && uv run ruff format --check .
openspec validate --all --strict   # requer: npm i -g @fission-ai/openspec@2.2.0
```

O CI (GitHub Actions) roda lint, testes em Python 3.12/3.13/3.14 e a validação estrita do
OpenSpec em cada push e pull request.

## Arquitetura e estrutura de pastas

Núcleo puro + adaptadores finos (detalhes no [ADR 0001](docs/adr/0001-escolha-de-stack.md)):

```mermaid
flowchart LR
    CLI["cli.py<br/>argparse, --watch"] --> CORE["core.py<br/>API pública"]
    MCP["servidor MCP<br/>(futuro)"] -.-> CORE
    CORE --> ADP["adapters.py<br/>subprocess, socket, which"]
    ADP --> SYS[("ping · tracepath<br/>traceroute · DNS")]
    CORE --> PAR["parsers.py<br/>saída do ping/rota"]
    CORE --> MET["metrics.py<br/>min/avg/max, perda, jitter,<br/>resumo do watch"]
    CORE --> THR["thresholds.py<br/>limiares de alerta"]
    CORE --> REP["report.py<br/>texto / JSON"]
    PAR --> MOD["models.py<br/>dataclasses imutáveis"]
    MET --> MOD
    REP --> MOD
```

Só `adapters.py` faz I/O; todo o resto é puro e testado com fixtures e dublês.

```text
netdiag-cli/
├── src/netdiag/
│   ├── core.py        # API pública: diagnose, evaluate_thresholds, summarize_rounds...
│   ├── parsers.py     # puro: saída do ping/tracepath -> dados
│   ├── metrics.py     # puro: agregação de RTTs (min/avg/max/perda/jitter) e resumo do watch
│   ├── thresholds.py  # puro: limiares de alerta (perda, jitter, latência)
│   ├── report.py      # puro: montagem e formatação (texto/JSON)
│   ├── models.py      # dataclasses imutáveis (Report, Thresholds, Alert, WatchSummary...)
│   ├── adapters.py    # único lugar com I/O: subprocess (LANG=C), socket, which
│   └── cli.py         # argparse: `netdiag check` (+ laço do --watch)
├── tests/
│   ├── fixtures/      # saídas reais de ping/tracepath (IPs de documentação)
│   └── test_*.py      # unitários com dublês; test_integration_network.py é opcional
├── openspec/          # specs vivas (specs/) e changes (changes/, changes/archive/)
├── docs/adr/          # decisões de arquitetura
├── CHANGELOG.md
└── .github/           # CI, Dependabot e templates de issue/PR
```

## Documentação

- Decisões de arquitetura: [`docs/adr/`](docs/adr/README.md)
- Requisitos (spec viva): [`openspec/specs/`](openspec/specs/)
- Histórico de changes: [`openspec/changes/archive/`](openspec/changes/archive/)
- Mudanças por versão: [`CHANGELOG.md`](CHANGELOG.md)
- Como reportar vulnerabilidades: [`SECURITY.md`](SECURITY.md)

## Roadmap

- [x] DNS + latência/perda com relatório texto/JSON e código de saída
- [x] Rota opcional com `tracepath`/`traceroute`
- [x] Jitter no relatório texto/JSON (v0.2.0)
- [x] Modo `--watch` com `--rounds` e JSON Lines (v0.2.0)
- [x] Limiares de alerta (`--max-loss`, `--max-jitter`, `--max-latency`) com código de saída 3 (v0.3.0)
- [x] Resumo agregado ao final do `--watch` (perda/RTT/jitter de todas as rodadas) (v0.3.0)
- [ ] Vários alvos por execução e verificação de porta específica
- [ ] Parsers para `ping`/`traceroute` do macOS/BSD
- [ ] Resolução reversa e ASN dos saltos da rota
- [ ] Servidor MCP reaproveitando `netdiag.core` (repositório separado)

## Licença

[MIT](LICENSE) © 2026 Luiz Henrique de Jesus
