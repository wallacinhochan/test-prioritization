# KAN-18 — Lote 07 (posições 76 a 85)

A coleta amplia a materialização do T1 experimental DIRTS + expansão direta para as **10 posições consecutivas `76..85`** (âncora na posição **75**), fechando sem lacunas todo o intervalo contínuo **`58..85`** (28 commits seguidos) e elevando a cobertura congelada de `31/100` para **`41/100` SHAs**, preservando intactos os seis lotes congelados anteriores e o holdout `96`. [KAN-18](https://cin-team-test-prioritization.atlassian.net/browse/KAN-18) · [Lote 06](entrega-lote-06.md) · [Disponibilidade acumulada](congelado-expansao-lote-07/disponibilidade.csv)

| Papel | Posição | SHA |
|---|---:|---|
| Âncora | 75 | `bfcaa941b0849956972517c8559c0827c8fe5386` |
| Alvo | 76 | `1ac4de078eb54c20c323d7a8ea439d15429cd293` |
| Alvo | 77 | `ce2ba7b282608da952d97eada2747ff00d13d14f` |
| Alvo | 78 | `d1411b643441c2907fcd87a439fb57f6ca85aef2` |
| Alvo | 79 | `02eb913afe55705d7cc5c1a742bb562ffb6af9ef` |
| Alvo | 80 | `7a94b882fc4bcf32f9ca02f60440499ae4d75d9d` |
| Alvo | 81 | `ba85f5e5b3e98234fa0cf22f2155bf41466c10f5` |
| Alvo | 82 | `c9ff6aa444da6041e305c0203946864ebd41c3f8` |
| Alvo | 83 | `d8c946e0d5940fac9b30bc5b392602855c81682d` |
| Alvo | 84 | `29b8ed519dee4eaf54205c9b7788b3cd10fa1db3` |
| Alvo | 85 | `e708ab9b6c888e243ee72d0e68327ae713de3235` |

## Resultados do Lote 07

| Posição | Continuidade | Candidatos | DIRTS puro | DIRTS + expansão | Fallback | Overhead de seleção |
|---:|---|---:|---:|---:|---|---:|
| 76 | `incremental` | 4.660 | 8 | 8 | `false` | 130.096 ms* |
| 77 | `incremental` | 4.662 | 131 | 131 | `false` | 37.280 ms |
| 78 | `fallback` | 4.662 | — | 4.662 | `true` (`diff_nao_suportado`) | 15.594 ms |
| 79 | `fallback` | 4.662 | — | 4.662 | `true` (`diff_nao_suportado`) | 22.406 ms |
| 80 | `fallback` | 4.662 | — | 4.662 | `true` (`diff_nao_suportado`) | 16.717 ms |
| 81 | `fallback` | 4.662 | — | 4.662 | `true` (`diff_nao_suportado`) | 16.343 ms |
| 82 | `fallback` | 4.662 | — | 4.662 | `true` (`diff_nao_suportado`) | 16.044 ms |
| 83 | `fallback` | 4.662 | — | 4.662 | `true` (`diff_nao_suportado`) | 15.236 ms |
| 84 | `reconstruido` | 4.662 | 0 | 242 | `false` | 74.580 ms |
| 85 | `fallback` | 4.662 | — | 4.662 | `true` (`diff_nao_suportado`) | 15.701 ms |
| **Total Lote 07** | — | **46.618** | **139** | **33.015** | **7 fallbacks** | **359.997 ms** |

*\*Na posição 76, o custo de seleção inclui a inicialização do estado `.dirts` na âncora 75. As posições `76` (`FastDateParser_TimeZoneStrategyTest`) e `77` (`StopWatch` + `StopWatchTest`) selecionaram `8` e `131` métodos incrementalmente (reduções de `99,83%` e `97,19%`). Na posição `84` (`TimeZones.java`), após reconstrução do estado `.dirts`, o DIRTS puro retornou zero e a expansão por dependências diretas recuperou `242` métodos em `74.580 ms` (redução de `94,81%`). As posições `78–83` e `85` (`changes.xml`, `pom.xml`, workflow CI e `CONTRIBUTING.md`) acionaram corretamente `diff_nao_suportado`.*

## Acumulado nos 100 commits (Lotes v1 + 02 + 03 + 04 + 05 + 06 + 07)

- **Disponíveis (T1 congelado):** **41 de 100 SHAs** (`59` lacunas explicitadas em [disponibilidade.csv](congelado-expansao-lote-07/disponibilidade.csv)), com todo o trecho **`58..85`** contíguo sem lacunas.
- **Linhas acumuladas:** `190.993` em `selection.csv`, `73.906` em `rankings.csv`, `41` em `overhead.csv` (**32 com custo de seleção medido**, 9 com custo desconhecido).
- **Holdout 96:** preservado fechado (`rotulos_lidos = false`).
- **Determinismo e integridade:** duas exportações consecutivas a partir de `evidencias/KAN-18/local/kan29-76-85` produziram o mesmo SHA-256 do manifesto (`04c632571ebaf22c4045438db2d65ffeb17f94eb88349af35d377762aa34ce2b`). Os verificadores `verificar-lote07.py`, `verificar-lote06.py`, `verificar-lote05.py` e `verificar-kan29.py` confirmaram que os seis lotes anteriores permaneceram byte a byte inalterados.

## Reprodução

Na raiz do repositório, com Docker Linux (`test-prioritization/commons-lang:kan18-dirts`, `sha256:e575b64a339b089d4dc7eedf0d3508422cfe5b21b2404e250212eee9277ffdc1`) e `../KAN-10-upstream.git`:

```powershell
$python = "$env:USERPROFILE/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
$d = 'evidencias/KAN-18'
& $python -B "$d/preparar-lote07.py" ../KAN-10-upstream.git "$d/local/kan29-76-85-novo"
& $python -B "$d/exportar-lote07.py" "$d/local/kan29-76-85-novo" ../KAN-10-upstream.git "$d/local/kan29-76-85-exportado"
& $python -B "$d/verificar-lote07.py" $d
& $python -B "$d/verificar-lote06.py" $d
& $python -B "$d/verificar-lote05.py" $d
& $python -B "$d/verificar-kan29.py" $d
```
