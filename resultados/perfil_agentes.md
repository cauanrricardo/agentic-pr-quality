# Perfil das violações por agente (complemento da RQ2)

- PRs: 385 (os da análise final); arquivos pareados (before E after): 946.
- Conferência: os 4 tipos somam o Δ total (diferença máxima 1.5e-13) e o total reproduz `pr_nivel.csv` (diferença máxima 0.0e+00).
- Saldo líquido só nos arquivos pareados: Pylint 1885, Bandit 754. O `resumo.md` (04) traz Pylint 6314 e Bandit 2094 porque conta também arquivos novos (`added`) e não pareados dos mesmos PRs.

## 1. Δ densidade do Pylint por tipo de mensagem (issues/KLOC; Δ>0 = piora)
### Mediana por agente
| agent        |   n_PRs |   convention |   refactor |   warning |   error |
|:-------------|--------:|-------------:|-----------:|----------:|--------:|
| Claude_Code  |      64 |       -0.105 |     -0.023 |    -0.025 |       0 |
| Copilot      |      62 |        0     |      0     |     0     |       0 |
| Cursor       |      60 |       -0.043 |     -0.077 |    -0.02  |       0 |
| Devin        |      65 |       -0.058 |     -0.096 |    -0.049 |       0 |
| Google_Jules |      71 |        0     |      0     |     0     |       0 |
| OpenAI_Codex |      63 |       -0.666 |     -0.099 |    -0.291 |       0 |
| TODOS        |     385 |       -0.1   |     -0.039 |    -0.026 |       0 |

### Kruskal-Wallis entre os 6 agentes (Holm entre os 4 tipos)
| tipo       |       H |   p_bruto |   epsilon2 |   p_holm_4_tipos | significativo   |
|:-----------|--------:|----------:|-----------:|-----------------:|:----------------|
| convention | 12.219  |    0.0319 |     0.0318 |           0.1276 | False           |
| refactor   |  7.1866 |    0.2071 |     0.0187 |           0.4143 | False           |
| warning    |  9.7683 |    0.0821 |     0.0254 |           0.2462 | False           |
| error      |  4.8702 |    0.4319 |     0.0127 |           0.4319 | False           |

### Pós-hoc Mann-Whitney + Holm (só tipos significativos; só pares com p_holm < 0,05)
Nenhum tipo significativo, ou nenhum par com p_holm < 0,05.

## 2. Regras com maior saldo líquido por agente (saldo por 1000 linhas de SLOC "depois")
### Pylint (top 5)
| agent        |   rank | symbol                        |   introduzidas |   removidas |   saldo |   saldo_por_1000_SLOC |
|:-------------|-------:|:------------------------------|---------------:|------------:|--------:|----------------------:|
| Claude_Code  |      1 | import-outside-toplevel       |             48 |           4 |      44 |                  0.46 |
| Claude_Code  |      2 | line-too-long                 |             56 |          19 |      37 |                  0.39 |
| Claude_Code  |      3 | missing-function-docstring    |             31 |           1 |      30 |                  0.32 |
| Claude_Code  |      4 | missing-class-docstring       |             25 |           1 |      24 |                  0.25 |
| Claude_Code  |      5 | too-few-public-methods        |             19 |           2 |      17 |                  0.18 |
| Copilot      |      1 | trailing-whitespace           |            253 |          26 |     227 |                  3.33 |
| Copilot      |      2 | invalid-name                  |            123 |           4 |     119 |                  1.74 |
| Copilot      |      3 | line-too-long                 |             47 |           6 |      41 |                  0.6  |
| Copilot      |      4 | protected-access              |             37 |           0 |      37 |                  0.54 |
| Copilot      |      5 | redefined-outer-name          |             20 |           1 |      19 |                  0.28 |
| Cursor       |      1 | trailing-whitespace           |            108 |           0 |     108 |                  1.16 |
| Cursor       |      2 | line-too-long                 |             71 |          16 |      55 |                  0.59 |
| Cursor       |      3 | undefined-variable            |             25 |           0 |      25 |                  0.27 |
| Cursor       |      4 | global-variable-not-assigned  |             24 |           1 |      23 |                  0.25 |
| Cursor       |      5 | unused-import                 |             22 |           0 |      22 |                  0.24 |
| Devin        |      1 | trailing-whitespace           |            112 |          23 |      89 |                  1.25 |
| Devin        |      2 | line-too-long                 |             61 |          14 |      47 |                  0.66 |
| Devin        |      3 | missing-function-docstring    |             43 |           9 |      34 |                  0.48 |
| Devin        |      4 | import-outside-toplevel       |             30 |           4 |      26 |                  0.36 |
| Devin        |      5 | logging-fstring-interpolation |             22 |           1 |      21 |                  0.29 |
| Google_Jules |      1 | bad-indentation               |            274 |          55 |     219 |                  3.6  |
| Google_Jules |      2 | line-too-long                 |             88 |          39 |      49 |                  0.81 |
| Google_Jules |      3 | missing-function-docstring    |             51 |           8 |      43 |                  0.71 |
| Google_Jules |      4 | wrong-import-position         |             18 |           0 |      18 |                  0.3  |
| Google_Jules |      5 | import-outside-toplevel       |             13 |           2 |      11 |                  0.18 |
| OpenAI_Codex |      1 | missing-function-docstring    |             44 |           1 |      43 |                  0.61 |
| OpenAI_Codex |      2 | line-too-long                 |             60 |          38 |      22 |                  0.31 |
| OpenAI_Codex |      3 | unused-argument               |             12 |           0 |      12 |                  0.17 |
| OpenAI_Codex |      4 | protected-access              |             10 |           1 |       9 |                  0.13 |
| OpenAI_Codex |      5 | too-many-arguments            |              6 |           0 |       6 |                  0.09 |

