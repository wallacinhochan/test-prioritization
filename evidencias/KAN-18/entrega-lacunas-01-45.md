# KAN-18/KAN-23 — Ampliação T1 nas lacunas 1–45

A worktree dedicada parte de `959c7b2`, SHA conferido da `origin/main`. As dez publicações anteriores cobrem 61 SHAs, inclusive as posições 46–100. Esta rodada percorre as 39 lacunas restantes, em ordem de primeiro pai e sem acessar rótulos do holdout 96. O cenário continua `T1` no contrato KAN-15 `0.1.0`. [KAN-18](https://cin-team-test-prioritization.atlassian.net/browse/KAN-18) · [KAN-23](https://cin-team-test-prioritization.atlassian.net/browse/KAN-23)

| Lote | Janela de posições | Papel |
|---|---|---|
| 11 | 1–3 | Piloto de changelog, configuração Maven e mudança Java acompanhada de configuração |
| 12 | 5–10 | Primeira janela com seleção Java seguida de fallback de configuração |
| 13 | 12–14 | Janela cronológica |
| 14 | 16–25 | Janela cronológica |
| 15 | 27–38 | Janela cronológica |
| 16 | 40–41 | Janela cronológica |
| 17 | 43–45 | Janela cronológica |

Cada janela é preparada com tarballs Git do alvo e do primeiro pai. Os intervalos pulam posições já congeladas. A série reancora no pai exato quando falta um estado íntegro. Após reancorar, verifica seleção zero sem alteração no mesmo diretório e restaura o selo antes de selecionar o alvo. Em cada alvo com estado válido, registra os selos do pai e do alvo e verifica a saída do DIRTS contra o inventário. O exportador reconstrói a união com o jdeps e verifica os CSVs. A série preserva um checkpoint local por alvo com estado válido. Uma janela interrompida pode ser refeita por arquivo de entrada em diretório novo. Os dados brutos preservam as tentativas anteriores.

A política de fallback materializa o inventário integral quando o diff ou a seleção DIRTS é indeterminada. Quando o inventário ou o grafo falha, o coletor registra a tentativa e segue para o SHA seguinte, com estado invalidado. A validação de disponibilidade mantém essas posições como lacunas. Cada lote guarda SHA, pai, decisões, fases e hashes. Os tempos KAN-15 incluem as fases de produção aplicáveis. Os controles ficam fora da seleção medida.

## Consumo KAN-23

Anexar cada delta com as chaves KAN-15 e ordenar por `commit_order`. A tabela `disponibilidade.csv` do último lote reúne os 100 SHAs. Reutilizar o conjunto T1 e o overhead medido em T2/T3, verificando cobertura de features e rankings. O oráculo físico T0 fica na fase retrospectiva do simulador. A coleta física desta rodada compreende descoberta e seleção. Resultados de execução dos testes e métricas de simulação não são parte dos deltas T1.

## Reprodução

Na raiz da worktree, com uma janela autorizada de Docker Linux, preparar em diretório novo e rodar sequencialmente. O piloto 1–3 usa o runner isolado anterior. A série usa um controle sem diff por âncora e selos por alvo.

```powershell
$d = 'evidencias/KAN-18'
python -B "$d/preparar-lacunas.py" ../KAN-10-upstream.git "$d/local/lacunas-5-10" 5 10 --serie
python -B "$d/executar-lacunas.py" "$d/local" test-prioritization/commons-lang:kan18-dirts 5-10
python -B "$d/exportar-lacunas.py" 5-10 "$d/local" ../KAN-10-upstream.git
```

## Marco do piloto 1–3

Os três alvos materializaram fallback integral. As posições 1 e 2 têm 4.649 métodos cada, e a posição 3 tem 4.651. Os custos completos observados foram 302,915 s, 59,678 s e 55,395 s. A primeira medição inclui a inicialização DIRTS de 205,509 s feita pelo runner do piloto. A série evita inicializar estado antes de um alvo inelegível para DIRTS. Todos os inventários e checkpoints de decisão passaram na verificação de SHA, pai, conjunto e contrato. A cobertura após o piloto é **64/100**. A ausência inicial do motor Docker foi resolvida antes dos relógios de coleta.
