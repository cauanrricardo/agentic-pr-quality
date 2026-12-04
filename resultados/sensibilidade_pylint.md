# Sensibilidade do Pylint: sem mensagens de docstring (C0114, C0115, C0116)

- Mensagens de docstring removidas: 18361 de 133190 (13.8% das mensagens do Pylint nos arquivos analisados).
- Conferência: 0 arquivo-versões em que `pylint_total` difere da contagem em mensagens.csv.
- Conferência: a versão com docstring reproduz `pr_nivel.csv` (diferença máxima de Δ = 0.00e+00).
- PRs: 385 (mesmos do 04). Métrica: Δ densidade Pylint (issues/KLOC); Δ>0 = piora.
- `p_holm_4_metricas`: Holm sobre as 4 métricas, usando os p brutos das outras 3 do `resumo.md`.

## RQ2 – Kruskal-Wallis entre agentes
### Com docstring (original)
| agent        |   n |   mediana |   media |
|:-------------|----:|----------:|--------:|
| Claude_Code  |  64 |    -0.088 |   0.673 |
| Copilot      |  62 |    -0.014 |  -7.826 |
| Cursor       |  60 |    -0.071 |   0.654 |
| Devin        |  65 |     0     |  -2.613 |
| Google_Jules |  71 |     0.8   |   2.819 |
| OpenAI_Codex |  63 |    -1.546 | -12.895 |

|       H |   p_bruto |   p_holm_4_metricas |   epsilon2 |   n |
|--------:|----------:|--------------------:|-----------:|----:|
| 25.0003 |    0.0001 |              0.0006 |     0.0651 | 385 |

### Sem docstring
| agent        |   n |   mediana |   media |
|:-------------|----:|----------:|--------:|
| Claude_Code  |  64 |    -0.031 |   1.037 |
| Copilot      |  62 |     0     |  -3.477 |
| Cursor       |  60 |    -0.049 |   1.533 |
| Devin        |  65 |     0.06  |   1.302 |
| Google_Jules |  71 |     0.448 |   2.833 |
| OpenAI_Codex |  63 |    -1.255 | -10.047 |

|       H |   p_bruto |   p_holm_4_metricas |   epsilon2 |   n |
|--------:|----------:|--------------------:|-----------:|----:|
| 24.6784 |    0.0002 |              0.0006 |     0.0643 | 385 |

## RQ2 – pós-hoc (só pares com p_holm < 0,05; Holm entre os 15 pares)
### Com docstring (original)
| agente_A     | agente_B     |   cliffs_delta | efeito   |      p |   p_holm |
|:-------------|:-------------|---------------:|:---------|-------:|---------:|
| Claude_Code  | OpenAI_Codex |         0.3237 | pequeno  | 0.0017 |   0.02   |
| Cursor       | OpenAI_Codex |         0.3511 | médio    | 0.0008 |   0.0111 |
| Devin        | OpenAI_Codex |         0.3404 | médio    | 0.0009 |   0.0117 |
| Google_Jules | OpenAI_Codex |         0.4637 | médio    | 0      |   0.0001 |

### Sem docstring
| agente_A     | agente_B     |   cliffs_delta | efeito   |      p |   p_holm |
|:-------------|:-------------|---------------:|:---------|-------:|---------:|
| Claude_Code  | OpenAI_Codex |         0.3021 | pequeno  | 0.0033 |   0.04   |
| Copilot      | OpenAI_Codex |         0.2965 | pequeno  | 0.0043 |   0.0468 |
| Cursor       | OpenAI_Codex |         0.3101 | pequeno  | 0.003  |   0.0395 |
| Devin        | OpenAI_Codex |         0.4081 | médio    | 0.0001 |   0.001  |
| Google_Jules | OpenAI_Codex |         0.4304 | médio    | 0      |   0.0003 |

## RQ3 – mesclados × fechados (Mann-Whitney)
### Com docstring (original)
|   n_merged |   n_closed |   mediana_merged |   mediana_closed |     U |   p_bruto |   p_holm_4_metricas |   cliffs_delta | efeito   |
|-----------:|-----------:|-----------------:|-----------------:|------:|----------:|--------------------:|---------------:|:---------|
|        240 |        145 |           -0.353 |           0.2641 | 13526 |    0.0003 |               0.001 |        -0.2226 | pequeno  |

### Sem docstring
|   n_merged |   n_closed |   mediana_merged |   mediana_closed |     U |   p_bruto |   p_holm_4_metricas |   cliffs_delta | efeito   |
|-----------:|-----------:|-----------------:|-----------------:|------:|----------:|--------------------:|---------------:|:---------|
|        240 |        145 |          -0.1565 |           0.6006 | 13463 |    0.0002 |              0.0008 |        -0.2263 | pequeno  |
