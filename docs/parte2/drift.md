## Drift entre referência (100 pedidos) e produção (100 pedidos)

KS: limite = valor crítico do teste de duas amostras a 5%. PSI: < 0,1 estável; 0,1 a 0,25 moderado; > 0,25 grande.

### Variáveis escolhidas na Parte 1

| variável            | teste   |   n ref. |   n prod. |   valor |   limite | leitura        | centro ref.   | centro prod.   |
|:--------------------|:--------|---------:|----------:|--------:|---------:|:---------------|:--------------|:---------------|
| entrada_nitidez_512 | KS      |      100 |       100 |  0.81   |   0.1921 | difere (α=5%)  | 759.65        | 110.5          |
| saida_status        | PSI     |      100 |       100 |  6.6445 |   0.25   | mudança grande | OK            | ILEGIVEL       |

### Proporções de `saida_status`

| saida_status   |   referência |   produção |
|:---------------|-------------:|-----------:|
| ILEGIVEL       |            0 |       0.67 |
| OK             |            1 |       0.33 |

### Todas as variáveis registradas

| variável                 | teste   |   n ref. |   n prod. |   valor |   limite | leitura           | centro ref.   | centro prod.    |
|:-------------------------|:--------|---------:|----------:|--------:|---------:|:------------------|:--------------|:----------------|
| entrada_nitidez_512      | KS      |      100 |       100 |  0.81   |   0.1921 | difere (α=5%)     | 759.65        | 110.5           |
| entrada_nitidez          | KS      |      100 |       100 |  0.73   |   0.1921 | difere (α=5%)     | 1705.64       | 191.19          |
| entrada_brilho_medio     | KS      |      100 |       100 |  0.69   |   0.1921 | difere (α=5%)     | 135.595       | 97.315          |
| entrada_contraste        | KS      |      100 |       100 |  0.76   |   0.1921 | difere (α=5%)     | 64.07         | 32.91           |
| entrada_media_r          | KS      |      100 |       100 |  0.68   |   0.1921 | difere (α=5%)     | 135.79        | 96.39           |
| entrada_media_g          | KS      |      100 |       100 |  0.69   |   0.1921 | difere (α=5%)     | 137.24        | 97.94           |
| entrada_media_b          | KS      |      100 |       100 |  0.68   |   0.1921 | difere (α=5%)     | 134.855       | 95.305          |
| entrada_croma_media      | KS      |      100 |       100 |  0.68   |   0.1921 | difere (α=5%)     | 4.665         | 3.13            |
| entrada_frac_escuro      | KS      |      100 |       100 |  0.21   |   0.1921 | difere (α=5%)     | 0             | 0               |
| entrada_frac_claro       | KS      |      100 |       100 |  0.76   |   0.1921 | difere (α=5%)     | 0.00605       | 0               |
| entrada_amplitude_p5_p95 | KS      |      100 |       100 |  0.77   |   0.1921 | difere (α=5%)     | 190           | 101.5           |
| entrada_largura          | KS      |      100 |       100 |  0.12   |   0.1921 | não difere (α=5%) | 441           | 437.5           |
| entrada_altura           | KS      |      100 |       100 |  0.08   |   0.1921 | não difere (α=5%) | 369           | 382.5           |
| entrada_bytes            | KS      |      100 |       100 |  0.33   |   0.1921 | difere (α=5%)     | 26722.5       | 17642.5         |
| entrada_qualidade_tonal  | PSI     |      100 |       100 |  2.4636 |   0.25   | mudança grande    | NORMAL        | BAIXO_CONTRASTE |
| entrada_formato          | PSI     |      100 |       100 |  0      |   0.25   | estável           | JPEG          | JPEG            |
| chamou_modelo            | PSI     |      100 |       100 |  6.6445 |   0.25   | mudança grande    | True          | False           |
| saida_status             | PSI     |      100 |       100 |  6.6445 |   0.25   | mudança grande    | OK            | ILEGIVEL        |
| saida_campos_lidos       | PSI     |      100 |       100 |  6.9455 |   0.25   | mudança grande    | 2             | 0               |
| saida_confianca_geral    | KS      |      100 |       100 |  0.74   |   0.1921 | difere (α=5%)     | 0.6           | 0               |
| saida_consumo            | KS      |       63 |        11 |  0.3737 |   0.4438 | não difere (α=5%) | 1389          | 39513           |
