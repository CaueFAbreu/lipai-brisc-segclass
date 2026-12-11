# Roteiro da apresentação (10 min + 5 min de perguntas)

Projeto final do Onboarding LIPAI 2S-2026: classificação guiada por segmentação na BRISC 2025.
Arquivo dos slides: `apresentacao/apresentacao.pptx`. A fala de cada slide também está nas notas do
apresentador; quem as gera é `scripts/slides.py`, com os números lidos das planilhas. Se mudar um
número aqui, mude também lá.

## Tempo por slide

| Slide | Conteúdo | Tempo | Acumulado |
|---|---|---|---|
| 1 | Problema e hipótese | 1:10 | 1:10 |
| 2 | Dataset e protocolo | 1:15 | 2:25 |
| 3 | Etapa 1: imagem inteira | 1:10 | 3:35 |
| 4 | Etapa 2: segmentação | 1:10 | 4:45 |
| 5 | Etapa 3: método | 1:05 | 5:50 |
| 6 | Etapa 3: resultado (Tabela 3) | 1:45 | 7:35 |
| 7 | Exemplos de acerto e erro | 1:15 | 8:50 |
| 8 | Conclusão e limitações | 1:00 | 9:50 |

O texto tem cerca de 1.170 palavras. Lido a 135 palavras/min, dá 8,7 min; com as pausas e a
indicação dos gráficos, fica perto de 9:50. Se o ensaio passar de 10 min, corte primeiro a última
frase do slide 2 (a dos testes estatísticos, que reaparece no slide 6) e a frase sobre o atalho no
slide 7.

Marcos de controle no ensaio: o slide 4 deve terminar perto de 4:45 e o slide 6 perto de 7:35.

## Fala

### Slide 1 · Problema e hipótese (1:10)

Bom dia a todos. Eu sou o Cauê, e o meu projeto responde a uma pergunta: recortes guiados por
segmentação melhoram a classificação de tumores cerebrais em ressonância magnética?

O contexto é clínico. Os gliomas são 26,3% dos tumores do sistema nervoso central, e entre os
tumores malignos a sobrevida em cinco anos é de só 35,7%. Distinguir glioma, meningioma e tumor de
pituitária, e separar esses casos dos exames sem tumor, muda o tratamento; o erro mais caro é
deixar passar um glioma.

Um classificador que vê a imagem inteira pode acertar pelos motivos errados, olhando o crânio, o
fundo ou artefatos. A ideia testada é segmentar o tumor primeiro e classificar só a região dele. O
risco é o oposto: o recorte também joga fora o contexto anatômico.

A hipótese H1 é que a classificação guiada tem F1-macro maior no mesmo teste; H0 é que não tem.

> Gesto: aponte as 4 imagens ao citar as classes. Leia H1 e H0 na faixa de baixo.

### Slide 2 · Dataset e protocolo (1:15)

Usei a BRISC 2025: seis mil imagens de RM ponderadas em T1, com quatro classes, três planos e
máscara do tumor anotada. Mantive o teste oficial de mil imagens e separei 750 imagens do treino
para validação, estratificando por classe e plano. A base não identifica pacientes, então procurei
cópias exatas por MD5: 9 imagens de treino eram idênticas a imagens do teste e foram excluídas.

O desenho está à direita. Os dois ramos partem da mesma imagem e terminam no mesmo teste. À
esquerda, a linha de base classifica a imagem inteira. À direita, a U-Net prevê a máscara, eu
recorto a caixa do tumor e o mesmo classificador decide no recorte. A rede, os hiperparâmetros e os
pesos por classe são os mesmos; só muda a entrada.

Normalização, pesos e aumento de dados foram calculados só no treino. Cada etapa rodou com três
sementes, e a comparação é pareada, imagem a imagem: teste de McNemar exato e intervalo de
confiança da diferença de F1 por bootstrap.

> Gesto: percorra o diagrama de cima para baixo, primeiro o ramo da esquerda, depois o da direita.

### Slide 3 · Etapa 1 (1:10)

A Etapa 1 é a linha de base. Usei uma EfficientNet-B0 pré-treinada na ImageNet, com 4,01 milhões
de parâmetros, bem abaixo do limite de 12. Troquei a última camada por quatro saídas e usei
entropia cruzada com pesos por classe, AdamW com taxa de dez elevado a menos quatro na cabeça e dez
vezes menor no backbone, e early stopping pela F1-macro da validação.

