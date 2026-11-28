# KAN-29 e KAN-24 — Campanha até o lote 10

O recorte primário tem 49 posições de 51 a 100, excluindo 96. As posições 46–50 formam o bloco de validação e podem fornecer referências anteriores ao recorte primário. A posição 96 permanece reservada para esta rodada e fica fora da seleção, do ajuste, do oráculo e dos resultados. A avaliação histórica de mutantes da posição 96 ocorreu em rodada separada, após seu congelamento. [Registro histórico](../MUTACAO/t1/README.md)

## Reprodução

As chamadas anteriores com diretório posicional e `--ate-lote 04` ou `05` preservam a reprodução dos recortes versionados. Na campanha ampliada, omita o diretório posicional para carregar os sete pacotes KAN-29 e o pacote T0 49–50 da KAN-28. O corte técnico explícito registra o instante da análise.

```powershell
$out = 'evidencias/KAN-29/local/campanha-10-rf-ponderada'
python -B evidencias/KAN-29/consolidar.py --ate-lote 10 --corte-tecnico 2026-11-28T22:43:43Z --rf-strategy ponderacao --work-dir $out --saida "$out/consolidado.json"
python -B -m unittest discover -s evidencias/KAN-29 -v
python -B -m unittest discover -s evidencias/KAN-23/coleta -v
python -B evidencias/KAN-29/fila_t0_1_45.py
```

O T3 ponderado é uma escolha explícita e usa KAN-22. Quando o produtor só consegue ajustar KNN, T3 fica indisponível com a lacuna registrada em `ranking_gaps`. A revisão 50 mantém seu ranking congelado baseline no bloco de validação. O Modelo B estima o preparo comum a partir da origem medida do plano T0. Os custos medidos de seleção, features e inferência entram no orçamento. O JSON preserva `null` para cortes indisponíveis e métricas sem denominador. Um prefixo válido com zero métodos tem contagem zero e lista vazia no replay. Os replays completos e os manifestos técnico e histórico são gravados no diretório de trabalho.

## Referências e cortes

O candidato escolhido é o T0 de maior posição estritamente anterior com execução completa, conciliação sem lacunas, parede positiva, configuração comparável e disponibilidade comprovada antes do corte. A configuração inclui ID e base da imagem, plataforma, cache, executor e intervalo de parede. O término do Maven, sozinho, não comprova disponibilidade. Quando a referência mais próxima falha em um desses critérios, o simulador procura uma anterior que os satisfaça.

O bloco histórico exige um JSON fornecido por `--cortes-historicos`. Em `cutoffs`, cada chave é a posição do alvo e seu valor contém `cutoff` e `source_ref`. Em `t0_publications`, cada chave é a posição da tentativa T0 e seu valor contém `available_at` e `source_ref`. Use datas ISO 8601 com fuso e referências auditáveis. A disponibilidade local usada no corte técnico não preenche esses campos. Quando houver prova de corte e publicação histórica, calcula-se o T0 retrospectivo sob aquele orçamento. T1–T3 continuam dependentes de decisões e custos observáveis no corte histórico.

## Fila T0 1–45

A fila sem argumentos exibe o plano e preserva a janela Docker de T1. Depois de a coordenação liberar a janela, acrescente `--executar --junit-dir <diretório-org/junit/platform>`. Cada chamada executa um lote e verifica os hashes dos derivados anteriores. O coletor salva um checkpoint antes de cada tentativa e ao fechá-la. Uma falha da revisão registra SHA, tipo, código, horários e hashes dos logs e deixa as outras revisões do lote prosseguirem. Uma falha sistêmica registra o bloqueio e encerra o lote. Um checkpoint sem conclusão aparece como tentativa interrompida. As posições com falha ficam em `retry_required` e podem ser executadas com `--retry 2 --executar`, por exemplo, em um diretório novo. A fila padrão continua pelas posições nunca tentadas e conserva todo o histórico.

Após validar o lote, empacote cada manifesto em um destino novo cujo nome começa por `insumos-t0-fila-`. Para o lote inicial:

```powershell
python -B evidencias/KAN-29/verificar_lote_t0.py evidencias/KAN-29/local/t0-fila-001-003
python -B evidencias/KAN-29/empacotar_insumos.py evidencias/KAN-29/local/t0-fila-001-003 evidencias/KAN-29/insumos-t0-fila-001-003
```

O verificador confere as posições representadas no checkpoint, a conciliação Maven/XML/rastro, os totais de parede e as fases, a ordem das posições por método e os hashes de origem e derivados. A disponibilidade da tentativa completa vem do manifesto, depois do fechamento dos derivados.

O pacote preserva incidentes e hashes dos logs. Os logs brutos permanecem na tentativa local. A campanha sem diretório posicional encontra os pacotes pelo nome e incorpora as posições ao `inventory_100`, que registra presença do T0 e dos rankings T1–T3 separadamente. As posições 1–45 ficam apenas no inventário. O recorte primário continua em 51–100 sem 96.

Para acrescentar os deltas T1, informe `--inventario-t1-ref <SHA completo>` na campanha técnica. O inventário lê os lotes 11–17 presentes nesse commit, verifica os hashes dos rankings, registra os SHA-256 dos manifestos e rejeita sobreposição ou divergência com a auditoria. Em `d8f9fd8b54e07aafe382a767b73b6c9f6740e304`, os lotes 11–13 acrescentam 12 posições às 60 posições T1 do lote 10 que podem entrar nesta rodada. A posição 96 tem seu SHA público no inventário, com o estado reservado nos quatro cenários. Os deltas ficam restritos ao inventário. Os cortes, modelos e resultados do lote 10 são independentes dessa opção.

Cada linha de `inventory_100` inclui `scenario_details` com disponibilidade de ranking, custo por fase e situação de execução. Quando há cortes de replay, o estado de cada percentual é registrado junto ao cenário. O manifesto T1 também identifica o SHA-256 do CSV de custos de cada delta.

A fila conserva o código não zero do Surefire quando a suíte integral, sem interrupção na primeira falha, tem falhas naturais confirmadas no resumo final Maven, nos XMLs e no rastro. O exportador exige ausência de lacunas e de dumps de fork e identifica a classificação em `resumo.json`. Relatório truncado, tentativa filtrada ou falha de build e infraestrutura não libera a posição. As fixtures reproduzem uma falha natural completa e a perda de cobertura do XML.

## Evidência desta rodada

Os 54 T0 do recorte e da validação foram carregados dos oito pacotes integrados. Em cada percentual, 46 de 49 posições primárias e uma de cinco posições de validação têm prefixo disponível nos quatro cenários. As posições primárias 64, 75 e 100 carecem de custo medido de seleção. Os T0 49 e 50 da KAN-28 entram como oráculo atual, mas o manifesto registra somente seu encerramento, por isso não são candidatos a referência nesse corte. Não foram fornecidos cortes históricos comprovados para a rodada. [Cobertura, lacunas e hashes da execução](resultado-campanha-lote-10.json)
