# Roteiro provisório da apresentação

O roteiro prepara a revisão com o grupo. As conclusões públicas dependem da análise principal reproduzível e da revisão dos participantes. [Critérios KAN-33](https://cin-team-test-prioritization.atlassian.net/browse/KAN-33)

| Slide | Fala e visual | Fonte ou condição |
|---|---|---|
| 1 · Problema e perguntas | Em CI, reduzir a suíte pode economizar tempo e excluir testes que detectam falhas. Apresentar RQ1 sobre custo, redução e retenção e RQ2 sobre feedback sob orçamento. | [Desenho](../KAN-32/relatorio-provisorio.md) |
| 2 · Quatro cenários | Mostrar T0 e o fluxo seleção T1 → ordem de referência, KNN T2 ou RF T3. Indicar população comum e custos de cada fase. | Contrato e fontes KAN-18–22 no [relatório](../KAN-32/relatorio-provisorio.md). |
| 3 · Cronologia e comparabilidade | Mostrar a decisão congelada, a tentativa T0 histórica publicada antes do corte e a tentativa oráculo do SHA atual. Indicar 25%, 50% e 75% e o papel da validação física. | Regra KAN-24 e KAN-23 no [relatório](../KAN-32/relatorio-provisorio.md). |
| 4 · Evidência auxiliar | Usar a tabela de postos da revisão 50 com legenda de mutantes sintéticos, postos observados e lacunas. Explicar que dois postos anteciparam e um atrasou em relação ao T1 e que o quarto mutante é indeterminado. | [Tabela auditada](../KAN-30/analise-provisoria.md). |
| 5 · RQ1 parcial | Mostrar redução e diferenças de tempo por posição na janela 58–63. Marcar 58 (início frio), 63 (fallback) e as modalidades de tempo. Apresentar separadamente a calibração 50. | [Tabelas](../KAN-30/tabelas-58-63.md) |
| 6 · RQ2 parcial | Mostrar métodos concluídos por budget com legenda de diagnóstico de progresso e cobertura comum 6/6. Explicar contagem de falhas zero, proporção e APFDc indefinidos e primeira falha não observada na janela. | [Análise](../KAN-30/analise-provisoria.md) |
| 7 · Limites e fechamento | Distinguir insumos T0 da avaliação pareada, replay técnico da cronologia histórica, e a reserva da posição 96 nesta rodada de sua avaliação histórica separada. Condicionar a versão final à revisão das figuras e conclusões pelo grupo. | [Relatório](../KAN-32/relatorio-provisorio.md) |

## Sequência para revisão da campanha ponderada

1. Mostrar o universo primário (49 SHAs), a validação (5) e a posição 96 reservada nesta rodada, com a avaliação histórica separada.
2. Em RQ1, usar diferenças pareadas entre parede T0 e estimativa T1–T3. Mostrar 18/49 reduções de suíte e 15/46 pares com tempo estimado menor em cada cenário.
3. Em RQ2, mostrar progresso dos prefixos com 46/49 primários e 1/5 na validação por orçamento. Expor zero falhas naturais, proporção e APFDc indefinidos, primeira falha não observada e os zero cortes históricos comprovados.
4. Apresentar os postos dos mutantes em slide separado. Identificar RF ponderada na campanha e baseline congelado na validação 50.
5. Solicitar revisão de interpretação, bibliografia e decisões do protocolo antes do aceite. [Números e trilha por SHA](../KAN-30/campanha-lote-10.md)

## Revisão pelo grupo

[Slides navegáveis](apresentacao.html) · [Registro de parecer por versão](revisao-apresentacao.md)

Compartilhar a revisão Git do roteiro e, quando integrados, o manifesto KAN-29, as tabelas, os gráficos e as respostas. Pedir aos participantes que confiram a distinção entre seleção e ordenação, origem dos rótulos, critérios de comparação, denominadores e correspondência de cada conclusão com sua figura. Registrar participantes, data, versão revisada, comentários, ajustes e aceite explícito no registro da revisão. A revisão permanece pendente.
