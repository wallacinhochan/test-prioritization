# KAN-29 — Consolidação T0–T3 na janela consecutiva 57–63 (e validação técnica 49–50)

A [campanha até o lote 10](campanha-lote-10.md) amplia a cobertura e documenta os cortes técnicos e históricos, a opção RF ponderada e a fila T0 1–45.

Consolidação reproduzível dos dados brutos e métricas de `T0`, `T1`, `T2` (KNN) e `T3` (Random Forest) no contrato [KAN-15 versão 0.1.0](../KAN-15/README.md), aplicando a regra de orçamento [KAN-24](../KAN-24/README.md), o simulador [KAN-23](../KAN-23/README.md) com **Modelo B de `startup`** (`plan_origin_mid_ms = prepare_ms + runner_init`, definido na [KAN-28](https://cin-team-test-prioritization.atlassian.net/browse/KAN-28)) e o pacote oficial de métricas [`scripts/metricas.py`](../../scripts/metricas.py). [Cartão KAN-29](https://cin-team-test-prioritization.atlassian.net/browse/KAN-29) · [Consolidado ampliado `58–63`](consolidado-58-63.json) · [Consolidado anterior `58–60` (preservado)](consolidado-58-60.json)

## 1. Cobertura acumulada nos 100 commits do recorte KAN-10

- **T1 congelado (DIRTS + expansão direta, 5 lotes até o Lote 05):** `21/100` posições (`4, 11, 15, 26, 39, 42, 46, 47, 48, 49, 50, 58, 59, 60, 61, 62, 63, 64, 75, 96, 100`); **79 lacunas**.
- **T0 instrumentado no mesmo host e mesma imagem `kan13` (`sha256:7a7650e375c4...`):** `9/100` posições (`49, 50, 57, 58, 59, 60, 61, 62, 63`); **91 lacunas**. Todas as nove suítes tiveram reconciliação integral de 100% dos casos Maven/XML/rastro (`59.953` em `49, 50, 57` e `59.954` em `58–63`), **0 falhas naturais**, **13 invocações ignoradas** e `gaps = {}`.
- **Revisões completas T0–T3 avaliadas sob orçamento (25%, 50%, 75%):** `7/100` posições — **conjunto principal consecutivo (`58, 59, 60, 61, 62, 63`, referências `57→58`, `58→59`, `59→60`, `60→61`, `61→62`, `62→63`)** e **validação técnica (`50`, referência `49→50`)**, mantidos em blocos separados.
- **Holdout 96:** preservado fechado (`labels_read = false`, `excluded_from_pack = true`).
- **Disponibilidade histórica dos rótulos:** o replay histórico da KAN-22 com disponibilidade vazia permanece com **0 rankings históricos** (`kan22_historical_ranking_rows = 0`); os rankings `T2`/`T3` de `58–63` usam o marco técnico experimental da `janela-50` sem balanceamento (decisão em 51, 524 alvos conhecidos em `15, 26, 42`).

## 2. Resultados consolidados — Conjunto principal consecutivo (posições 58 a 63)

### RQ1 — Tempo, redução e overhead por fase

| Posição | Cenário | Métodos selecionados / T0 elegíveis | Redução | Execução métodos (ms) | Preparo Modelo B (ms) | Seleção (ms) | Features + Inferência (ms) | Treino separado (ms) | Tempo total (ms) | Falhas T0 / detectadas |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **58** | T0 | 4.647 / 4.647 | 0,00% | 198.160 | 80.773 | — | — | — | **288.780** (parede) | 0 / 0 |
| **58** | T1 | 75 / 4.647 | **98,39%** | 30.968 | 80.773 | 520.303* | — | — | 632.044 (serial) | 0 / 0 |
| **58** | T2 (KNN) | 75 / 4.647 | **98,39%** | 30.968 | 80.773 | 520.303* | 0 + 1 | 3 | 632.045 (serial) | 0 / 0 |
| **58** | T3 (RF) | 75 / 4.647 | **98,39%** | 30.968 | 80.773 | 520.303* | 0 + 5 | 134 | 632.049 (serial) | 0 / 0 |
| **59** | T0 | 4.647 / 4.647 | 0,00% | 200.263 | 84.617 | — | — | — | **294.900** (parede) | 0 / 0 |
| **59** | T1 | 75 / 4.647 | **98,39%** | 31.427 | 84.617 | 148.021 | — | — | **264.065** (serial, −10,5%) | 0 / 0 |
| **59** | T2 (KNN) | 75 / 4.647 | **98,39%** | 31.427 | 84.617 | 148.021 | 0 + 1 | — | **264.066** (serial, −10,5%) | 0 / 0 |
| **59** | T3 (RF) | 75 / 4.647 | **98,39%** | 31.427 | 84.617 | 148.021 | 0 + 6 | — | **264.071** (serial, −10,5%) | 0 / 0 |
| **60** | T0 | 4.647 / 4.647 | 0,00% | 207.179 | 81.890 | — | — | — | **300.950** (parede) | 0 / 0 |
| **60** | T1 | 241 / 4.647 | **94,81%** | 40.080 | 81.890 | 151.683 | — | — | **273.653** (serial, −9,1%) | 0 / 0 |
| **60** | T2 (KNN) | 241 / 4.647 | **94,81%** | 40.080 | 81.890 | 151.683 | 0 + 2 | — | **273.655** (serial, −9,1%) | 0 / 0 |
| **60** | T3 (RF) | 241 / 4.647 | **94,81%** | 40.080 | 81.890 | 151.683 | 0 + 7 | — | **273.660** (serial, −9,1%) | 0 / 0 |
| **61** | T0 | 4.647 / 4.647 | 0,00% | 185.536 | 75.339 | — | — | — | **268.980** (parede) | 0 / 0 |
| **61** | T1 | 21 / 4.647 | **99,55%** | 375 | 75.339 | 132.832* | — | — | **208.546** (serial, −22,5%) | 0 / 0 |
| **61** | T2 (KNN) | 21 / 4.647 | **99,55%** | 375 | 75.339 | 132.832* | 0 + 1 | — | **208.547** (serial, −22,5%) | 0 / 0 |
| **61** | T3 (RF) | 21 / 4.647 | **99,55%** | 375 | 75.339 | 132.832* | 0 + 4 | — | **208.550** (serial, −22,5%) | 0 / 0 |
| **62** | T0 | 4.647 / 4.647 | 0,00% | 183.597 | 70.814 | — | — | — | **262.660** (parede) | 0 / 0 |
| **62** | T1 | 241 / 4.647 | **94,81%** | 31.710 | 70.814 | 29.207 | — | — | **131.731** (serial, −49,8%) | 0 / 0 |
| **62** | T2 (KNN) | 241 / 4.647 | **94,81%** | 31.710 | 70.814 | 29.207 | 0 + 1 | — | **131.732** (serial, −49,8%) | 0 / 0 |
| **62** | T3 (RF) | 241 / 4.647 | **94,81%** | 31.710 | 70.814 | 29.207 | 0 + 7 | — | **131.738** (serial, −49,8%) | 0 / 0 |
| **63** | T0 | 4.647 / 4.647 | 0,00% | 188.842 | 78.739 | — | — | — | **275.880** (parede) | 0 / 0 |
| **63** | T1 (fallback) | 4.647 / 4.647 | 0,00% | 188.842 | 78.739 | 32.639 | — | — | 300.220 (serial, +8,8%) | 0 / 0 |
| **63** | T2 (fallback) | 4.647 / 4.647 | 0,00% | 188.842 | 78.739 | 32.639 | 4 + 19 | — | 300.243 (serial, +8,8%) | 0 / 0 |
| **63** | T3 (fallback) | 4.647 / 4.647 | 0,00% | 188.842 | 78.739 | 32.639 | 4 + 56 | — | 300.280 (serial, +8,8%) | 0 / 0 |

*\*As posições 58 e 61 incluem a inicialização fria do estado `.dirts` na respectiva âncora de lote (`57` e `60`). Nas posições incrementais sem fallback (`59, 60, 62`), a economia líquida estimada foi de **9,1% a 49,8%**. Na posição `63`, o fallback de segurança (`selecao_invalida`) executou toda a suíte, acrescentando `+8,8%` pelo custo de tentativa da seleção.*

### RQ2 — Métodos concluídos sob orçamentos de 25%, 50% e 75% (cobertura comum 4/4 cenários)

| Posição (Ref. T0) | 25% (ms) — T0 / T1 / T2 / T3 | 50% (ms) — T0 / T1 / T2 / T3 | 75% (ms) — T0 / T1 / T2 / T3 | APFDc natural |
| --- | --- | --- | --- | --- |
| **58** (Ref. 57: 293.180 ms) | 73.295 ms → 0 / 0 / 0 / 0 | 146.590 ms → **1.424** / 0 / 0 / 0 | 219.885 ms → **4.266** / 0 / 0 / 0 | Indefinido (`sem_falhas_na_populacao`) |
| **59** (Ref. 58: 288.780 ms) | 72.195 ms → 0 / 0 / 0 / 0 | 144.390 ms → **1.424** / 0 / 0 / 0 | 216.585 ms → **4.224** / 0 / 0 / 0 | Indefinido (`sem_falhas_na_populacao`) |
| **60** (Ref. 59: 294.900 ms) | 73.725 ms → 0 / 0 / 0 / 0 | 147.450 ms → **1.424** / 0 / 0 / 0 | 221.175 ms → **4.239** / 0 / 0 / 0 | Indefinido (`sem_falhas_na_populacao`) |
| **61** (Ref. 60: 300.950 ms) | 75.237 ms → 0 / 0 / 0 / 0 | 150.475 ms → **1.430** / 0 / 0 / 0 | 225.712 ms → **4.266** / **21 / 21 / 21** | Indefinido (`sem_falhas_na_populacao`) |
| **62** (Ref. 61: 268.980 ms) | 67.245 ms → 0 / 0 / 0 / 0 | 134.490 ms → **1.424** / **241 / 241 / 241** | 201.735 ms → **4.266** / **241 / 241 / 241** | Indefinido (`sem_falhas_na_populacao`) |
| **63** (Ref. 62: 262.660 ms) | 65.665 ms → 0 / 0 / 0 / 0 | 131.330 ms → 1.424 / **2.839** / 1.719 / 1.278 | 196.995 ms → **4.224** / 2.845 / 3.926 / 3.301 | Indefinido (`sem_falhas_na_populacao`) |

- **Bloco separado de validação técnica (posição 50, ref. 49: `293.900 ms`):** redução de `91,13%` (`412 / 4.646` métodos elegíveis), `selection = 78.575 ms`, tempo total estimado `257,0 s` vs. `292,5 s` em T0 (`−12,1%`); em 75% (`220.425 ms`), `T0 = 4.265`, `T1 = 410`, `T2 = 320`, `T3 = 332` métodos concluídos.
- **Evidência auxiliar sintética (separada):** 4 mutantes na revisão 50 (`d2c0e7a:evidencias/KAN-19/avaliacao-expansao50.json`, `3/4` detectados por `T0–T3` e `1/4` indeterminado), mantida fora do oráculo natural T0.

## 3. Reprodução, insumos auditáveis e verificação

### Insumos auditáveis com SHA-256

- **Janela consecutiva `57–60` (KAN-29):** versionada em [`insumos-t0-57-60/`](insumos-t0-57-60/) com manifesto [`insumos-t0-57-60/manifesto-insumos.json`](insumos-t0-57-60/manifesto-insumos.json) (SHA-256 dos arquivos duráveis e brutos em `local/t0-57-60/`).
- **Janela consecutiva `61–63` (KAN-29, Lote 05):** versionada em [`insumos-t0-61-63/`](insumos-t0-61-63/) com manifesto [`insumos-t0-61-63/manifesto-insumos.json`](insumos-t0-61-63/manifesto-insumos.json) (SHA-256 dos arquivos duráveis e brutos em `local/t0-61-63/`).
- **Bloco técnico `49–50` (KAN-28 integrada na `main`):** utiliza os insumos duráveis [`../KAN-28/insumos-rodada-v1/`](../KAN-28/insumos-rodada-v1/) (verificados por SHA-256) ou uma coleta equivalente gerada por `coletar_t0_janela.py --posicoes 49 50`.

### Verificação determinística imediata (sem Docker, gerando `consolidado-58-63`)

Com dependências Python em `evidencias/MUTACAO/modelos/local/deps`:

```powershell
$python = "$env:USERPROFILE/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
$env:PYTHONPATH = "$PWD/evidencias/MUTACAO/modelos/local/deps"
& $python -B evidencias/KAN-29/consolidar.py evidencias/KAN-29/insumos-t0-57-60 --extra-t0-dir evidencias/KAN-29/insumos-t0-61-63 --t0-49-50-dir evidencias/KAN-28/insumos-rodada-v1 --ate-lote 05 --work-dir evidencias/KAN-29/local/consolidado-58-63-check --saida evidencias/KAN-29/local/consolidado-58-63-check/consolidado.json
& $python -B -m unittest discover -s evidencias/KAN-29 -v
```

### Coleta física completa do zero (Docker)

Com a imagem `test-prioritization/commons-lang:kan13`, clone bare `../KAN-10-upstream.git`, JARs JUnit Platform 1.13.4 e dependências Python em `evidencias/MUTACAO/modelos/local/deps`:

```powershell
$python = "$env:USERPROFILE/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
$env:PYTHONPATH = "$PWD/evidencias/MUTACAO/modelos/local/deps"
& $python -B evidencias/KAN-29/coletar_t0_janela.py t0-57-60-nova --posicoes 57 58 59 60
& $python -B evidencias/KAN-29/coletar_t0_janela.py t0-61-63-nova --posicoes 61 62 63
& $python -B evidencias/KAN-29/coletar_t0_janela.py t0-49-50-nova --posicoes 49 50
& $python -B evidencias/KAN-29/consolidar.py evidencias/KAN-29/local/t0-57-60-nova --extra-t0-dir evidencias/KAN-29/local/t0-61-63-nova --t0-49-50-dir evidencias/KAN-29/local/t0-49-50-nova --ate-lote 05 --work-dir evidencias/KAN-29/local/consolidado-nova --saida evidencias/KAN-29/local/consolidado-nova/consolidado.json
& $python -B -m unittest discover -s evidencias/KAN-29 -v
```