### Bandit (top 3)
| agent        |   rank | symbol                               |   introduzidas |   removidas |   saldo |   saldo_por_1000_SLOC |
|:-------------|-------:|:-------------------------------------|---------------:|------------:|--------:|----------------------:|
| Claude_Code  |      1 | assert_used                          |            100 |           0 |     100 |                  1.05 |
| Claude_Code  |      2 | start_process_with_partial_path      |              5 |           0 |       5 |                  0.05 |
| Claude_Code  |      3 | subprocess_without_shell_equals_true |              4 |           0 |       4 |                  0.04 |
| Copilot      |      1 | assert_used                          |            115 |           1 |     114 |                  1.67 |
| Copilot      |      2 | blacklist                            |              2 |           0 |       2 |                  0.03 |
| Copilot      |      3 | hardcoded_sql_expressions            |              1 |           0 |       1 |                  0.01 |
| Cursor       |      1 | assert_used                          |             79 |           9 |      70 |                  0.75 |
| Cursor       |      2 | blacklist                            |             10 |           0 |      10 |                  0.11 |
| Cursor       |      3 | subprocess_without_shell_equals_true |              1 |           0 |       1 |                  0.01 |
| Devin        |      1 | assert_used                          |            148 |           6 |     142 |                  1.99 |
| Devin        |      2 | blacklist                            |              2 |           0 |       2 |                  0.03 |
| Devin        |      3 | try_except_pass                      |              1 |           0 |       1 |                  0.01 |
| Google_Jules |      1 | assert_used                          |            192 |           9 |     183 |                  3.01 |
| Google_Jules |      2 | hardcoded_tmp_directory              |              4 |           0 |       4 |                  0.07 |
| Google_Jules |      3 | blacklist                            |              2 |           0 |       2 |                  0.03 |
| OpenAI_Codex |      1 | assert_used                          |            106 |           8 |      98 |                  1.4  |
| OpenAI_Codex |      2 | blacklist                            |              5 |           0 |       5 |                  0.07 |
| OpenAI_Codex |      3 | subprocess_without_shell_equals_true |              4 |           0 |       4 |                  0.06 |

## 3. Participação de formatação e docstring no saldo líquido do Pylint
Formatação = trailing-whitespace, bad-indentation, line-too-long. Docstring = `missing-*-docstring`. Percentuais sobre o saldo líquido total do Pylint do agente (introduzidas − removidas); com saldo próximo de zero ou negativo o percentual perde sentido, olhe as contagens.

| agent        |   saldo_pylint |   formatação |   % formatação |   docstring |   % docstring |   outras |   % outras |
|:-------------|---------------:|-------------:|---------------:|------------:|--------------:|---------:|-----------:|
| Claude_Code  |            240 |           23 |            9.6 |          53 |          22.1 |      164 |       68.3 |
| Copilot      |            457 |          268 |           58.6 |          12 |           2.6 |      177 |       38.7 |
| Cursor       |            359 |          171 |           47.6 |          17 |           4.7 |      171 |       47.6 |
| Devin        |            297 |          136 |           45.8 |          34 |          11.4 |      127 |       42.8 |
| Google_Jules |            455 |          270 |           59.3 |          42 |           9.2 |      143 |       31.4 |
| OpenAI_Codex |             77 |            6 |            7.8 |          46 |          59.7 |       25 |       32.5 |

Total (6 agentes): saldo Pylint = 1885.