No teste, a F1-macro foi 0,989, com acurácia de 98,8%. A revocação do glioma, a classe de
interesse, foi 0,976. E nenhuma das 420 avaliações de imagens sem tumor virou tumor.

A matriz soma as três sementes. O erro que domina é glioma classificado como meningioma: 16 dos 18
gliomas perdidos. Ou seja, a linha de base já é muito forte, e sobra pouco espaço para o recorte
melhorar.

> Gesto: aponte a célula "16" (glioma → meningioma) na matriz.

### Slide 4 · Etapa 2 (1:10)

Na Etapa 2 treinei uma U-Net com codificador EfficientNet-B0, com 6,25 milhões de parâmetros e
perda Dice mais entropia cruzada binária. Ela foi treinada com as quatro classes: as imagens sem
tumor entram com máscara vazia, para a rede aprender também a não detectar. O limiar foi escolhido
na validação.

O Dice no teste foi 0,874. Sem as máscaras vazias, que valem 1 quando a rede acerta o vazio, fica
em 0,855. As falsas detecções em imagens sem tumor foram só 3 de 420.

O mapa à direita mostra o Dice por classe e por plano. O meningioma, bem delimitado, passa de 0,93
em todos os planos. O glioma é a classe difícil: tem bordas infiltrativas, Dice de 0,741 no geral e
0,658 no axial, e 4,5% dos gliomas ficaram sem nenhuma região detectada. Guardem esse ponto,
porque o recorte depende dessa máscara.

> Gesto: aponte a linha do glioma e a célula clara "0,658" (axial).

### Slide 5 · Etapa 3, método (1:05)

A Etapa 3 usa a máscara prevista para recortar. A regra foi fixada antes do treino: a menor caixa
que envolve toda a máscara, mais 15% de margem de cada lado, limitada à borda da imagem e
redimensionada para 224. Se a máscara sai vazia, o classificador recebe a imagem inteira; isso
aconteceu em 417 das 420 avaliações de imagens sem tumor.

O classificador é o mesmo da Etapa 1, com os mesmos hiperparâmetros e pesos por classe, treinado de
novo a partir da ImageNet. Usei máscaras previstas no treino, na validação e no teste, porque é
assim que o sistema funcionaria na prática, sem anotação.

E fiz um controle: o mesmo modelo testado com recortes da máscara real. Se a perda viesse só dos
erros da U-Net, o controle deveria recuperar o desempenho.

> Gesto: mostre uma caixa laranja e o recorte logo abaixo; depois a coluna "sem tumor" (imagem
> inteira).

### Slide 6 · Etapa 3, resultado (1:45)

Este é o resultado principal. No mesmo teste, a F1-macro caiu de 0,989 para 0,967. A diferença é
de −0,021, e é consistente: o intervalo de confiança de 95% fica abaixo de zero nas três sementes,
e o McNemar dá p menor que 0,001 em todas. Então H0 não é rejeitada; pelo contrário, o recorte
piorou.

Somando as sementes, o recorte transformou 92 acertos em erros e corrigiu só 20.

À esquerda, a revocação por classe: azul é a imagem inteira, laranja o recorte com máscara
prevista e verde o controle. As três classes com tumor perdem, e a maior perda é na pituitária, de
0,997 para 0,952.

À direita, por plano: a linha de base é estável nos três planos, e a perda do recorte é maior no
axial, de 0,990 para 0,961, justamente onde a segmentação do glioma é pior.

O ponto mais importante é o verde: com a máscara real, a F1 foi 0,962, também abaixo da linha de
base. Então a perda não é só culpa da segmentação.

> É o slide mais importante: fale devagar. Aponte a linha destacada da tabela, depois os pontos
> laranja e, por fim, os verdes.

### Slide 7 · Exemplos (1:15)

Para entender por quê, olhei os casos que mudaram de decisão. Cada linha mostra a imagem, a
máscara real, a prevista, a sobreposição e o recorte.

Primeiro mecanismo: máscara ruim gera recorte ruim. Os casos que passaram de acerto para erro têm
Dice mediano de 0,892, contra 0,930 dos que continuaram certos, e as caixas com menos de 32 pixels
acertam só 79,7%. Na terceira linha, um único pixel solto alonga a caixa do meningioma, e a rede
erra.

