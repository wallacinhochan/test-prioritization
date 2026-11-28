# KAN-18 — Lote 06 (posições 65 a 74)

A coleta amplia a materialização do T1 experimental DIRTS + expansão direta para as **10 posições consecutivas `65..74`** (âncora na posição **64**), fechando sem lacunas todo o intervalo contínuo **`58..75`** e preservando intactos os cinco lotes congelados anteriores e o holdout `96`. [KAN-18](https://cin-team-test-prioritization.atlassian.net/browse/KAN-18) · [Lote 05](entrega-lote-05.md) · [Disponibilidade acumulada](congelado-expansao-lote-06/disponibilidade.csv)

| Papel | Posição | SHA |
|---|---:|---|
| Âncora | 64 | `f5c9f68475633f8b235f45710ea8116fa7681c1f` |
| Alvo | 65 | `8646304c52e8eeaf673457de4180dd721887447a` |
| Alvo | 66 | `b77073c2ac343f3c7521c62df4a8ee71f26128ac` |
| Alvo | 67 | `728e570076d7b75c27c0eb42e72c68295186aca3` |
| Alvo | 68 | `3939c0a7996d905133ecde580084b0b59f6be52c` |
| Alvo | 69 | `7d14157cba192545070441186f3ea060955161d3` |
| Alvo | 70 | `290859fefa557346f04936318b2057795a1ea4a1` |
| Alvo | 71 | `d71293a58e209ddc3b3a893dfd2d37cc77349df6` |
| Alvo | 72 | `bbfe331ea832a1f98809c9f5c058369e61b3af74` |
| Alvo | 73 | `2703e48c9bc1b3a139d2864e141c182dfa9abfd5` |
| Alvo | 74 | `9167659d8eec4323d569cebd39381235c098c901` |

## Resultados do Lote 06

| Posição | Continuidade | Candidatos | DIRTS puro | DIRTS + expansão | Fallback | Overhead de seleção |
|---:|---|---:|---:|---:|---|---:|
| 65 | `incremental` | 4.658 | 21 | 21 | `false` | 128.895 ms* |
| 66 | `incremental` | 4.658 | 0 | 1.266 | `false` | 27.204 ms |
| 67 | `incremental` | 4.658 | 0 | 56 | `false` | 28.911 ms |
| 68 | `incremental` | 4.658 | 140 | 171 | `false` | 28.554 ms |
| 69 | `fallback` | 4.658 | — | 4.658 | `true` (`diff_nao_suportado`) | 15.180 ms |
| 70 | `reconstruido` | 4.658 | 0 | 241 | `false` | 76.763 ms |
| 71 | `fallback` | 4.658 | — | 4.658 | `true` (`diff_nao_suportado`) | 15.921 ms |
| 72 | `fallback` | 4.658 | — | 4.658 | `true` (`diff_nao_suportado`) | 15.437 ms |
| 73 | `fallback` | 4.658 | — | 4.658 | `true` (`diff_nao_suportado`) | 15.787 ms |
| 74 | `fallback` | 4.658 | — | 4.658 | `true` (`diff_nao_suportado`) | 15.576 ms |
| **Total Lote 06** | — | **46.580** | **161** | **25.045** | **5 fallbacks** | **368.228 ms** |

*\*Na posição 65, o custo de seleção inclui a inicialização do estado `.dirts` na âncora 64. Nas posições `66`, `67` e `70`, o DIRTS puro retornou zero e a expansão por dependências diretas recuperou `1.266`, `56` e `241` métodos em `27–29 ms` (em regime incremental) e `76,8 ms` (em reconstrução após o fallback `changes.xml` da posição `69`). As posições `69` (`changes.xml`) e `71–74` (workflows CI / `.asf.yaml` / relatório HTML) acionaram corretamente `diff_nao_suportado`.*

## Acumulado nos 100 commits (Lotes v1 + 02 + 03 + 04 + 05 + 06)

- **Disponíveis (T1 congelado):** **31 de 100 SHAs** (`69` lacunas explicitadas em [disponibilidade.csv](congelado-expansao-lote-06/disponibilidade.csv)), com todo o trecho **`58..75`** contíguo sem lacunas.
- **Linhas acumuladas:** `144.375` em `selection.csv`, `40.891` em `rankings.csv`, `31` em `overhead.csv` (**22 com custo de seleção medido**, 9 com custo desconhecido).
- **Holdout 96:** preservado fechado (`rotulos_lidos = false`).
- **Determinismo e integridade:** duas exportações consecutivas a partir de `evidencias/KAN-18/local/kan29-65-74` produziram o mesmo SHA-256 do manifesto (`12ea60e4226b457a2f985438f527a864dd76c76682802dcc4e8e275407d664c0`). Os verificadores `verificar-lote06.py`, `verificar-lote05.py` e `verificar-kan29.py` confirmaram que os cinco lotes anteriores permaneceram byte a byte inalterados.

## Reprodução

Na raiz do repositório, com Docker Linux (`test-prioritization/commons-lang:kan18-dirts`, `sha256:e575b64a339b089d4dc7eedf0d3508422cfe5b21b2404e250212eee9277ffdc1`) e `../KAN-10-upstream.git`:

```powershell
$python = "$env:USERPROFILE/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
$d = 'evidencias/KAN-18'
& $python -B "$d/preparar-lote06.py" ../KAN-10-upstream.git "$d/local/kan29-65-74-novo"
& $python -B "$d/exportar-lote06.py" "$d/local/kan29-65-74-novo" ../KAN-10-upstream.git "$d/local/kan29-65-74-exportado"
& $python -B "$d/verificar-lote06.py" $d
& $python -B "$d/verificar-lote05.py" $d
& $python -B "$d/verificar-kan29.py" $d
```
