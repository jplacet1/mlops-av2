# AV2, Parte 2: estatísticas de monitoramento do `POST /extract`

Serviço: extração da leitura de medidor de energia (BentoML + `qwen2.5vl:3b` no Ollama).
Pedidos com nitidez abaixo de 300 voltam como `ILEGIVEL` sem chamar o modelo; os demais
vão ao modelo. Scripts e modo de uso: [`MANUAL.md`](MANUAL.md). Todos os números abaixo
saem de `uv run just latencia` e `uv run just drift`, com dados reais do serviço.

## O que foi feito

1. **Conjunto de referência**: `referencia/referencia.jsonl`, 100 pedidos. Não treinamos
   o modelo, então a referência é um conjunto curado de entradas consideradas ideais: as
   5 fotos de `examples/` com variações leves (recorte, giro de até 5°, brilho ±10%,
   JPEG 75–95). Todos os 100 saíram com HTTP 200 e `status` OK.
2. **Conjunto de produção**: `producao/requisicoes.jsonl`, 100 pedidos enviados por HTTP ao
   serviço em 01/12/2026, um por vez. São as mesmas fotos com o que se espera de fotos de
   campo: desfoque (raio 0 a 4), escurecimento (30% a 100% do brilho) e ruído. São todas
   imagens válidas: os 100 pedidos voltaram com HTTP 200.
3. **Tempo de resposta** (item 1): percentis, boxplot e violino do `latencia_ms` dos 100
   pedidos de produção.
4. **Drift** (item 3): KS da variável de entrada `entrada_nitidez_512` e PSI da variável
   de saída `saida_status`, as escolhidas na Parte 1, entre referência e produção.

Máquina da produção: notebook com Intel Core i5-1334U (2 núcleos de desempenho e 8 de
eficiência), sem GPU, Ollama 0.40.19. O Ollama usava só 2 threads nessa CPU (~73 s por
foto); passamos para 10 com `PARAMETER num_thread 10` num Modelfile local, o que levou a
~57 s. A referência foi gerada antes num Ryzen 5 5600X, onde o modelo leva ~10 s.

## 1. Tempo de resposta

![boxplot e violino](latencia.png)

| grupo | n | mín. | p25 | mediana | p75 | p90 | p95 | p99 | máx. |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| todos | 100 | 4,5 | 14,3 | 19,7 | 55 406 | 59 513 | **60 477** | 61 649 | 63 168 |
| foi ao modelo | 33 | 32 865 | 55 669 | 57 318 | 59 688 | 61 030 | 61 430 | 62 677 | 63 168 |
| barrada na nitidez | 67 | 4,5 | 13,2 | 16,0 | 19,7 | 22,8 | 23,7 | 29,3 | 37,2 |

Tempos em ms, medidos dentro do serviço. Para comparação, a referência no Ryzen 5 5600X:
mediana 9 704 ms, p95 10 441 ms, p99 10 694 ms (100 pedidos, todos ao modelo).

**Leitura.**

- A distribuição é **bimodal**: há dois serviços dentro de um só endpoint. 67 fotos foram
  barradas na checagem de nitidez e responderam em ~16 ms. As 33 que foram ao modelo
  levaram ~57 s. Não há nada entre 40 ms e 32 s, como mostra o violino.
- Por isso a **mediana (19,7 ms) engana**: descreve só as fotos rejeitadas. A média
  (18,8 s) também não descreve ninguém, pois cai no vão entre os dois modos. Os percentis
  altos são os que contam: como 33% dos pedidos vão ao modelo, do p75 para cima tudo é
  tempo do modelo.
- **SLA.** Com um SLA de p95 ≤ 15 s (folga sobre os 10,4 s medidos no Ryzen), o serviço
  **cumpre** na máquina da referência e **não cumpre** no notebook (p95 = 60,5 s). O
  gargalo é a CPU que roda o modelo, não o código do serviço.
- O p95 depende da **mistura** de fotos. Se menos de 5% delas fossem ao modelo, o p95
  cairia para dezenas de ms. Por isso um SLA neste serviço deveria ser medido
  **separadamente** para fotos lidas e fotos rejeitadas. Senão, mais fotos ruins
  "melhoram" o SLA, quando na verdade indicam um problema.
- No boxplot de "todos", a caixa vai de 14 ms a 55 s: o IQR (55 s) não tem significado
  numa distribuição bimodal. Separados por grupo, os IQRs são de 6,5 ms e de 4,0 s.

## 2 e 3. Drift entre referência e produção

| variável | tipo | teste | valor | limite | leitura | referência | produção |
|---|---|---|---:|---:|---|---|---|
| `entrada_nitidez_512` | contínua | KS | **0,81** | 0,19 | difere (α = 5%) | mediana 760 | mediana 110 |
| `saida_status` | categórica | PSI | **6,64** | 0,25 | mudança grande | 100% OK | 33% OK, 67% ILEGIVEL |

![FDAs da nitidez](drift_entrada_nitidez_512.png)
![status](drift_saida_status.png)