Segundo mecanismo, o mais interessante: contexto perdido. Na quarta linha, a máscara da pituitária
está boa, com Dice de 0,87, mas o recorte apaga a localização na sela túrcica e o tumor vira
meningioma. A pituitária teve 40 casos piorados e nenhum corrigido.

Terceiro: um atalho. As imagens sem tumor quase sempre chegam inteiras, então o classificador pode
aprender que imagem inteira significa ausência de tumor.

> Gesto: aponte o pixel solto na máscara prevista da 3.ª linha e o recorte alongado ao lado.

### Slide 8 · Conclusão (1:00)

Respondendo à pergunta: não. Na BRISC 2025, o recorte guiado reduziu a F1-macro de 0,989 para
0,967, e o controle indica que o motivo principal é o contexto anatômico perdido, não só a
segmentação. A melhor configuração foi a mais simples, a imagem inteira com transfer learning, que
ainda leva metade do tempo de inferência.

As limitações principais: a base não identifica pacientes, então pode haver cortes do mesmo
paciente no treino e no teste; usei uma única base, sem validação externa; e o intervalo por
bootstrap mede só a incerteza do teste.

Como trabalho futuro, proponho um classificador de duas entradas, imagem inteira mais recorte, e a
validação em outra base. O código, a divisão e as planilhas estão no repositório. Obrigado, fico à
disposição para perguntas.

## Perguntas prováveis (5 min)

Em 5 minutos cabem 3 a 5 perguntas. Responda em 20 a 40 segundos: primeiro a resposta direta,
depois o número que a sustenta. As perguntas estão em ordem de probabilidade.

**1. Se a segmentação tem Dice 0,87, por que o recorte piorou?**
Porque a perda não vem só da máscara. O controle com a máscara real, que é a segmentação perfeita,
teve F1 de 0,962, também abaixo do 0,989 da imagem inteira. O que o recorte remove é a localização
e o tecido ao redor. A pituitária mostra bem isso: a sela túrcica é a pista principal, e ela teve
40 casos piorados e nenhum corrigido.

**2. O controle com máscara real foi até um pouco pior que a máscara prevista (0,962 × 0,967). Por
quê?**
A diferença entre os dois é pequena (0,005, perto de um desvio-padrão de 0,004), então eu não
tiro conclusão dela. Minha hipótese é um descasamento: o classificador foi treinado com recortes
de máscaras previstas, e os recortes da máscara real têm outra forma e outro tamanho. Não medi
isso diretamente. O importante é que os dois ficam bem abaixo da linha de base.

**3. A base não identifica pacientes. Isso invalida o resultado?**
Não invalida a comparação, mas limita os números absolutos. Um possível vazamento afeta as duas
abordagens igualmente, porque elas usam a mesma divisão e o mesmo teste, então a diferença
pareada continua válida. O que fica otimista é o valor absoluto, como os 0,989. Removi as cópias
exatas por MD5 (9 imagens de treino iguais ao teste), mas cortes vizinhos do mesmo paciente podem
continuar lá.

**4. As sementes não são independentes. Como vocês tiraram a conclusão estatística?**
Não tratei as sementes como amostras. Pareei a semente s da Etapa 1 com a semente s da Etapa 3 e
fiz o teste dentro de cada par, imagem a imagem: McNemar exato nos casos discordantes e bootstrap
com mil reamostragens das mesmas imagens nos dois modelos. O resultado se repete nos três pares: IC
abaixo de zero e p ≤ 8,2 × 10⁻⁴. Como verificação extra, comparei duas sementes da própria Etapa 1
entre si: a diferença foi de −0,006 e o McNemar não foi significativo (p = 0,065), enquanto a
diferença da Etapa 3 é três vezes maior.

**5. Por que F1-macro, e não acurácia?**
Porque dá o mesmo peso a cada classe. O teste tem de 140 a 306 imagens por classe; a acurácia seria
dominada pelas classes grandes. O McNemar entra como análise complementar, sobre acerto e erro.

**6. Por que a EfficientNet-B0?**
Pela relação entre acurácia e tamanho: tem 4,0 M de parâmetros, dentro do limite de 12 M, e é a
mesma família do codificador da U-Net. A ResNet-18 está perto do teto, com 11,2 M. Não comparei
arquiteturas porque a pergunta era sobre a entrada, não sobre a rede; troquei só a entrada para
isolar o efeito do recorte.

