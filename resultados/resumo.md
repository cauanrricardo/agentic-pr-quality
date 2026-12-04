# Resultados automáticos (n = 385 PRs)

## RQ1 – estatísticas descritivas dos Δ por PR (Δ>0 = piora para Pylint/Bandit/CC; para MI, Δ<0 = piora)
| metrica                          |   n |   media |   mediana |     q1 |    q3 |   %PRs piora (Δ>0) |   %PRs igual (Δ=0) |   %PRs melhora (Δ<0) |
|:---------------------------------|----:|--------:|----------:|-------:|------:|-------------------:|-------------------:|---------------------:|
| Δ densidade Pylint (issues/KLOC) | 385 |  -3.078 |    -0.075 | -2.345 | 2.245 |             40     |              7.532 |               52.468 |
| Δ densidade Bandit (issues/KLOC) | 385 |   1.427 |     0     | -0.077 | 0     |             23.377 |             37.662 |               38.961 |
| Δ complexidade ciclomática média | 385 |   0.094 |     0.001 |  0     | 0.154 |             50.13  |             27.532 |               22.338 |
| Δ índice de manutenibilidade     | 385 |  -1.415 |    -0.357 | -1.691 | 0     |             20.519 |             14.286 |               65.195 |

## RQ1 – saldo total de issues (introduzidas − removidas)
| tool   |   introduzidas |   removidas |   saldo |
|:-------|---------------:|------------:|--------:|
| bandit |           2141 |          47 |    2094 |
| pylint |           7099 |         785 |    6314 |

### 10 regras mais introduzidas
| tool   | symbol                     |   introduzidas |   removidas |   saldo |
|:-------|:---------------------------|---------------:|------------:|--------:|
| bandit | assert_used                |           1917 |          33 |    1884 |
| pylint | trailing-whitespace        |           1375 |         128 |    1247 |
| pylint | bad-indentation            |            923 |          65 |     858 |
| pylint | missing-function-docstring |            786 |          30 |     756 |
| pylint | line-too-long              |            710 |         132 |     578 |
| pylint | invalid-name               |            320 |          14 |     306 |
| pylint | redefined-outer-name       |            303 |           7 |     296 |
| pylint | import-outside-toplevel    |            271 |          16 |     255 |
| pylint | protected-access           |            244 |          15 |     229 |
| pylint | unused-argument            |            237 |           7 |     230 |

## RQ2 – comparação entre agentes (Kruskal-Wallis; pós-hoc Mann-Whitney com Holm)
| agent        |   n_PRs |
|:-------------|--------:|
| Claude_Code  |      64 |
| Copilot      |      62 |
| Cursor       |      60 |
| Devin        |      65 |
| Google_Jules |      71 |
| OpenAI_Codex |      63 |

| metrica                          |       H |      p |   epsilon2 |   n | significativo   |
|:---------------------------------|--------:|-------:|-----------:|----:|:----------------|
| Δ densidade Pylint (issues/KLOC) | 25.0003 | 0.0001 |     0.0651 | 385 | True            |
| Δ densidade Bandit (issues/KLOC) |  1.6514 | 0.895  |     0.0043 | 385 | False           |
| Δ complexidade ciclomática média |  5.7893 | 0.3273 |     0.0151 | 385 | False           |
| Δ índice de manutenibilidade     |  4.0112 | 0.5478 |     0.0104 | 385 | False           |

### Pós-hoc (só pares com p ajustado < 0,05)
| metrica                          | agente_A     | agente_B     |   cliffs_delta | efeito   |      p |   p_holm | significativo   |
|:---------------------------------|:-------------|:-------------|---------------:|:---------|-------:|---------:|:----------------|
| Δ densidade Pylint (issues/KLOC) | Claude_Code  | OpenAI_Codex |         0.3237 | pequeno  | 0.0017 |   0.02   | True            |
| Δ densidade Pylint (issues/KLOC) | Cursor       | OpenAI_Codex |         0.3511 | médio    | 0.0008 |   0.0111 | True            |
| Δ densidade Pylint (issues/KLOC) | Devin        | OpenAI_Codex |         0.3404 | médio    | 0.0009 |   0.0117 | True            |
| Δ densidade Pylint (issues/KLOC) | Google_Jules | OpenAI_Codex |         0.4637 | médio    | 0      |   0.0001 | True            |

## RQ3 – PRs mesclados × fechados sem merge (Mann-Whitney)
| merged   |   n_PRs |
|:---------|--------:|
| False    |     145 |
| True     |     240 |

| metrica                          |   mediana_merged |   mediana_closed |       U |      p |   cliffs_delta | efeito         | significativo   |   p_holm |
|:---------------------------------|-----------------:|-----------------:|--------:|-------:|---------------:|:---------------|:----------------|---------:|
| Δ densidade Pylint (issues/KLOC) |          -0.353  |           0.2641 | 13526   | 0.0003 |        -0.2226 | pequeno        | True            |   0.0012 |
| Δ densidade Bandit (issues/KLOC) |           0      |           0      | 16697   | 0.495  |        -0.0404 | negligenciável | False           |   1      |
| Δ complexidade ciclomática média |           0      |           0.0139 | 16801.5 | 0.5679 |        -0.0344 | negligenciável | False           |   1      |
| Δ índice de manutenibilidade     |          -0.1988 |          -0.5033 | 18135   | 0.4869 |         0.0422 | negligenciável | False           |   1      |