**Entrada: `nitidez_512`, KS = 0,81.** A nitidez normalizada (variância de bordas depois
de reduzir a foto a 512 px) é contínua, então usamos KS. Em 81% da escala acumulada, as
duas distribuições não se sobrepõem. Com 100 pedidos em cada conjunto, o valor crítico a
5% é 0,19, e o KS medido é quatro vezes maior. O desfoque do perfil de produção derruba a
mediana de 760 para 110. Como **controle**, comparamos as duas metades da própria
referência (50 contra 50): o KS deu 0,22, abaixo do crítico de 0,27, ou seja, sem drift.
O teste não acusa diferença onde ela não existe.

**Saída: `status`, PSI = 6,64.** O status tem só duas categorias, então usamos PSI. O
valor está muito acima de 0,25 (mudança grande). O número em si é inflado: a referência
não tem nenhum `ILEGIVEL`, e o cálculo troca o zero por 0,0001, cujo logaritmo pesa. O
que importa é a leitura: em produção, 2 de cada 3 fotos não são lidas.

**Ligação entre as duas.** As fotos barradas são exatamente as 67 de nitidez abaixo de
300 (`chamou_modelo` também tem PSI 6,64), e todas as 33 que foram ao modelo saíram OK.
O drift de entrada **explica** o drift de saída: o modelo não piorou, as fotos pioraram.
Num monitoramento contínuo, o KS da nitidez alerta **antes** que o PSI do status mostre
o efeito no negócio.

**Outras variáveis** (tabela completa em [`drift.md`](drift.md)). Brilho, contraste,
médias RGB, croma e amplitude tonal também diferem (KS entre 0,68 e 0,77), por causa do
escurecimento e do ruído. Largura e altura **não** diferem (KS 0,12 e 0,08), como
esperado, pois o tamanho das fotos não mudou. Esse é outro controle de que o KS não
dispara à toa. `saida_consumo` não difere a 5%, mas só 11 leituras de produção têm
consumo, pouco para concluir.

## Limitações

- A produção é **simulada** a partir de 5 fotos base. Ela mostra se o monitoramento
  detecta drift, mas não mede o quanto o drift seria real em campo.
- Referência e produção rodaram em **máquinas diferentes**. Isso afeta só a latência, não
  as variáveis de drift, que são medidas na foto e no status.
- A **latência** é a medida no servidor (`latencia_ms`). Ela não inclui a rede até o
  cliente, que entraria num SLA medido de ponta a ponta.
- O **PSI** com uma categoria vazia na referência depende do valor escolhido para trocar
  o zero (0,0001). A leitura "mudança grande" não muda com esse valor, mas o número muda.

## Referências

**Teste KS e valor crítico.** O valor crítico de duas amostras ao nível α é
c(α)·√((n+m)/(n·m)), com c(α) = √(−ln(α/2)/2). Para α = 5%, c = 1,358
(`ks_critico` em `monitoring/analise.py`).

- KOLMOGOROV, A. N. Sulla determinazione empirica di una legge di distribuzione.
  *Giornale dell'Istituto Italiano degli Attuari*, v. 4, p. 83–91, 1933.
- SMIRNOV, N. Table for estimating the goodness of fit of empirical distributions.
  *Annals of Mathematical Statistics*, v. 19, n. 2, p. 279–281, 1948.

**PSI e as faixas 0,1 / 0,25** (estável abaixo de 0,1, mudança moderada até 0,25,
mudança grande acima).

- SIDDIQI, N. *Credit Risk Scorecards: Developing and Implementing Intelligent Credit
  Scoring*. Hoboken: Wiley, 2006.
- YURDAKUL, B. *Statistical Properties of Population Stability Index*. Tese (Doutorado),
  Western Michigan University, Kalamazoo, 2018.

**Percentis e SLA.** Os percentis usam interpolação linear (`np.percentile`), o tipo 7
de Hyndman e Fan.

- HYNDMAN, R. J.; FAN, Y. Sample quantiles in statistical packages. *The American
  Statistician*, v. 50, n. 4, p. 361–365, 1996.
- BEYER, B.; JONES, C.; PETOFF, J.; MURPHY, N. R. *Site Reliability Engineering: How
  Google Runs Production Systems*. Sebastopol: O'Reilly, 2016. Cap. 4, Service Level
  Objectives.
- DEAN, J.; BARROSO, L. A. The tail at scale. *Communications of the ACM*, v. 56, n. 2,
  p. 74–80, 2013.

**Boxplot e gráfico de violino.** Bigodes a 1,5 IQR, como em Tukey.

- TUKEY, J. W. *Exploratory Data Analysis*. Reading: Addison-Wesley, 1977.
- McGILL, R.; TUKEY, J. W.; LARSEN, W. A. Variations of box plots. *The American
  Statistician*, v. 32, n. 1, p. 12–16, 1978.
- HINTZE, J. L.; NELSON, R. D. Violin plots: a box plot-density trace synergism. *The
  American Statistician*, v. 52, n. 2, p. 181–184, 1998.
