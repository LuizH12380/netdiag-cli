# netdiag-cli

[![CI](https://github.com/LuizH12380/netdiag-cli/actions/workflows/ci.yml/badge.svg)](https://github.com/LuizH12380/netdiag-cli/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-%E2%89%A53.12-blue)
![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-green)

CLI (e biblioteca Python) que faz a triagem básica de rede de um alvo em um único comando:
**resolução DNS**, **latência e perda de pacotes** (via `ping` do sistema, com *fallback*
para TCP connect) e **rota** (via `tracepath`/`traceroute`, quando disponível), gerando um
relatório em texto ou JSON e sinalizando falha pelo código de saída.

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

```text
$ uv run netdiag check example.com
netdiag check: example.com
Status geral: OK

DNS: OK
  endereços: 192.0.2.10, 2001:db8::10
Latência (icmp): OK
  pacotes: 4 enviados, 4 recebidos, perda 0.0%
  rtt: min 20.954 ms / avg 21.585 ms / max 21.927 ms
```

```bash
uv run netdiag check example.com --format json      # relatório JSON
uv run netdiag check example.com --count 10         # 10 sondas
uv run netdiag check example.com --method tcp --port 80   # força TCP connect na porta 80
uv run netdiag check 192.0.2.1 --timeout 1; echo $?  # alvo inalcançável -> código 1
uv run netdiag check example.com --route --max-hops 15   # inclui a rota
```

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

Exemplo de JSON (resumido):

```json
{
  "target": "example.com",
  "ok": true,
  "dns": { "ok": true, "addresses": ["192.0.2.10"], "error": null },
  "ping": {
    "ok": true, "skipped": false, "method": "icmp", "port": null, "error": null,
    "transmitted": 2, "received": 2, "loss_percent": 0.0,
    "rtt_min_ms": 22.35, "rtt_avg_ms": 22.384, "rtt_max_ms": 22.418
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

**Códigos de saída:** `0` alvo OK · `1` DNS falhou ou perda de 100% · `2` erro de uso.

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

```text
netdiag-cli/
├── src/netdiag/
│   ├── core.py        # API pública: resolve_dns, ping, trace_route, build_report, diagnose
│   ├── parsers.py     # puro: saída do ping/tracepath -> dados
│   ├── metrics.py     # puro: agregação de RTTs (min/avg/max/perda)
│   ├── report.py      # puro: montagem e formatação (texto/JSON)
│   ├── models.py      # dataclasses imutáveis (DnsResult, PingResult, RouteResult, Report)
│   ├── adapters.py    # único lugar com I/O: subprocess (LANG=C), socket, which
│   └── cli.py         # argparse: `netdiag check`
├── tests/
│   ├── fixtures/      # saídas reais de ping/tracepath (IPs de documentação)
│   └── test_*.py      # unitários com dublês; test_integration_network.py é opcional
├── openspec/          # specs vivas (specs/) e changes (changes/, changes/archive/)
├── docs/adr/          # decisões de arquitetura
└── .github/workflows/ci.yml
```

## Documentação

- Decisões de arquitetura: [`docs/adr/`](docs/adr/README.md)
- Requisitos (spec viva): [`openspec/specs/`](openspec/specs/)
- Histórico de changes: [`openspec/changes/archive/`](openspec/changes/archive/)

## Roadmap

- [x] DNS + latência/perda com relatório texto/JSON e código de saída
- [x] Rota opcional com `tracepath`/`traceroute`
- [ ] Vários alvos por execução e verificação de porta específica
- [ ] Parsers para `ping`/`traceroute` do macOS/BSD
- [ ] Resolução reversa e ASN dos saltos da rota
- [ ] Servidor MCP reaproveitando `netdiag.core` (repositório separado)

## Licença

[MIT](LICENSE) © 2026 Luiz Henrique de Jesus
