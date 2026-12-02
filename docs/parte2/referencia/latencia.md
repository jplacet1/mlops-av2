## Tempo de resposta do POST /extract (100 pedidos, 0 com erro HTTP)

Tempos em ms, medidos no servidor (`latencia_ms`). Percentis com interpolação linear.

| grupo         |   n |   mín. |    p25 |   mediana |     p75 |     p90 |     p95 |     p99 |    máx. |   IQR |   média |
|:--------------|----:|-------:|-------:|----------:|--------:|--------:|--------:|--------:|--------:|------:|--------:|
| todos         | 100 | 3202.1 | 9593.8 |    9704.3 | 10132.1 | 10359.4 | 10440.6 | 10693.6 | 10734.6 | 538.3 |  9686.5 |
| foi ao modelo | 100 | 3202.1 | 9593.8 |    9704.3 | 10132.1 | 10359.4 | 10440.6 | 10693.6 | 10734.6 | 538.3 |  9686.5 |

SLA: p95 ≤ 15000 ms. p95 medido: 10440.6 ms, cumpre.
