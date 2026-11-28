# KAN-18 — Lotes 08, 09 e 10 (fechamento completo de `46..100`)

Série final que fecha **100% das partições de validação (`46..50`) e avaliação (`51..100`)** no recorte de 100 commits da `KAN-10` — todos os **55 commits consecutivos (`46..100`)** agora possuem seleção `T1` congelada e rastreável sem lacunas, elevando o acumulado de `41/100` para **`61/100` SHAs** (**`52` com custo de seleção medido**, `39` lacunas concentradas exclusivamente no trecho de treino `1..45`). O holdout `96` permaneceu fechado (`rotulos_lidos = false`). [KAN-18](https://cin-team-test-prioritization.atlassian.net/browse/KAN-18) · [Lote 07](entrega-lote-07.md) · [Disponibilidade final](congelado-expansao-lote-10/disponibilidade.csv)

## Lote 08 (`86..95`, âncora `85`, commit `bd22a9735ea5f424bec047d86cf602236507ba3b`)

- **Manifesto SHA-256 (determinístico 2/2):** `04e2f60e1ccb1aafe20f6566f05398d110b48d0c9a3fc1ea5fac8b0fb255f8d7`

| Posição | SHA | Continuidade | Candidatos | DIRTS puro | DIRTS + expansão | Fallback | Overhead de seleção |
|---:|---|---|---:|---:|---:|---|---:|
| 86 | `52d1b7bfdfe22fa8ff0e9f0c8a6a7b6a70f3ab69` | `fallback` | 4.662 | — | 4.662 | `true` (`diff_nao_suportado`) | 114.081 ms* |
| 87 | `a5314fc71808ff0d3cbcb62fecdb326d662e80ca` | `reconstruido` | 4.662 | 234 | 234 | `false` | 88.133 ms |
| 88 | `527f3553a448d467d52bc0aa2c9200acdbc2df69` | `fallback` | 4.662 | — | 4.662 | `true` (`diff_nao_suportado`) | 15.807 ms |
| 89 | `1db7018dacb53c5baf1b2c62d7a00f26d30115d5` | `fallback` | 4.662 | — | 4.662 | `true` (`diff_nao_suportado`) | 16.632 ms |
| 90 | `2b254908077f7fab15d90b6c9e97cd3b74e39adf` | `fallback` | 4.662 | — | 4.662 | `true` (`diff_nao_suportado`) | 15.709 ms |
| 91 | `8d5bc8725969e74be836b1acf6907ae15865c9d5` | `fallback` | 4.662 | — | 4.662 | `true` (`diff_nao_suportado`) | 15.676 ms |
| 92 | `7e7225be94ae9042157126b4e98e20bbd6531c13` | `fallback` | 4.662 | — | 4.662 | `true` (`diff_nao_suportado`) | 16.138 ms |
| 93 | `205d7d0b356c78828fee1d25a65ae120cced829b` | `fallback` | 4.662 | — | 4.662 | `true` (`diff_nao_suportado`) | 16.414 ms |
| 94 | `d631b6c4875c428230d6eb606fa982e36b38fff9` | `fallback` | 4.662 | — | 4.662 | `true` (`diff_nao_suportado`) | 17.163 ms |
| 95 | `0cebd847c3ce33c634050fb02c307acb106e0b55` | `fallback` | 4.662 | — | 4.662 | `true` (`diff_nao_suportado`) | 16.419 ms |

## Lote 09 (`51..57`, âncora `50`, commit `d75541d3dd14d47225465ab3fa063156c3fdbe15`)

- **Manifesto SHA-256 (determinístico 2/2):** `b83cd6945d1ba706df249470970a70cc565ed59aa19fa3639ebad3bd57c3bb93`

| Posição | SHA | Continuidade | Candidatos | DIRTS puro | DIRTS + expansão | Fallback | Overhead de seleção |
|---:|---|---|---:|---:|---:|---|---:|
| 51 | `428489af7e7f2c42ccc516ecc697330add8acc0e` | `fallback` | 4.657 | — | 4.657 | `true` (`diff_nao_suportado`) | 114.491 ms* |
| 52 | `d9bda444238e7d7d29a36e6a8d52c2e434be6f9c` | `fallback` | 4.657 | — | 4.657 | `true` (`diff_nao_suportado`) | 17.350 ms |
| 53 | `8b6fdad38981e362bd0d2aff36558bc262d188f7` | `fallback` | 4.657 | — | 4.657 | `true` (`diff_nao_suportado`) | 16.607 ms |
| 54 | `f4762c32fd8f0506a81ae1e9b49a494c77840922` | `reconstruido` | 4.657 | 0 | 365 | `false` | 81.913 ms |
| 55 | `2d86acde41006cf76aa4aa0d9989d260ef9e6ca8` | `fallback` | 4.657 | — | 4.657 | `true` (`diff_nao_suportado`) | 17.306 ms |
| 56 | `8eebf393331eb190e412fa236b9a799f875527c3` | `fallback` | 4.657 | — | 4.657 | `true` (`diff_nao_suportado`) | 18.277 ms |
| 57 | `1e3629c6ef9d4dd1d96327254bb88e62fd2f4aac` | `fallback` | 4.657 | — | 4.657 | `true` (`diff_nao_suportado`) | 17.382 ms |

## Lote 10 (`97..99`, âncora `96`)

- **Manifesto SHA-256 (determinístico 2/2):** `b98a94fec3ddcf34c961326c44fb7d428493820a6aac8cf1a1da6dd31c78bbbb`

| Posição | SHA | Continuidade | Candidatos | DIRTS puro | DIRTS + expansão | Fallback | Overhead de seleção |
|---:|---|---|---:|---:|---:|---|---:|
| 97 | `3d673ad82c2cdc67c12cc517a4f334fd84fe2e3b` | `incremental` | 4.663 | 0 | 112 | `false` | 142.663 ms* |
| 98 | `ffc86e432bba72d9d54f09dd3f74b6cdb3c9198d` | `fallback` | 4.663 | — | 4.663 | `true` (`diff_nao_suportado`) | 17.565 ms |
| 99 | `626e7e93aea200e6910be5597ac30de602649745` | `fallback` | 4.663 | — | 4.663 | `true` (`diff_nao_suportado`) | 16.794 ms |

*\*A primeira posição de cada lote inclui a inicialização na respectiva âncora. A posição `96` atuou exclusivamente como árvore fonte para o corte da posição `97`, sem nenhuma execução de testes ou leitura de rótulos (`rotulos_lidos = false`). Nas posições `54` (`SystemUtils.java`) e `97` (`TypeUtils.java`), o DIRTS puro retornou zero e a expansão por dependências diretas recuperou `365` e `112` métodos.*

## Acumulado nos 100 commits (Lotes v1 + 02..10)

- **Disponíveis (T1 congelado):** **61 de 100 SHAs** — **`55/55` (100%) de toda a janela `46..100`** (validação e avaliação completas), restando `39` lacunas apenas no trecho histórico de treino (`1..45`).
- **Linhas acumuladas:** `284.201` em `selection.csv`, `153.843` em `rankings.csv`, `61` em `overhead.csv` (**52 com custo de seleção medido**, 9 com custo desconhecido).
- **Verificadores e determinismo:** `verificar-lote10.py`, `verificar-lote07.py`, `verificar-lote06.py`, `verificar-lote05.py` e `verificar-kan29.py` aprovados, preservando todos os lotes anteriores byte a byte.

## Reprodução

```powershell
$python = "$env:USERPROFILE/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
$d = 'evidencias/KAN-18'
& $python -B "$d/preparar-lotes-08-10.py" 08 ../KAN-10-upstream.git "$d/local/kan29-86-95-novo"
& $python -B "$d/exportar-lotes-08-10.py" 08 "$d/local/kan29-86-95-novo" ../KAN-10-upstream.git "$d/local/lote08-novo"
& $python -B "$d/preparar-lotes-08-10.py" 09 ../KAN-10-upstream.git "$d/local/kan29-51-57-novo"
& $python -B "$d/exportar-lotes-08-10.py" 09 "$d/local/kan29-51-57-novo" ../KAN-10-upstream.git "$d/local/lote09-novo" --commit-lote08 <COMMIT_08>
& $python -B "$d/preparar-lotes-08-10.py" 10 ../KAN-10-upstream.git "$d/local/kan29-97-99-novo"
& $python -B "$d/exportar-lotes-08-10.py" 10 "$d/local/kan29-97-99-novo" ../KAN-10-upstream.git "$d/local/lote10-novo" --commit-lote08 <COMMIT_08> --commit-lote09 <COMMIT_09>
& $python -B "$d/verificar-lote10.py" $d
```