**7. Por que usar máscaras previstas no treino, e não as reais?**
Para o classificador ver no treino o mesmo tipo de recorte que vai ver no teste, onde só existe a
máscara prevista. Treinar com a máscara real e testar com a prevista criaria uma diferença entre
treino e teste. As regras recomendam essa opção.

**8. E se a margem fosse maior que 15%?**
Provavelmente ajudaria, porque devolveria parte do contexto; na literatura, ampliar a região do
tumor para incluir o tecido ao redor melhorou a classificação (Cheng et al.). Mas a regra de
recorte foi fixada antes do treino, pelo protocolo, para não ajustá-la olhando o teste. Variar a
margem seria um bom experimento futuro, sempre escolhendo pela validação.

**9. O "sem tumor" quase sempre chega como imagem inteira. Isso não é trapaça?**
É um atalho, e eu o discuto como limitação. Em 417 das 420 avaliações, a máscara prevista veio
vazia e a imagem chegou inteira, então o formato da entrada já sugere a classe. Ele não muda a
conclusão: mesmo com esse atalho disponível, a Etapa 3 ficou abaixo da linha de base, e a perda
está quase toda nas três classes com tumor (no "sem tumor", a revocação foi de 1,000 para 0,995).

**10. Duas sementes da Etapa 1 pararam perto da época 50 (47 e 49). A linha de base não estaria
subtreinada?**
Se estivesse, a vantagem dela seria ainda maior com mais épocas, o que reforça a conclusão. O limite
de 50 épocas veio do protocolo, e registrei isso como limitação no artigo.

**11. Como o resultado se compara com outros trabalhos na BRISC?**
O NanoNet relata F1-macro de 92,97% com uma rede de 8 mil parâmetros; a nossa linha de base chega
a 0,989. Mas os protocolos podem ser diferentes (não sei se usaram a mesma divisão), então não
trato isso como prova de superioridade. A comparação válida é a interna: mesmo teste, mesmo
protocolo.

**12. Vale a pena o pipeline guiado em produção?**
Não, nesta base. Ele é pior e custa o dobro: 21,5 ms por imagem (U-Net + classificador) contra
10,9 ms da imagem inteira, medido em fp32 com lote de 1 numa RTX 4060 Ti.

**13. Por que o glioma é confundido com meningioma?**
É o par de classes mais parecido nesta base: foram 16 dos 18 gliomas perdidos na Etapa 1. O
glioma tem bordas infiltrativas e aparência variada, o que também aparece na segmentação. Na segmentação, o glioma também é o pior
(Dice 0,741), sobretudo no plano axial (0,658).

**14. O que você faria a seguir?**
Um classificador de duas entradas, com a imagem inteira para o contexto e o recorte para o
detalhe, combinadas na mesma rede; e a validação numa segunda base, com identificação de
pacientes, para medir a generalização.

### Se não souber a resposta

"Não medi isso diretamente, mas o que os dados mostram é..." e volte a um número que você conhece
(controle com máscara real, pituitária, McNemar). Não invente números.

## Números para ter na ponta da língua

| O quê | Valor |
|---|---|
| F1-macro: imagem inteira / recorte previsto / controle (máscara real) | 0,989 / 0,967 / 0,962 |
| ΔF1 (Etapa 3 − Etapa 1) | −0,021 ± 0,001; IC 95% [−0,033; −0,008] no pior caso |
| McNemar | p ≤ 8,2 × 10⁻⁴ nas 3 sementes |
| Decisões que mudaram (3 sementes) | 92 acerto → erro; 20 erro → acerto |
| Pituitária | revocação 0,997 → 0,952; 40 piorados, 0 corrigidos |
| Dice | total 0,874; sem vazias 0,855; glioma 0,741 (axial 0,658) |
| Falsas detecções em sem tumor | E1: 0/420 · E2: 3/420 |
| Divisão | 4.241 treino · 750 validação · 1.000 teste; 9 cópias excluídas |
| Parâmetros | EfficientNet-B0 4,01 M · U-Net 6,25 M |
| Inferência por imagem | 10,9 ms (inteira) × 21,5 ms (guiada) |
