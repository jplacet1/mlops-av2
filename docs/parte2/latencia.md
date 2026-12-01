## Tempo de resposta do POST /extract (100 pedidos, 0 com erro HTTP)

Tempos em ms, medidos no servidor (`latencia_ms`). Percentis com interpolação linear.

| grupo              |   n |    mín. |     p25 |   mediana |     p75 |     p90 |     p95 |     p99 |    máx. |     IQR |   média |
|:-------------------|----:|--------:|--------:|----------:|--------:|--------:|--------:|--------:|--------:|--------:|--------:|
| todos              | 100 |     4.5 |    14.3 |      19.7 | 55406.4 | 59513.2 | 60476.8 | 61648.9 | 63168   | 55392   | 18794   |
| foi ao modelo      |  33 | 32864.6 | 55668.6 |   57318   | 59688.2 | 61029.7 | 61429.9 | 62677   | 63168   |  4019.6 | 56919.2 |
| barrada na nitidez |  67 |     4.5 |    13.2 |      16   |    19.7 |    22.8 |    23.7 |    29.3 |    37.2 |     6.5 |    16   |

SLA: p95 ≤ 15000 ms. p95 medido: 60476.8 ms, NÃO cumpre.
