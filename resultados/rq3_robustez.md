# Robustez da RQ3 (Δ densidade Pylint, issues/KLOC; Δ<0 = melhora)

Fonte: `data/pr_nivel.csv` (385 PRs). Mann-Whitney bilateral, merged × fechado sem merge; Cliff's delta com sinal de (merged − closed): negativo = mesclados pioram menos.

## 1. Δ densidade Pylint por agente e % de merge (entre os PRs analisados)
| agent        |   n_PRs |   mediana |      Q1 |    Q3 |   % merge |
|:-------------|--------:|----------:|--------:|------:|----------:|
| Claude_Code  |      64 |    -0.088 |  -1.667 | 0.911 |    70.312 |
| Copilot      |      62 |    -0.014 |  -2.18  | 2.007 |    69.355 |
| Cursor       |      60 |    -0.071 |  -2.047 | 2.235 |    45     |
| Devin        |      65 |     0     |  -2.296 | 3.951 |    50.769 |
| Google_Jules |      71 |     0.8   |  -1.014 | 5.37  |    59.155 |
| OpenAI_Codex |      63 |    -1.546 | -11.547 | 0     |    79.365 |

## 2. RQ3 do Pylint: todos os agentes × sem OpenAI_Codex
|                  |   n_PRs |   n_merged |   n_closed |   mediana_merged |   mediana_closed |     U |      p |   cliffs_delta | efeito   |
|:-----------------|--------:|-----------:|-----------:|-----------------:|-----------------:|------:|-------:|---------------:|:---------|
| todos os agentes |     385 |        240 |        145 |          -0.353  |           0.2641 | 13526 | 0.0003 |        -0.2226 | pequeno  |
| sem OpenAI_Codex |     322 |        190 |        132 |          -0.1781 |           0.5903 |  9784 | 0.0008 |        -0.2198 | pequeno  |

## 3. RQ3 do Pylint dentro de cada agente
`p_holm_6_agentes`: Holm entre os agentes testados. Grupos com menos de 5 PRs não são testados.

|              |   n_merged |   n_closed |   mediana_merged |   mediana_closed |     U |         p |   cliffs_delta | efeito         |   p_holm_6_agentes |
|:-------------|-----------:|-----------:|-----------------:|-----------------:|------:|----------:|---------------:|:---------------|-------------------:|
| Claude_Code  |         45 |         19 |        -0.130179 |          0       | 444   | 0.814082  |      0.0385965 | negligenciável |             1      |
| Copilot      |         43 |         19 |        -0.458553 |          1.14976 | 284.5 | 0.0592212 |     -0.30355   | pequeno        |             0.2369 |
| Cursor       |         27 |         33 |        -0.354846 |          0       | 370   | 0.26496   |     -0.169473  | pequeno        |             0.7949 |
| Devin        |         33 |         32 |        -0.833792 |          1.13391 | 344   | 0.0160438 |     -0.348485  | médio          |             0.0963 |
| Google_Jules |         42 |         29 |         0        |          2.94566 | 437   | 0.0448037 |     -0.28243   | pequeno        |             0.224  |
| OpenAI_Codex |         50 |         13 |        -1.40942  |         -2.16699 | 335   | 0.871788  |      0.0307692 | negligenciável |             1      |
