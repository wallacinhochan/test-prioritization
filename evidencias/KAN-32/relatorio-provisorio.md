# Seleção e priorização de testes no Apache Commons Lang

**Versão científica para revisão do grupo · 29 de novembro de 2026**

## Resumo

Avaliamos seleção de testes por dependência e priorização aprendida em um replay técnico do Apache Commons Lang. O inventário final contém 99 T0 completos e 99 rankings T1 elegíveis, com 50 rankings em cada um de T2/T3. A inferência permanece em 49 revisões primárias e cinco de validação. A seleção reduziu a suíte em 18/49 revisões. Em cada cenário seletivo, o tempo serial estimado foi menor que o tempo de parede da suíte completa em 15/46 pares. Cada limite técnico teve cobertura comum de 46/49 revisões primárias e 1/5 de validação. Os 49 T0 primários registraram zero falhas naturais. Assim, os resultados descrevem custo e progresso da execução, enquanto a capacidade de reter ou antecipar falhas naturais permanece sem estimativa. A coleta T0 1–45 inclui uma falha natural reconciliada na posição 26, fora da inferência. A auditoria histórica confirmou 54 publicações retrospectivas de T0 e nenhum corte de decisão histórico por SHA. [Manifesto e métricas](../KAN-30/campanha-final.md) · [Auditoria histórica](../KAN-29/auditoria-disponibilidade-historica.md)

## Perguntas de pesquisa

- **RQ1.** Quais são os trade-offs de tempo total, redução da suíte, retenção de falhas e overhead entre T0–T3?
- **RQ2.** Sob orçamentos iguais de tempo, quantas falhas os cenários detectam, em que proporção e com que antecedência?

