# Funil de dados

## 1. Da amostra à análise final, por agente
| agent        |   PRs na amostra |   PRs com arquivo baixado |   Pares antes/depois |   PRs na análise final |   % da amostra (final/amostra) |
|:-------------|-----------------:|--------------------------:|---------------------:|-----------------------:|-------------------------------:|
| Claude_Code  |               80 |                        72 |                  161 |                     64 |                           80   |
| Copilot      |               80 |                        67 |                  126 |                     62 |                           77.5 |
| Cursor       |               80 |                        70 |                  163 |                     60 |                           75   |
| Devin        |               80 |                        72 |                  156 |                     65 |                           81.2 |
| Google_Jules |               80 |                        79 |                  196 |                     71 |                           88.8 |
| OpenAI_Codex |               80 |                        76 |                  144 |                     63 |                           78.8 |
| TOTAL        |              480 |                       436 |                  946 |                    385 |                           80.2 |

## 2. Descartes do download (manifest.csv, coluna `error`)
Linhas do manifest: 1339 (sem erro: 1286).

| error                 |   linhas do manifest |
|:----------------------|---------------------:|
| sem arquivos .py      |                   35 |
| arquivo grande demais |                   11 |
| pulls HTTP 404        |                    7 |

## 3. Descartes das ferramentas (resultados_arquivos.csv, coluna `erro`)
Arquivo-versões: 2238 (com erro: 5).

| erro                                                                               |   arquivo-versões |
|:-----------------------------------------------------------------------------------|------------------:|
| pylint fatal: syntax-error; bandit nao conseguiu ler o arquivo; radon: SyntaxError |                 4 |
| radon: SyntaxError                                                                 |                 1 |

## 4. Arquivos `added` (baixados, mas sem par antes/depois)
| agent        |   arquivos added (sem par) |
|:-------------|---------------------------:|
| Claude_Code  |                         80 |
| Copilot      |                         21 |
| Cursor       |                         73 |
| Devin        |                         47 |
| Google_Jules |                         62 |
| OpenAI_Codex |                         51 |
| TOTAL        |                        334 |

## 5. PRs analisados por agente e estado (RQ3)
| agent        |   closed (sem merge) |   merged |
|:-------------|---------------------:|---------:|
| Claude_Code  |                   19 |       45 |
| Copilot      |                   19 |       43 |
| Cursor       |                   33 |       27 |
| Devin        |                   32 |       33 |
| Google_Jules |                   29 |       42 |
| OpenAI_Codex |                   13 |       50 |
| TOTAL        |                  145 |      240 |

## 6. Arquivos pareados por PR (PRs na análise final)
|       |   n_arquivos por PR |
|:------|--------------------:|
| count |              385    |
| mean  |                2.46 |
| std   |                2.16 |
| min   |                1    |
| 25%   |                1    |
| 50%   |                2    |
| 75%   |                3    |
| max   |               21    |
