# Auditoria e réplica de custos de seleção T1

Na base `d07e022`, os nove casos de `selection=unknown` constam do congelamento `ef577158bc012d87784bbfab1b9ccb4ee80cf812`. A fase comparável começa no preparo e termina com os IDs prontos. Inclui inicialização quando incorrida, estado DIRTS, inventário e jdeps, seleção e expansão. O T0 físico mede outra operação. [Overhead congelado](congelado-expansao-v1/overhead.csv) · [Manifesto](congelado-expansao-v1/manifesto.json)

| Posição | SHA | Intervalo existente e motivo da rejeição |
| ---: | --- | --- |
| 64 | `f5c9f68475633f8b235f45710ea8116fa7681c1f` | Piloto reancorado: pai/controle/alvo 70.521/25.512/87.439 ms. Só chamadas. DIRTS puro zero e expansão congelada com 26. |
| 75 | `bfcaa941b0849956972517c8559c0827c8fe5386` | Piloto pai/controle/alvo 77.252/8.337/23.044 ms. DIRTS 2.0.0 mediu 291.662 ms com mesmo SHA, pai, imagem e sete IDs. O intervalo cobre DIRTS e transformação no host com inventário pronto. Falta compilação, inventário/jdeps e a expansão congelada. |
| 100 | `598dfc163b8b410fb3bb8794521206ec8dcec82a` | Piloto pai/controle/alvo 28.976/8.455/7.578 ms. DIRTS 2.0.0 mediu 856 ms com mesmo SHA/pai/imagem e os mesmos 4.663 IDs. `dirts_ns=0` e inventário já disponível. Faltam startup, preparo e descoberta do fallback POM. |
| 4 | `f8b03db1797fbc34aa6cc3ec8eee655ba7b3d28d` | Chamadas isoladas 27.025/8.135/37.690 ms. DIRTS puro zero e 1.018 na expansão. |
| 11 | `6513eb0bbb4b3e8d427cce632f786c115f2a3516` | Chamadas reancoradas 48.232/13.877/40.190 ms. Os 48 IDs coincidem em contagem com DIRTS puro. Faltam as fases completas e prova de continuidade. |
| 26 | `04cc0339d6510ffdcb47db4676c34b40ecff6b28` | Chamadas isoladas 26.297/8.194/23.773 ms. DIRTS puro 50 e união 56. |
| 39 | `c140fc8154e8c680aad63239eaaaac14d85d5683` | Chamadas reancoradas 56.929/18.591/43.023 ms. DIRTS puro 13 e união 31. |
| 46 | `1441ba9f3cd172ccfbd2d0c2ce336f4a9750a0a2` | Chamadas reancoradas 46.058/17.326/62.670 ms. DIRTS puro zero e união 17. |
| 96 | `5454931eb735deb59e9b671fd8a14cd4c14d8272` | Chamadas reancoradas 76.398/21.592/70.762 ms. DIRTS puro 51 e união 112. Holdout, excluído das réplicas. |

Os pares-piloto usam imagem reconstruída e dependências semeadas. Seus `tempos.tsv` ficam em `KAN-18-checkout/evidencias/KAN-18/local/starts-poc/{estudo-20261124-134619,linux-pares-20261124-131107}/<posição>/`. Os manifestos DIRTS 2.0.0 estão em `KAN-18-checkout/evidencias/KAN-18/local/dirts/selecao/<sha>/manifesto.json`. A comparação dos rankings locais de 75 e 100 com os congelados não encontrou diferenças nos IDs. [Estudo do piloto](estudo-reducao-t1.md) · [Jira KAN-18](https://cin-team-test-prioritization.atlassian.net/browse/KAN-18?focusedCommentId=10130) · [Jira KAN-29](https://cin-team-test-prioritization.atlassian.net/browse/KAN-29?focusedCommentId=10131)

## Retomada após T1/T0 e revisão da coordenação

Prepare um diretório independente por SHA, na ordem 64, 75 e 100. A preparação só usa Git e Python e fica pronta para revisão offline. Após a liberação da coordenação, execute as duas últimas linhas para cada diretório. Uma tentativa interrompida permanece para auditoria. Use um novo diretório para repetir só o SHA pendente.

```powershell
$d = 'evidencias/KAN-18'
python -B "$d/custo-replica.py" preparar 64 ../KAN-10-upstream.git "$d/local/custo-64-a"
# Após liberação da coordenação e conclusão da fila T1/T0
python -B "$d/custo-replica.py" executar "$d/local/custo-64-a"
python -B "$d/custo-replica.py" verificar "$d/local/custo-64-a" "$d/local/custo-64-a/custo-verificado.json"
```

A réplica reutiliza a preparação por Git e os auxiliares do coletor para DIRTS, validação, descoberta e expansão. O plano fixa primeiro pai, SHA, imagem Linux/amd64 por ID e hashes das entradas. Cada alvo inicia em container próprio, com cache Maven semeado pela imagem e, quando aplicável, estado DIRTS criado no próprio primeiro pai. O alvo é extraído em árvore limpa, ocupa o mesmo caminho de trabalho antes usado pelo pai e recebe apenas o diretório `.dirts`, com verificação do selo antes e depois da troca. Planos gerados com versões anteriores do runner precisam ser refeitos. Na posição 100, o diff já classificado como incompatível aciona o caminho integral, com inventário/jdeps e materialização dos IDs do fallback.

O relógio monotônico do kernel tem resolução de 10 ms. A fase `startup` mede somente a criação de `/work` e a cópia das dependências semeadas para o cache Maven. A inicialização DIRTS, a preparação da árvore e o inventário/jdeps têm fases próprias. A janela total começa no início de `startup` e termina com a materialização dos IDs. Os preparativos do script antes de `startup`, criação do container, preparo dos tarballs, conferência offline e execução de testes ficam fora. O JSON guarda início, fim e duração de cada fase, além dos intervalos entre fases e da duração total.

Para uma futura comparação com o Modelo B, alinhe as operações e os limites de ambos os relógios antes de somar o startup comum e o custo de seleção. A cópia de cache, a compilação e a descoberta são exemplos de operações que podem aparecer nas duas medidas. Use os tempos por fase para identificar a sobreposição. Se uma fase agrupar operações comuns e específicas sem separação observável, a comparação fica indisponível até resolver a sobreposição. Para SHAs reancorados, o custo descreve a réplica isolada, sem alegação de reuso cronológico.

O verificador offline exige o recibo, hashes de entradas e saídas, fases bem-sucedidas na ordem esperada, intervalos monotônicos e igualdade exata entre os IDs materializados, os reconstruídos do inventário e os do congelamento. O resultado é um JSON separado com disponibilidade histórica nula. A posição 96 é rejeitada antes de ler qualquer artefato de seleção.

```powershell
python -B -m unittest discover -s evidencias/KAN-18 -p test_custo_replica.py -v
```

No Windows, configure `POSIX_SH` com o caminho para um shell POSIX disponível, como o Dash do Git for Windows. A regressão confere a sintaxe do runner gerado e extrai um tar de fixture com um arquivo removido no alvo.
