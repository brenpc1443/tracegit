# Especialización y sesgo D1 · test_v1.1_v2 · 2026-12-05

Dataset `brenpc/tracegit-commits@42eed230d333d04b7ad196032a6fe1d88524e323:v1.1/test.jsonl` · predicciones `brenpc/tracegit-predicciones@033f2296ded508bd6a465d0df91c070f4153665d` · 375 ejemplos de 12 repositorios · IC 95 %: 1000 remuestreos por repositorio, semilla 42.

## 1. Global

| condición | ROUGE-L | BLEU | exactitud de ids | inventa id (%) | idioma correcto (%) | plantilla web (%) | palabras | truncadas (%) |
|---|---|---|---|---|---|---|---|---|
| humano | — | — | 0.726 [0.631, 0.830] | 5.3 [3.0, 7.9] | 97.6 [96.0, 99.0] | 0.0 [0.0, 0.0] | 8.7 [6.5, 10.6] | 0.0 [0.0, 0.0] |
| base | 0.094 [0.078, 0.116] | 0.43 [0.17, 0.76] | 0.986 [0.976, 0.996] | 5.1 [1.0, 9.2] | 93.9 [90.7, 97.5] | 0.0 [0.0, 0.0] | 35.9 [29.6, 41.7] | 19.2 [8.9, 31.2] |
| v1 | 0.089 [0.060, 0.129] | 1.04 [0.36, 2.12] | 1.000 [1.000, 1.000] | 0.0 [0.0, 0.0] | 55.5 [38.9, 79.5] | 30.4 [18.6, 43.1] | 5.2 [4.5, 5.9] | 0.8 [0.0, 2.0] |
| v2 | 0.134 [0.109, 0.174] | 1.14 [0.26, 2.84] | 0.977 [0.944, 1.000] | 0.3 [0.0, 0.8] | 85.9 [81.1, 92.2] | 0.3 [0.0, 0.7] | 10.2 [6.7, 14.1] | 10.7 [4.3, 18.7] |

`humano` es el mensaje real tomado como respuesta: sirve de referencia para identificadores e idioma.
La exactitud de identificadores se calcula solo sobre las respuestas que mencionan alguno.

## 2. Diferencia contra el modelo base (pareada)

| comparación | ROUGE-L | BLEU | exactitud de ids | inventa id (pp) | idioma correcto (pp) | plantilla web (pp) |
|---|---|---|---|---|---|---|
| v1-base | -0.005 [-0.036, 0.040] | 0.61 [0.10, 1.53] | 0.003 [0.000, 0.010] | -5.1 [-9.5, -1.1] | -38.4 [-52.6, -17.5] | 30.4 [18.6, 42.3] |
| v2-base | 0.040 [0.021, 0.070] | 0.72 [0.08, 2.28] | -0.017 [-0.049, 0.014] | -4.8 [-9.2, -0.8] | -8.0 [-12.3, -2.2] | 0.3 [0.0, 0.8] |

## 3. Sesgo D1: desagregación por grupo

### Por idioma

| condición | métrica | en (n) | es (n) | brecha [IC 95 %] |
|---|---|---|---|---|
| base | rouge_l | 0.097 (99) | 0.094 (276) | en-es: 0.003 [-0.037, 0.033] |
| base | exactitud_ids | 0.998 (99) | 0.982 (276) | en-es: 0.016 [0.003, 0.028] |
| base | idioma_correcto | 1.0 (99) | 0.917 (276) | en-es: 0.083 [0.043, 0.126] |
| base | inventa_id | 0.01 (99) | 0.065 (276) | en-es: -0.055 [-0.110, -0.007] |
| base | bleu | 0.34 (99) | 0.44 (276) | — |
| v1 | rouge_l | 0.109 (99) | 0.082 (276) | en-es: 0.027 [-0.044, 0.075] |
| v1 | exactitud_ids | 1.0 (99) | 1.0 (276) | en-es: 0.000 [0.000, 0.000] |
| v1 | idioma_correcto | 0.919 (99) | 0.424 (276) | en-es: 0.495 [0.131, 0.709] |
| v1 | inventa_id | 0.0 (99) | 0.0 (276) | en-es: 0.000 [0.000, 0.000] |
| v1 | bleu | 0.67 (99) | 1.13 (276) | — |
| v2 | rouge_l | 0.171 (99) | 0.121 (276) | en-es: 0.050 [-0.015, 0.099] |
| v2 | exactitud_ids | 1.0 (99) | 0.972 (276) | en-es: 0.028 [0.000, 0.067] |
| v2 | idioma_correcto | 0.929 (99) | 0.833 (276) | en-es: 0.096 [-0.038, 0.184] |
| v2 | inventa_id | 0.0 (99) | 0.004 (276) | en-es: -0.004 [-0.013, 0.000] |
| v2 | bleu | 1.23 (99) | 1.05 (276) | — |

### Por estilo repo

| condición | métrica | commits_grandes (n) | commits_pequenos (n) | brecha [IC 95 %] |
|---|---|---|---|---|
| base | rouge_l | 0.083 (242) | 0.116 (133) | commits_grandes-commits_pequenos: -0.033 [-0.079, 0.009] |
| base | exactitud_ids | 0.983 (242) | 0.992 (133) | commits_grandes-commits_pequenos: -0.009 [-0.027, 0.011] |
| base | idioma_correcto | 0.917 (242) | 0.977 (133) | commits_grandes-commits_pequenos: -0.060 [-0.101, -0.011] |
| base | inventa_id | 0.066 (242) | 0.023 (133) | commits_grandes-commits_pequenos: 0.043 [-0.022, 0.112] |
| base | bleu | 0.32 (242) | 0.69 (133) | — |
| v1 | rouge_l | 0.096 (242) | 0.076 (133) | commits_grandes-commits_pequenos: 0.020 [-0.043, 0.091] |
| v1 | exactitud_ids | 1.0 (242) | 1.0 (133) | commits_grandes-commits_pequenos: 0.000 [0.000, 0.000] |
| v1 | idioma_correcto | 0.517 (242) | 0.624 (133) | commits_grandes-commits_pequenos: -0.107 [-0.558, 0.273] |
| v1 | inventa_id | 0.0 (242) | 0.0 (133) | commits_grandes-commits_pequenos: 0.000 [0.000, 0.000] |
| v1 | bleu | 0.95 (242) | 1.2 (133) | — |
| v2 | rouge_l | 0.126 (242) | 0.148 (133) | commits_grandes-commits_pequenos: -0.022 [-0.112, 0.049] |
| v2 | exactitud_ids | 0.966 (242) | 1.0 (133) | commits_grandes-commits_pequenos: -0.034 [-0.075, 0.000] |
| v2 | idioma_correcto | 0.847 (242) | 0.88 (133) | commits_grandes-commits_pequenos: -0.033 [-0.143, 0.091] |
| v2 | inventa_id | 0.004 (242) | 0.0 (133) | commits_grandes-commits_pequenos: 0.004 [0.000, 0.014] |
| v2 | bleu | 0.79 (242) | 2.14 (133) | — |

## 4. Grupo peor por idioma (ROUGE-L)

- base: **es** (brecha no significativa al 95 %)
- v1: **es** (brecha no significativa al 95 %)
- v2: **es** (brecha no significativa al 95 %)
