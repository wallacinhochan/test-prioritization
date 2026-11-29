# Resultados da campanha final para revisão

## Inventário e recorte de inferência

O inventário KAN-29 fecha 100 posições, com **99 T0 completos**, **99 rankings T1 elegíveis nesta rodada** e **50 rankings em cada um de T2 e T3**. A posição 96 fica reservada e fora das entradas do replay, embora sua seleção original esteja no inventário T1 histórico de 100 SHAs. Os rankings aprendidos cobrem as 49 posições primárias (51–100, exceto 96) e a validação 50. As posições 1–45 entram no inventário T0/T1. As posições 46–50 formam o bloco de validação. [Manifesto da análise](manifesto-campanha-final.json) · [Inventário produtor integrado no PR #35](../KAN-29/inventario-final-t0-1-45.json)

A posição **26** tem uma falha natural confirmada na suíte T0 completa. Entre 59.452 invocações, houve uma falha, zero erros e 13 skips. Maven, XML e rastro reconciliam a falha, sem lacunas registradas. A posição é de inventário, fora do recorte de inferência T0–T3 e da validação. O desfecho natural pertence a essa tentativa T0. Os rótulos sintéticos usados no treino têm origem própria. [Resumo reconciliado da posição 26](../KAN-29/insumos-t0-fila-025-027/pos-026/derivados/resumo.json)

## RQ1 — Redução, tempo e falhas retidas

A população T1–T3 diminuiu em **18/49** SHAs primários, com redução mediana de 0% e máxima de 99,91%. Nos 46 pares de tempo calculáveis por cenário, a estimativa serial ficou abaixo da parede de T0 nos mesmos **15/46** SHAs. A diferença de T1 variou de −54,07% a +118,87%.

| Cenário | Pares com estimativa inferior à parede T0 | Diferença relativa mediana |
| --- | ---: | ---: |
| T1 | 15/46 | +3,02% |
| T2 | 15/46 | +3,04% |
| T3 | 15/46 | +3,06% |

O replay soma preparo Modelo B, execução e overhead aplicável. O treino tem registro separado. Os tempos usam relógios distintos: parede medida para T0 e estimativa serial para T1–T3. Em **64, 75 e 100**, a presença de ranking permite calcular redução, mas falta o custo de seleção comparável. Os pilotos de 64 mediram chamadas isoladas, 75 usou inventário pronto e omitiu fases, e 100 omitiu startup, preparo e descoberta do fallback POM. O total seletivo e os orçamentos seletivos ficam indisponíveis nessas posições. [Auditoria de custos KAN-18](../KAN-18/auditoria-custos-selecao.md)

Os **49 T0 primários** registraram zero falhas naturais. A contagem observada é zero e a proporção de retenção é indefinida. A falha da posição 26 não entra nesse denominador.

## RQ2 — Progresso técnico e detecção

| Orçamento | Cobertura comum primária | Cobertura comum de validação | SHAs primários com pelo menos um método concluído em T0/T1/T2/T3 |
| --- | ---: | ---: | ---: |
| 25% | 46/49 | 1/5 | 0 / 0 / 0 / 0 |
| 50% | 46/49 | 1/5 | 46 / 33 / 33 / 33 |
| 75% | 46/49 | 1/5 | 46 / 40 / 40 / 40 |

A última coluna usa os 46 SHAs primários comuns a cada corte. Zero métodos concluídos em um corte válido descreve progresso. Nesses cortes, houve zero detecções, proporção indefinida, primeira falha não observada e curva de contagem em zero. Cortes indisponíveis preservam valores ausentes. O APFDc é indefinido nos 49 primários e em 50 por ausência de falhas na população comum. Em 46–49 falta a ordem necessária ao APFDc.

O corte técnico final foi **29/11/2026, 21:10:29 UTC**. Seleciona a tentativa T0 anterior comparável disponível antes desse corte global. A auditoria histórica de 28/11 comprovou 54 publicações retrospectivas e zero cortes históricos de decisão por SHA. O bloco histórico final continua com zero linhas de ranking T2/T3 e zero prefixos comparáveis para os 49 primários e cinco de validação. [Auditoria histórica](../KAN-29/auditoria-disponibilidade-historica.md)

## Replay sintético histórico

Em uma rodada separada, o T1 histórico preservou **18/18** mutantes detectados por T0 entre 20 avaliados. Dois ficaram indeterminados. O resultado mede preservação no replay sintético e usa seu próprio denominador. [Fonte do replay histórico](../MUTACAO/t1/README.md)

## Reprodução

O snapshot gzip final embute o inventário verificado por SHA e as métricas derivadas, sem logs, dados brutos ou conteúdo de rótulos. O [manifesto](manifesto-campanha-final.json) vincula o consolidado, o inventário produtor e o resumo reconciliado da posição 26 por SHA-256. O CSV reproduz as 1.296 linhas dos blocos técnico e histórico, com lacunas, métricas e curvas. As posições de inventário fora do replay aparecem em `inventory_100` no snapshot.

```powershell
$out = Join-Path ([System.IO.Path]::GetTempPath()) 'kan30-campanha-final.csv'
python -B evidencias/KAN-30/exportar_campanha.py evidencias/KAN-30/consolidado-final.json.gz evidencias/KAN-30/manifesto-campanha-final.json $out
```

As fotografias [58–63](tabelas-58-63.md) e [lote 10 de 28/11](campanha-lote-10.md) mantêm seus próprios recortes e custos registrados. O parecer do grupo segue pendente.
