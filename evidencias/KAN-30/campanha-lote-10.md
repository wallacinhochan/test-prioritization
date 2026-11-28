# Campanha ponderada KAN-29 — síntese para revisão

Fonte KAN-29 em `fdffc77:evidencias/KAN-29/resultado-campanha-lote-10.json`. Consolidado verificado com SHA-256 `378ebfdd14bdb006145bb7a6860619aef0d236084122e159c05b90071c405b20`. O corte técnico é 28/11/2026 às 19h43min43s em Fortaleza. T3 usa RF ponderada na campanha e conserva o baseline congelado na validação 50. A [fotografia 58–63](tabelas-58-63.md) mantém seu consolidado e sua modelagem próprios.

## Replay técnico

**RQ1.** Entre 49 SHAs primários, a seleção compartilhada reduziu a quantidade de métodos elegíveis em 18/49, com máximo de 99,91% e mediana de 0% no conjunto. O tempo total tem 46 pares calculáveis por cenário. T1–T3 ficaram abaixo de T0 nos mesmos 15/46 pares. A mediana da diferença relativa foi +3,02%, +3,04% e +3,07%, respectivamente. Para T1, a variação foi de −54,07% a +118,87%. A comparação usa parede observada em T0 e estimativa serial em T1–T3 com preparo Modelo B. O overhead de seleção e execução compõe o balanço de T1. Features e inferência entram no tempo de T2/T3, e o treino é registrado separadamente. O T0 completo de cada um dos 49 SHAs primários registrou zero métodos falhos. A proporção de retenção é indefinida.

**RQ2.** A cobertura comum é 46/49 SHAs primários em cada orçamento. As posições 64, 75 e 100 têm lacuna de custo de seleção em T1–T3. Na validação, a cobertura comum é 1/5 em cada orçamento, somente a posição 50. As lacunas de 46–49 incluem referência T0 indisponível ou startup indisponível, conforme cenário e SHA.

| Limite | SHAs com algum método concluído no prefixo T0/T1/T2/T3, interseção primária |
| --- | --- |
| 25% | 0/0/0/0 de 46 |
| 50% | 46/33/33/33 de 46 |
| 75% | 46/40/40/40 de 46 |

A tabela mede progresso do prefixo. Em cortes válidos, a contagem de falhas detectadas é zero, a proporção é indefinida e a primeira falha está como não observada. As curvas de contagem ficam no zero. Cortes indisponíveis têm contagem, proporção, tempo e curva ausentes. O denominador natural zero impede concluir qual ordenação antecipa falhas.

**APFDc.** Indefinido nos 49 SHAs primários e na posição 50 por ausência de falhas na população comum. Nas outras quatro posições de validação há ordem indisponível para o cálculo. Falhas retidas e excluídas são ambas zero onde o oráculo e a população estão disponíveis. A métrica compara apenas T1–T3 sobre a seleção compartilhada e requer custo e ordem completos.

## Disponibilidade histórica

A auditoria histórica em `e60b12b` comprovou **54 publicações retrospectivas de T0**. Os registros indicam quando os insumos já estavam publicados. A auditoria encontrou **zero cortes históricos de decisão por SHA**. T2 e T3 seguem com zero linhas de ranking histórico, pois falta comprovar a disponibilidade dos rótulos antes de decisões específicas. Em 25%, 50% e 75%, há zero prefixos históricos comparáveis em **49 SHAs primários e cinco de validação**. [Auditoria KAN-29, PR #31](https://github.com/wallacinhochan/test-prioritization/pull/31)

## Evidência sintética separada

Na revisão 50, T0–T3 observaram os mesmos três de quatro mutantes. Um ficou indeterminado. KNN e RF anteciparam dois primeiros postos observados e atrasaram um frente a T1. Os dois ganhos compartilham a assinatura dos primeiros detectores. Essa evidência descreve postos no replay de mutantes. [Fonte e lacunas por mutante](analise-provisoria.md)

Em uma rodada histórica de mutação separada, nas posições 15, 26, 42, 50 e 96, o T1 estático daquela rodada preservou **18/18 mutantes detectados por T0** entre 20 avaliados. Os outros dois, nas posições 50 e 96, permaneceram indeterminados e ficaram fora do denominador. O resultado descreve preservação no replay sintético histórico. O oráculo natural da campanha ponderada tem denominador zero. [Replay histórico de mutantes](https://github.com/wallacinhochan/test-prioritization/blob/2cc567b/evidencias/MUTACAO/t1/README.md#resultado-final-com-a-posi%C3%A7%C3%A3o-96)

A posição 96 fica excluída desta rodada primária. A avaliação histórica separada ocorreu após congelamento. [Registro histórico](../MUTACAO/t1/README.md)

## Regeneração e trilha por SHA

O [snapshot derivado](consolidado-lote-10.json.gz) preserva os bytes do consolidado validado em `fdffc77`. Foi empacotado com gzip e `mtime=0`. O exportador descomprime o snapshot e confere o SHA-256 original e a cobertura contra o [manifesto KAN-29](../KAN-29/resultado-campanha-lote-10.json). Assim, os custos medidos de inferência e treino são reproduzidos a partir do registro arquivado.

Execute a partir da raiz de um checkout limpo, com Python 3:

```powershell
$out = Join-Path ([System.IO.Path]::GetTempPath()) 'kan30-campanha-lote10.csv'
python -B evidencias/KAN-30/exportar_campanha.py evidencias/KAN-30/consolidado-lote-10.json.gz evidencias/KAN-29/resultado-campanha-lote-10.json $out
```

O CSV tem 1.296 linhas com referências, custos, lacunas, denominadores, curvas, detecção e APFDc por bloco, SHA, cenário e orçamento. Campos vazios representam valores ausentes ou indefinidos conforme os estados e denominadores da mesma linha.

A campanha produtora e a auditoria histórica já foram integradas via PRs #30 e #31. O fechamento do inventário, a revisão científica e o aceite do roteiro pelo grupo seguem pendentes. [Manifesto da campanha integrado em d8548dd](https://github.com/wallacinhochan/test-prioritization/blob/d8548dd/evidencias/KAN-29/resultado-campanha-lote-10.json) · [Auditoria integrada em 2cc567b](https://github.com/wallacinhochan/test-prioritization/blob/2cc567b/evidencias/KAN-29/auditoria-disponibilidade-historica.md)
