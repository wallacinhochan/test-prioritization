# Relatório científico provisório

## Objetivo e desenho

Investigar em Apache Commons Lang o trade-off entre reduzir a suíte e preservar detecção e o efeito de reordenar a seleção quando o tempo é limitado. A RQ1 trata de tempo, redução, detecção e overhead. A RQ2 trata de feedback sob limites iguais de tempo. O método de teste é a unidade e o SHA é a unidade do pareamento. T0 é a suíte completa, T1 é a seleção em ordem de referência, T2 usa KNN e T3 usa Random Forest. O protocolo define os recortes cronológicos e o contrato KAN-15 0.1.0 governa as junções por SHA e método. [Protocolo aprovado](https://docs.google.com/document/d/13vJhblJTfYqXugi6Vey-nF3gxNk_Um_n/edit) · [Contrato KAN-15](https://cin-team-test-prioritization.atlassian.net/browse/KAN-15) · [Critérios KAN-32](https://cin-team-test-prioritization.atlassian.net/browse/KAN-32)

## Coleta, processamento e auditoria das fontes

Os comandos Git abaixo podem ser executados neste worktree para localizar as fontes versionadas no repositório compartilhado. Os comandos de reprodução nos READMEs devem ser executados no checkout do produtor, fixado na revisão correspondente, com os pré-requisitos e caminhos de saída indicados. A reprodução do relatório completo usa os manifestos duráveis KAN-28 (`4ac2a12`) e KAN-29 (`8a7ded1`), condicionados à integração dos PRs #12 e #13.

| Fonte Git e arquivo | Evidência auditada e condição de uso |
|---|---|
| `670381c:evidencias/KAN-18/veredito-operacional.md`, `767f08b:evidencias/KAN-18/entrega-kan29-04.md` e `9b309af:evidencias/KAN-18/entrega-lote-05.md` (PR #14) | Piloto do DIRTS em 49–50, replay de mutantes em 26 e 50 e decisão experimental pela expansão direta. Os cinco lotes congelados (`ef57715`, `41a22e3`, `ba7f204`, `767f08b` integrados na `main` + Lote 05 `9b309af` em revisão no PR #14) fixam seleção, ranking T1 e custo medido para **21 de 100 posições** (`79` lacunas; `12` custos medidos; `1` fallback seguro `selecao_invalida` na posição `63`). A posição `96` fica fora dos insumos de análise desta rodada. |
| `d2c0e7a:evidencias/KAN-19/avaliacao-expansao50.json` | Replay sintético auxiliar da revisão 50, sobre rankings congelados em `a06d381`. Os hashes, IDs e postos antecedem a junção aos rótulos. O pacote versionado tem hash de rótulos-fonte diferente do resumo histórico. Mantido estritamente separado do oráculo natural T0. A síntese por mutante está na [análise](../KAN-30/analise-provisoria.md). |
| `edf1259:evidencias/KAN-22/validacao-dirts.json` e `0a1dc10:evidencias/KAN-22/validacao-dirts-lote-04.json` (PR #11) | Três features de assinatura reproduzem 416 vetores da revisão 50. O treino congelado tem 524 alvos conhecidos, 181 positivos, em 15, 26 e 42 (sem balanceamento). Reconciliação com o Lote 04 (`58–60`) concluída preservando `validacao-dirts.json` byte a byte. O exercício histórico estrito com disponibilidade vazia segue com zero rankings históricos. A posição 96 figura somente na cronologia dessa fonte. |
| `4ac2a12:evidencias/KAN-28/validacao-fisica-50.json` e `evidencias/KAN-28/insumos-rodada-v1/manifesto-insumos.json` (PR #12) | Validação física em 6 execuções seriais Docker (`kan13`, UTC, `1fork`) nas posições 49 e 50 (`t0-49`, `t0-50`, `t1-surefire-50`, `t1/t2/t3-ordenado-50`), com 100% de reconciliação (`59.953` casos em T0; `51.172` nos 416 métodos; `0` falhas naturais) e insumos duráveis verificados por SHA-256 com regeneração ponta a ponta testada. Decisão: `adequada_com_restricoes_explicitas`, padronizando o **Modelo B de `startup`** (`plan_origin_mid_ms = prepare_ms + runner_init`, erro exato `Δ = 0` em `T0 @ 50%` vs. `+6` no Modelo A). |
| `8a7ded1:evidencias/KAN-29/consolidado-58-60.json` e `evidencias/KAN-29/insumos-t0-57-60/manifesto-insumos.json` (PR #13) | Primeira consolidação ponta a ponta `T0–T3` no contrato KAN-15 v0.1.0 com **Modelo B de `startup`** e insumos duráveis verificados por SHA-256 (`57–60` + `--t0-49-50-dir` do PR #12), reunindo `6/100` execuções T0 instrumentadas (`49, 50, 57, 58, 59, 60`, `0` falhas naturais, 100% reconciliadas) e `4/100` posições avaliadas sob `25%/50%/75%`: janela consecutiva principal (`58, 59, 60`, referências `57→58`, `58→59`, `59→60`) e bloco técnico separado (`50`, referência `49→50`). Em regime incremental (`59–60`), economia líquida estimada de `9,1%–10,5%` sobre T0 (`12,1%` em `50`); na posição `58` (inicialização fria `.dirts` = `370,4 s`), `+118,9%` sobre T0. Overhead ML (`T2/T3`) `< 0,01%` (`1–7 ms`). Nos orçamentos `25%/50%/75%`, preparo Maven frio (`~81–85 s`) + seleção dominam os cortes curtos. |
| `8bf6ebc:evidencias/KAN-25/README.md`, `evidencias/KAN-26/README.md` e `evidencias/KAN-27/README.md` | Fixture controlada e pacote oficial `scripts/metricas.py` validados (RQ1, RQ2 e APFDc) e agora exercitados também sobre os dados reais da consolidação KAN-29 (`8a7ded1`). |

## Campanha ponderada para revisão

A [síntese do lote 10](../KAN-30/campanha-lote-10.md) cobre 49 SHAs primários e cinco de validação. Em cada orçamento técnico, a cobertura conjunta é 46/49 e 1/5, respectivamente. O consolidado do lote 10 confirma zero falhas naturais em todos os 49 T0 primários. O APFDc é indefinido nas 49 posições por ausência de falhas na população selecionada. O exportador associa métricas, referências, custos, curvas e lacunas por SHA a um consolidado verificado. O PR produtor #30 da KAN-29 já foi integrado em `d8548dd`. O fechamento do inventário, a revisão da bibliografia e a revisão científica humana seguem pendentes. [Manifesto da campanha integrado em d8548dd](https://github.com/wallacinhochan/test-prioritization/blob/d8548dd/evidencias/KAN-29/resultado-campanha-lote-10.json)

## Auditoria de disponibilidade histórica

O commit `e60b12b` documenta 54 publicações retrospectivas de T0 e nenhum corte histórico de decisão por SHA. Cada publicação prova que a tentativa já estava disponível no instante registrado. Para escolher a referência T0 de um orçamento histórico, ainda é preciso comprovar que a publicação antecedeu a decisão daquele SHA. T2 e T3 seguem com zero linhas de ranking histórico por falta de evidência de liberação dos rótulos antes das decisões. Em cada orçamento de 25%, 50% e 75%, continuam sem prefixos históricos comparáveis os 49 SHAs primários e os cinco de validação. O JSON da auditoria mantém `cutoffs` vazio e o CSV registra o impacto por SHA e cenário. [Auditoria integrada em 2cc567b](https://github.com/wallacinhochan/test-prioritization/blob/2cc567b/evidencias/KAN-29/auditoria-disponibilidade-historica.md)

## Replay histórico de mutantes

Em uma rodada histórica de mutação separada, nas posições 15, 26, 42, 50 e 96, o T1 estático daquela rodada preservou **18/18 mutantes detectados por T0** entre 20 avaliados. Os outros dois, nas posições 50 e 96, permaneceram indeterminados e ficaram fora do denominador. O resultado descreve preservação no replay sintético histórico. O oráculo natural da campanha ponderada tem denominador zero. [Replay histórico de mutantes](https://github.com/wallacinhochan/test-prioritization/blob/2cc567b/evidencias/MUTACAO/t1/README.md#resultado-final-com-a-posi%C3%A7%C3%A3o-96)

## Estado da evidência em 959c7b2

A análise pareada consome a janela técnica 58–63 (6/100 posições principais) e documenta 50 (1/100) em bloco de calibração. O conjunto KAN-29 ampliado contém 52 resumos T0 em sete lotes, mais os dois T0 de calibração da KAN-28, contabilizando 54/100 posições com insumos T0. A cobertura de insumos é independente da cobertura pareada. O consolidado 58–63 usa apenas nove T0, incluindo suas âncoras, e fixa a disponibilidade experimental dos rótulos de treino. [Pacote KAN-29](../KAN-29/README.md) · [Calibração](../KAN-28/README.md)

A posição 96 fica excluída dos insumos, ajustes e resultados primários desta rodada. Seus rótulos ficaram fora desta auditoria. A avaliação histórica separada ocorreu após o congelamento (`cbb462b`), com liberação registrada em `6e97157` e replay publicado em `f4a9da2`. [Histórico do holdout](../MUTACAO/t1/README.md)

## Reprodução dos componentes

| Componente | Comando ou instrução no checkout produtor |
|---|---|
| Congelamento do treino KAN-18 | Seguir a seção Reprodução de `git show ba7f204:evidencias/KAN-18/entrega-treino-03.md`, com Docker Linux e tarballs das revisões e primeiros pais. |
| Avaliação sintética em 50 | `python -B evidencias/KAN-19/avaliar_expansao50.py` conforme o README em `d2c0e7a`. |
| Janela expansiva | `python -B evidencias/KAN-22/validar_dirts.py dirts-consumo` conforme o README em `edf1259`. |
| Simulação e métricas controladas | `python -B evidencias/KAN-23/simular.py evidencias/KAN-23/fixtures` no checkout KAN-23. Passar os mesmos dados e o JSON gerado ao CLI `python -B evidencias/KAN-25/metricas.py <dados> <replay.json>` em `8bf6ebc`. |
| Piloto físico | Seguir a seção do piloto em `git show 8e91fa5:evidencias/KAN-23/README.md`, com a imagem KAN-13 e pasta nova para os rastros. |

## Integração do pacote KAN-29

1. Registrar caminho, commit e hashes do manifesto e das entradas. Identificar universo, período, partições e elegibilidade, ordem cronológica, parâmetros, versões, seeds, referências de coleta e exclusões. Identificar separadamente as entradas principais e complementares. Aplicar a exclusão da posição 96 nesta rodada.
2. Por SHA e cenário, unir inventário e resultados T0, seleção, postos e overhead pelo contrato KAN-15. Conferir igualdade das chaves em T1–T3 e postos contíguos. Documentar versão e ordem das features, janela, disponibilidade e evento de treino. Preservar origem dos dados, tentativas, timestamps, configuração, duração, custos de inicialização e lacunas.
3. Exigir reconciliação do oráculo e evidência de validação física KAN-28. De cada limite, rastrear referência histórica, corte de publicação e prefixo. Publicar resultados brutos, saídas reproduzíveis e o comando executado, com versão e hash. A trilha deve permitir refazer cada tabela por SHA, cenário e limite. [KAN-29](https://cin-team-test-prioritization.atlassian.net/browse/KAN-29)
4. Inserir tabelas e figuras usando a matriz da [análise](../KAN-30/analise-provisoria.md). Redigir respostas diretas, com denominadores e limites. Atualizar o registro de [ameaças](../KAN-31/ameacas-validade.md) conforme as lacunas reais, reconciliar unidade, períodos, features e budgets com o protocolo e registrar a revisão do relatório. Só então fechar a versão científica e integrar as conclusões ao [roteiro](../KAN-33/roteiro.md).


### Atualização das tabelas com dados versionados

Após receber o novo consolidado, conferir manifesto e hashes, registrar a revisão de origem e rodar a geração em uma nova saída. O CLI consome o contrato KAN-29 atual e separa a janela consecutiva da calibração.

```powershell
python -B evidencias/KAN-30/gerar_tabelas.py evidencias/KAN-29/consolidado-58-63.json evidencias/KAN-30/tabelas-58-63.md
```

O SHA-256 da entrada aparece na saída. Ao atualizar, conferir os denominadores, a cobertura comum recalculada por limite e as divergências em relação à versão anterior. Para curvas e valores de primeira falha, usar eventos e saída completa das métricas, pois o JSON resumido preserva o estado da primeira falha. Documentar faltas de oráculo, ordenação, duração, disponibilidade ou referência no inventário por SHA e por corte. Apresentar APFDc de T1–T3 com a população comum, falhas retidas e falhas excluídas. Quando o oráculo íntegro tiver zero falhas, registrar separadamente contagens zero, proporção indefinida, primeira falha não observada e APFDc indefinido.
