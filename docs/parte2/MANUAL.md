# Manual dos scripts da AV2, Parte 2

Os cálculos estão todos em [`monitoring/analise.py`](../../monitoring/analise.py). O
dashboard ([`monitoring/dashboard.py`](../../monitoring/dashboard.py)) chama as mesmas
funções, então os números da tela e dos relatórios são iguais. Os resultados e a
interpretação estão em [`RELATORIO.md`](RELATORIO.md).

## Pré-requisitos

Os mesmos do [README principal](../../README.md): `uv` e Ollama com o `qwen2.5vl:3b`.
O `uv sync` instala também `matplotlib`, `streamlit` e `tabulate`, que só a Parte 2 usa.

```bash
uv sync --frozen
```

Os comandos abaixo rodam na raiz do repositório. Cada receita `just` é só um atalho para
o comando `uv run python ...` mostrado ao lado, que pode ser usado direto.

## Passo 1: gerar os dois conjuntos

**Referência** (`referencia/referencia.jsonl`, já versionado, 100 pedidos). São as 5 fotos
de `examples/` com variações leves (recorte, giro de até 5°, brilho ±10%, JPEG 75–95),
passadas pelo serviço com o modelo real. Não treinamos o modelo, então esta é a
referência "curada" que o enunciado pede. Para recriar (~10 s a 60 s por foto, conforme a
máquina):

```bash
uv run just referencia 100      # = uv run python -m monitoring.gerar_referencia --n 100
```

**Produção** (`producao/requisicoes.jsonl`, também versionado). São as mesmas fotos base
com o perfil `producao` do gerador de carga: além das variações leves, desfoque gaussiano
(raio 0 a 4), escurecimento (30% a 100% do brilho) e ruído. Simula fotos de campo tiradas
com pressa, à noite ou com a lente suja. Para recriar, use dois terminais:

```bash
# Terminal 1: serviço gravando o log em producao/ em vez de logs/
uv run just serve-producao      # = MONITOR_LOG_DIR=producao uv run bentoml serve service:LeituraMedidor --port 3000

# Terminal 2: depois que http://localhost:3000/readyz responder 200
rm producao/requisicoes.jsonl   # só se quiser começar do zero; antes de subir o serviço
uv run just carga 100 producao  # = uv run python -m monitoring.gerar_carga --n 100 --perfil producao
```

Atenção: apague o arquivo antigo **antes** de subir o serviço. Com o serviço no ar, ele
continua escrevendo no arquivo apagado e o log novo se perde.

O gerador manda um pedido por vez (`--paralelo 1`). Pedidos simultâneos disputam a CPU
do modelo e inflariam a latência medida. A semente padrão (`--semente 42`) torna as
fotos geradas reprodutíveis.

## Passo 2: tempo de resposta (item 1)

```bash
uv run just latencia producao/requisicoes.jsonl 15000
# = uv run python -m monitoring.analise latencia producao/requisicoes.jsonl --sla-ms 15000
```

| Argumento | O que é |
|---|---|
| `log` | qualquer arquivo JSONL no formato de `logs/requisicoes.jsonl` |
| `--sla-ms` | opcional; confere se o p95 de todos os pedidos fica abaixo desse valor e desenha a linha no gráfico |
| `--saida` | pasta dos resultados (padrão `docs/parte2`) |

Saída: tabela impressa no terminal e gravada em `docs/parte2/latencia.md`, e o gráfico
`docs/parte2/latencia.png` (boxplot e violino). O tempo usado é o campo `latencia_ms`,
medido dentro do serviço do início ao fim do `POST /extract`. Só entram pedidos com
HTTP 200.

A tabela tem três linhas: todos os pedidos, só os que foram ao modelo e só os barrados
na checagem de nitidez. As duas populações diferem em mais de mil vezes no tempo, por
isso os gráficos usam escala logarítmica.

## Passo 3: KS e PSI (item 3)

```bash
uv run just drift
# = uv run python -m monitoring.analise drift referencia/referencia.jsonl producao/requisicoes.jsonl
```

Saída: `docs/parte2/drift.md` e um gráfico por variável escolhida:
`drift_entrada_nitidez_512.png` (as duas funções de distribuição acumulada, com a
distância KS marcada em vermelho) e `drift_saida_status.png` (proporções lado a lado).

Como cada número é calculado:

- **KS** (variáveis contínuas): maior distância vertical entre as funções de distribuição
  empíricas da referência e da produção. Vai de 0 (iguais) a 1 (sem sobreposição). A
  coluna `limite` é o valor crítico do teste de duas amostras a 5%,
  `1,358 × √((n+m)/(n·m))`. Acima dele, as distribuições são diferentes.
- **PSI** (variáveis categóricas): `Σ (prod − ref) × ln(prod / ref)` sobre as categorias.
  Categoria ausente num dos lados recebe proporção 0,0001, para o logaritmo não ir a
  infinito. Leitura usual: abaixo de 0,1 estável; de 0,1 a 0,25 mudança moderada; acima
  de 0,25 mudança grande.

Qual teste cada variável usa está no dicionário `VARIAVEIS` de `analise.py`, seguindo a
regra do enunciado: inteiros com faixa maior que 100 (pixel, largura, bytes) contam como
contínuos. As escolhidas na Parte 1 estão em `PRINCIPAIS`: `entrada_nitidez_512` (KS) e
`saida_status` (PSI). O relatório traz também as demais variáveis do log, para contexto.

## Extra: dashboard

```bash
uv run just dashboard           # = uv run streamlit run monitoring/dashboard.py
```

Abre em http://localhost:8501. Na barra lateral, escolha os arquivos de referência e de
produção e o SLA. A aba **Tempo de resposta** mostra percentis, boxplot e violino de
qualquer um dos dois conjuntos. A aba **Drift** mostra KS e PSI das variáveis escolhidas
e de todas as outras, com o gráfico da variável selecionada.

## Testes

```bash
uv run pytest tests/test_analise.py -v
```

Conferem o KS em casos com resposta conhecida (amostras iguais, disjuntas e um exemplo
calculado à mão), o valor crítico para 100 contra 100 e o PSI.

Telas do dashboard com os dados de `producao/requisicoes.jsonl`:

![aba de tempo de resposta](dash_latencia.png)
![aba de drift](dash_drift.png)
