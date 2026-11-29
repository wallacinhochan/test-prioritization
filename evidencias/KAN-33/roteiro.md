# Roteiro da apresentação para revisão

| Slide | Fala e visual | Fonte |
| --- | --- | --- |
| 1. Abertura | Apresentar o custo da execução de testes e as duas perguntas sobre redução e feedback sob orçamento. | [Relatório](../KAN-32/relatorio-provisorio.md) |
| 2. Cenários | Explicar T0 como suíte completa e T1–T3 como a mesma população selecionada. Descrever fallback e distinguir ordem de referência, KNN e RF ponderada. | [Desenho](../KAN-29/campanha-lote-10.md) |
| 3. Inventário | Mostrar 99 T0 completos, 99 rankings T1, 50 rankings em cada cenário T2/T3 e a reserva de 96. Situar a falha natural de 26 fora da inferência, da validação e dos rótulos do treino sintético. | [Inventário integrado](../KAN-29/inventario-final-t0-1-45.json) |
| 4. RQ1 | Mostrar 18/49 reduções e 15/46 pares com tempo estimado menor. Explicar parede T0, estimativa serial T1–T3 e as medianas +3,02%, +3,04% e +3,06%. | [Resultados finais](../KAN-30/campanha-final.md) |
| 5. RQ2 | Mostrar 46/49 primários e 1/5 de validação por orçamento técnico. Explicar a lacuna de custo de seleção em 64, 75 e 100. | [Manifesto final](../KAN-30/manifesto-campanha-final.json) |
| 6. Detecção | Explicar zero falhas naturais nos 49 T0 primários, proporção e APFDc indefinidos e primeira falha não observada. Mostrar zero cortes históricos comprovados. | [Auditoria histórica](../KAN-29/auditoria-disponibilidade-historica.md) |
| 7. Replay sintético histórico | Mostrar 18/18 mutantes detectados por T0 preservados em T1. Identificar os dois casos indeterminados e a liberação histórica de 96 após congelamento. | [Replay histórico](../MUTACAO/t1/README.md) |
| 8. Parecer | Conferir números, interpretação e fontes por versão. Registrar correções e parecer no documento de revisão. | [Registro por versão](revisao-apresentacao.md) |

## Revisão pelo grupo

A coordenação indicou `@emanoelmd` para o parecer após conferir o head publicado. O registro por versão está disponível para identificar SHA, participantes, data, correções e decisão. O parecer permanece pendente. [Slides navegáveis](apresentacao.html) · [Critérios KAN-33](https://cin-team-test-prioritization.atlassian.net/browse/KAN-33)