O contraste T0–T1 descreve o efeito operacional de introduzir seleção. T1–T3 compartilham a seleção, o que permite comparar ordens e seus custos adicionais. [Protocolo aprovado](https://docs.google.com/document/d/13vJhblJTfYqXugi6Vey-nF3gxNk_Um_n/edit)

## Método

### Amostra, unidade e cronologia

O inventário KAN-10 cobre 100 revisões consecutivas pelo primeiro pai, de 24/09 a 12/11/2025, até a tag `rel/commons-lang-3.20.0`. A campanha final mantém as posições 51–100, excluída a 96, como recorte primário (49 SHAs), e 46–50 como validação (5 SHAs). A unidade é o método de teste. O SHA é a unidade do pareamento e, junto com o identificador do método, identifica as observações do oráculo e da seleção no contrato KAN-15. A posição 96 ficou fora das entradas do replay atual, incluindo seleção, ajuste e oráculo da rodada, e seus rótulos ficaram fora dessa execução. Sua seleção original congelada integra o inventário T1. [Recorte e critérios](../KAN-10/README.md) · [Contrato KAN-15](../KAN-15/README.md) · [Campanha lote 10](../KAN-29/campanha-lote-10.md)

| Cenário | População e ordem |
| --- | --- |
| T0 | Suíte completa instrumentada, com ordem e desfechos reconciliados no executor. |
| T1 | Seleção DIRTS com expansão direta local e ordem de referência congelada. O fallback usa a suíte integral quando o seletor fica fora do contrato ou a seleção é inválida. |
| T2 | Mesmos métodos de T1, ordenados pelo escore de um regressor KNN com padronização das features. |
| T3 | Mesmos métodos de T1, ordenados pelo escore de uma floresta aleatória. A campanha usa ponderação das amostras no ajuste, e a revisão de validação 50 usa o baseline congelado. |

DIRTS trata dependências ligadas à injeção em Java (Hundsdorfer, Elsner e Pretschner, 2023). A expansão direta e o fallback são decisões do projeto. T2 e T3 usam as mesmas três features de assinatura. A janela de treino é expansiva e atualizada em decisões periódicas, com o marco técnico da revisão 50 habilitando o primeiro ajuste periódico em 51. O congelamento técnico usa 524 alvos conhecidos, 181 positivos, das posições 15, 26 e 42. O ajuste ponderado de T3 usa pesos de amostra sob a regra KAN-22. A referência de Breiman (2001) descreve a família de modelos. [Seleção](../KAN-18/README.md) · [Implementação dos estimadores](../KAN-22/replay.py) · [Regras de treino e disponibilidade](../KAN-22/README.md)

### Custos, oráculo e orçamentos

T0 fornece tempo de parede observado da tentativa completa. Para T1–T3, o replay calcula estimativa serial com o Modelo B, somando preparo e inicialização do runner, seleção, features e inferência quando aplicáveis e os tempos dos métodos obtidos do oráculo T0. O treino é registrado por atualização e fica fora do total operacional. A redução por SHA é um menos a razão entre métodos selecionados elegíveis e métodos elegíveis em T0. Falhas retidas e detectadas são contadas contra métodos falhos no T0 completo. [Calibração do Modelo B](../KAN-28/README.md) · [Métricas RQ1](../KAN-25/README.md)

Os três orçamentos são os pisos de 25%, 50% e 75% do tempo de parede do T0 anterior de maior posição que seja completo, comparável e disponível antes do corte. O limite é comum a T0–T3. As métricas usam os eventos de conclusão até o limite e registram contagem, proporção, primeira detecção e curva cumulativa. Um prefixo vazio válido tem zero métodos concluídos. Em um corte indisponível, a contagem e a curva ficam ausentes. Com T0 completo e zero falhas, a proporção é indefinida. [Regra de orçamento](../KAN-24/README.md) · [Métricas RQ2](../KAN-26/README.md)

APFDc incorpora os custos dos testes e a detecção ao longo da ordem (Elbaum, Malishevsky e Rothermel, 2001). A adaptação do estudo trata cada método falho como um evento de peso unitário. O cálculo usa as durações dos métodos e a população comum a T1–T3. Falhas excluídas são reportadas separadamente. População sem falhas, ordem incompleta, custo indisponível ou custo total zero impedem o cálculo. [Definição operacional](../KAN-27/README.md)

### Inventário T0 e T1 e elegibilidade para inferência

A verificação T1 de 29/11/2026 em `85c81dd:evidencias/KAN-18/entrega-lacunas-01-45.md` encontrou seleção congelada em **100/100 SHAs**, custo medido em **91/100**, nove custos desconhecidos e 49 fallbacks. O PR #29 do inventário T1 foi integrado em `9d5c171`. O inventário conta a seleção original da posição 96. Essas contagens descrevem disponibilidade de artefatos. Os denominadores das RQs vêm das interseções do snapshot analítico, que exclui a posição 96. [Trilha do inventário T1](https://github.com/wallacinhochan/test-prioritization/pull/29)

O consolidado final incorpora o inventário de `91235fd`, integrado na main via PR #35 em `66d0a91`, e registra os T0 completos de **1–45**, fechando 99 T0 e 99 rankings T1 na rodada depois da reserva de 96. T2 e T3 têm 50 rankings cada, nas 49 posições primárias e em 50. A posição 26 tem uma falha natural reconciliada em 59.452 invocações, com zero erros e 13 skips. Ela integra o inventário, fora da validação e da inferência. Esse resultado natural pertence à tentativa T0. O treino usa o pacote sintético congelado. [Inventário e evidência por posição](../KAN-30/campanha-final.md)

## Resultados pareados

### RQ1 — Redução e tempo total

A seleção reduziu a suíte em **18/49** revisões primárias. A redução mediana no conjunto foi 0%, com máximo de 99,91%. Há 46 pares de tempos por cenário seletivo. Os três SHAs sem tempo total comparável (64, 75 e 100) carecem de custo medido de seleção. Os pilotos cobrem chamadas isoladas em 64, partem de inventário pronto e omitem fases em 75 e omitem startup, preparo e descoberta do fallback em 100. [Auditoria dos custos](../KAN-18/auditoria-custos-selecao.md) O tempo estimado ficou abaixo de T0 nos mesmos 15 pares para T1, T2 e T3. A mediana da diferença foi positiva em todos os cenários.

| Comparação com T0 | Estimativa abaixo de T0 | Diferença relativa mediana |
| --- | ---: | ---: |
| T1 | 15/46 | +3,02% |
| T2 | 15/46 | +3,04% |
| T3 | 15/46 | +3,06% |

Em T1, a diferença variou de −54,07% a +118,87%. A análise compara parede observada com estimativa serial. Custos de preparo e seleção entram no balanço, inclusive inicializações, enquanto treino é registrado à parte. Os 49 T0 primários tinham zero métodos falhos. Assim, a contagem de detecções é zero e a proporção de retenção é indefinida. [Resultados e trilha por SHA](../KAN-30/campanha-final.md)

### RQ2 — Progresso técnico e ausência de cortes históricos

| Orçamento | Cobertura comum primária | Cobertura comum de validação | SHAs primários com algum método concluído em T0/T1/T2/T3 |
| --- | ---: | ---: | ---: |
| 25% | 46/49 | 1/5 | 0 / 0 / 0 / 0 |
| 50% | 46/49 | 1/5 | 46 / 33 / 33 / 33 |
| 75% | 46/49 | 1/5 | 46 / 40 / 40 / 40 |

A última coluna conta SHAs na interseção primária de 46 por orçamento. Na validação, apenas 50 tem cobertura comum nos três limites. Nos cortes válidos, zero falhas foram detectadas, a proporção ficou indefinida, a primeira falha foi não observada e a curva de contagem ficou em zero. O APFDc foi indefinido nos 49 SHAs primários e em 50 por ausência de falhas na seleção comum. Em 46–49, a ordem necessária ficou indisponível. [Resultados por orçamento](../KAN-30/campanha-final.md)

O corte técnico final de 29/11/2026 às 21:10:29 UTC é retrospectivo. A auditoria de 28/11 (`e60b12b`, integrada em `2cc567b`) comprovou 54 publicações retrospectivas de T0 e zero cortes históricos de decisão por SHA. Sem a relação temporal comprovada entre publicação e decisão, há zero prefixos históricos comparáveis nos 49 SHAs primários e nos cinco de validação, em todos os limites. T2/T3 também têm zero linhas históricas de ranking. [Auditoria e impacto por SHA](../KAN-29/auditoria-disponibilidade-historica.md)

### Replay sintético e instantâneos antecedentes

Na rodada histórica com publicação de 22/11/2026 (`f4a9da2`), T1 reteve **18/18 mutantes detectados por T0**, entre 20 avaliados nas posições 15, 26, 42, 50 e 96. Dois casos, em 50 e 96, ficaram indeterminados. A liberação histórica de 96 ocorreu depois do congelamento daquela rodada. O resultado é uma projeção sobre mutantes em conjunto próprio, com denominador distinto do oráculo natural. A avaliação auxiliar de 27/11 em 50 (`d2c0e7a`) também ficou em bloco próprio, com 3/4 mutantes observados e um indeterminado. [Replay histórico](../MUTACAO/t1/README.md) · [Avaliação auxiliar](../KAN-30/analise-provisoria.md)

Os pilotos DIRTS de 27/11 (`670381c`), a calibração física em 50 de 28/11 (`4ac2a12`) e as consolidações 58–60 e 58–63 de 28/11 são antecedentes. O primeiro motivou a expansão direta. A calibração sustentou o Modelo B sob restrições. Os dois consolidados menores registram a evolução da análise e conservam seus próprios parâmetros e denominadores. [Calibração](../KAN-28/README.md) · [Antecedente 58–60](../KAN-29/consolidado-58-60.json) · [Fotografia 58–63](../KAN-30/tabelas-58-63.md)

## Ameaças à validade

- **Interna.** O replay técnico usa evidência de disponibilidade retrospectiva. Ganhos no recorte técnico não comprovam disponibilidade histórica. Fallbacks, inicializações e custos desconhecidos podem alterar a cobertura e o balanço de tempo.
- **Construto.** T0 usa parede observada e T1–T3 usam estimativas seriais. Ordem, cache, JaCoCo, overhead entre métodos, precisão do relógio e flakiness podem alterar durações e prefixos. O método falho é uma unidade observável, com possível dependência entre métodos que refletem o mesmo defeito.
- **Conclusão.** Zero positivos naturais inviabiliza estimar retenção e antecipação de falhas. Commits consecutivos compartilham código e estado de treino. Os resultados são descritivos e dependem do pareamento e da cobertura por métrica.
- **Externa.** O estudo usa um projeto Java, um recorte e um ambiente determinados. A calibração física cobre a revisão 50, e os mutantes constituem evidência auxiliar. [Registro de ameaças e mitigação](../KAN-31/ameacas-validade.md)

## Reprodutibilidade

A campanha final usa o inventário verificado em `91235fd` e o snapshot derivado com SHA-256 descomprimido `34592af7e5e28f9ddaaababa072d2bb939b93da485c1a30536d5c42b5c190072`. A [campanha ponderada de 28/11](../KAN-30/campanha-lote-10.md), integrada em `d8548dd`, preserva seu snapshot anterior. O comando abaixo roda em checkout limpo e produz 1.296 linhas de métricas, custos, lacunas, referências e curvas por bloco, SHA, cenário e orçamento. O snapshot conserva os valores de inferência e treino registrados naquela execução.

```powershell
$out = Join-Path ([System.IO.Path]::GetTempPath()) 'kan32-campanha-final.csv'
python -B evidencias/KAN-30/exportar_campanha.py evidencias/KAN-30/consolidado-final.json.gz evidencias/KAN-30/manifesto-campanha-final.json $out
```

Para atualizar o estudo, versionar novo manifesto e snapshot, validar hashes, conjuntos e cobertura por SHA, recalcular tabelas por recorte e registrar a mudança de versão. A comparação histórica depende de cortes de decisão, referências de publicação e disponibilidade de rótulos verificáveis. [Manifesto](../KAN-30/manifesto-campanha-final.json) · [Exportador](../KAN-30/exportar_campanha.py)

## Conclusão

Na RQ1, a seleção reduziu parte das suítes, mas o tempo serial estimado ficou abaixo da parede de T0 em 15/46 pares e teve diferença mediana positiva. O balanço depende do custo da seleção e do preparo. Na RQ2, a cobertura técnica permite comparar progresso sob orçamento. A ausência de falhas naturais deixa a eficácia de detecção e o APFDc sem estimativa no recorte primário. A resposta histórica permanece indisponível sem cortes por SHA. A coleta T0 1–45 fechou o inventário elegível. O parecer científico do grupo segue pendente. [Apresentação para revisão](../KAN-33/apresentacao.html) · [Registro de parecer](../KAN-33/revisao-apresentacao.md)

## Referências

1. Hundsdorfer, S., Elsner, D. e Pretschner, A. (2023). *DIRTS: Dependency Injection Aware Regression Test Selection*. ICST, 422–432. DOI 10.1109/ICST57152.2023.00046. [Texto dos autores](https://mediatum.ub.tum.de/doc/1700051/document.pdf) · [Registro institucional e DOI](https://portal.fis.tum.de/en/publications/dirts-dependency-injection-aware-regression-test-selection/)
2. Elbaum, S., Malishevsky, A. e Rothermel, G. (2001). *Incorporating Varying Test Costs and Fault Severities into Test Case Prioritization*. ICSE, 329–338. DOI 10.1109/ICSE.2001.919106. [IEEE Xplore](https://ieeexplore.ieee.org/abstract/document/919106) · [Depósito institucional](https://digitalcommons.unl.edu/cseconfwork/135/)
3. Breiman, L. (2001). *Random Forests*. Machine Learning 45, 5–32. DOI 10.1023/A:1010933404324. [Springer](https://link.springer.com/article/10.1023/A:1010933404324) · [Texto do autor](https://www.stat.berkeley.edu/~breiman/randomforest2001.pdf)
4. test priorizaton. Implementação primária do KNN para regressão, RF ponderada e escolha da janela cronológica. [Código KAN-22](../KAN-22/replay.py) · [Configuração e proveniência](../KAN-22/README.md)
