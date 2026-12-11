# III. Resultados e discussão

## A. Classificação com a imagem inteira

A linha de base obteve F1-macro de 0,989 ± 0,005 e acurácia de 98,8 ± 0,5% (Tabela 1). Nenhuma das 420 avaliações de imagens sem tumor (140 imagens × 3 sementes) foi classificada como tumor. O erro dominante foi glioma classificado como meningioma: 16 dos 18 gliomas perdidos nas três sementes. O valor está acima dos 92,97% de F1-macro relatados com uma rede de 8 mil parâmetros na mesma base [NanoNet], mas os protocolos podem diferir.

[Tabela 1]

## B. Segmentação

A U-Net obteve Dice de 0,874 ± 0,004, ou 0,855 ± 0,006 sem as máscaras vazias (Tabela 2). O desempenho variou muito entre as classes: Dice de 0,938 no meningioma, que é bem delimitado, e de 0,741 no glioma, cujas bordas infiltrativas tornam a anotação e a predição incertas. O pior caso foi o glioma no plano axial (0,658), e 4,5% dos gliomas ficaram sem nenhuma região detectada. As falsas detecções em imagens sem tumor foram 0,7% (3 de 420).

[Tabela 2]

## C. Classificação guiada

O recorte reduziu a F1-macro para 0,967 ± 0,004 (Tabela 3). A diferença em relação à linha de base foi de −0,021 ± 0,001, com IC 95% abaixo de zero em todas as sementes (no pior caso, [−0,033; −0,008]) e McNemar p ≤ 8,2 × 10⁻⁴. Somando as sementes, o recorte transformou 92 acertos em erros e corrigiu 20 erros. A revocação caiu nas três classes com tumor, e a maior perda foi na pituitária (de 0,997 para 0,952). Por plano, a linha de base foi estável (F1-macro de 0,987 a 0,990), e a maior perda do recorte ocorreu no axial (de 0,990 para 0,961), plano em que a segmentação do glioma é pior. O controle com a máscara real também ficou abaixo da linha de base (0,962 ± 0,004). Portanto, a perda não se explica só pelos erros de segmentação.

[Tabela 3]

## D. Onde e por que o recorte errou

Os casos que mudaram de acerto para erro tiveram Dice mediano de 0,892, contra 0,930 nos que permaneceram corretos. Nas 151 avaliações de imagens com tumor com Dice abaixo de 0,5, a acurácia da Etapa 3 foi de 0,907, contra 0,960 da Etapa 1 nos mesmos casos. Nas 59 caixas de imagens com tumor com menor lado abaixo de 32 pixels, a acurácia caiu para 0,797. Máscaras ruins geram recortes ruins. A Fig. 2 mostra um componente espúrio que alonga a caixa de um meningioma, levando a erro (terceira linha).

A segmentação, porém, não explica tudo. A pituitária teve 40 casos piorados e nenhum corrigido, mesmo com Dice típico de 0,86. Na Fig. 2 (quarta linha), a máscara está correta (Dice 0,87), mas o recorte elimina a localização na sela túrcica, e o tumor passa a ser confundido com meningioma. A localização anatômica e o tecido ao redor são informação diagnóstica, o que concorda com o ganho obtido ao incluir a região peritumoral na classificação [Cheng]. Também a revocação de "sem tumor" depende de um atalho: 417 das 420 imagens sem tumor tiveram máscara prevista vazia e chegaram inteiras ao classificador, que pode ter aprendido que "imagem inteira" significa ausência de tumor.

[Fig. 2]

## E. Limitações

A BRISC não identifica pacientes. Cortes do mesmo paciente podem estar no treino e no teste, o que tende a inflar os resultados e torna o IC por bootstrap otimista. Esse IC mede só a incerteza da amostra de teste, não a variação entre treinos. Num ensaio entre duas sementes da própria Etapa 1, a diferença de F1-macro foi de −0,006, com IC também excluindo o zero. A diferença da Etapa 3 é cerca de três vezes maior e tem o mesmo sinal nas três sementes. Usamos uma única base, sem validação externa, e um teste de 1.000 imagens com classes desbalanceadas (de 140 a 306 por classe). A Etapa 3 depende da qualidade das máscaras previstas, sobretudo no glioma, cujas anotações podem ser imprecisas. As máscaras vazias elevam o Dice total. Por fim, duas sementes da Etapa 1 escolheram épocas próximas do limite de 50.
