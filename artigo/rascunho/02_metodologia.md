# II. Metodologia

A Fig. 1 resume o desenho experimental. Os dois ramos partem da mesma imagem e são avaliados no mesmo teste. Só muda a entrada do classificador: a imagem inteira (Etapa 1) ou um recorte guiado pela máscara prevista (Etapas 2 e 3).

## A. Dados e pré-processamento

Usamos a BRISC 2025 [BRISC], com 6.000 imagens de ressonância magnética ponderadas em T1 em três planos e quatro classes: glioma, meningioma, pituitária e sem tumor. As imagens com tumor têm máscara anotada. Mantivemos a divisão oficial de 5.000 imagens de treino e 1.000 de teste (254, 306, 140 e 300 por classe, na ordem acima). Do treino, separamos 15% para validação, estratificando por classe e plano (semente 42). Cópias exatas, identificadas por MD5, ficaram na mesma partição, e 9 imagens de treino idênticas a imagens de teste foram excluídas. O resultado foi 4.241 imagens de treino, 750 de validação e 1.000 de teste.

As imagens foram convertidas para tons de cinza e completadas com preto até ficarem quadradas, sem distorção. Depois foram redimensionadas para 224×224 (classificação) ou 256×256 (segmentação), com o canal replicado para usar pesos da ImageNet. As imagens sem tumor receberam máscaras vazias. A normalização usou a média e o desvio-padrão do treino. O aumento de dados, só no treino, aplicou espelhamento horizontal, rotação de até 15° e variação de brilho e contraste de ±20%. Na segmentação, a mesma transformação geométrica foi aplicada à imagem e à máscara.

## B. Etapa 1: classificação com a imagem inteira

Entre as redes leves sugeridas [ResNet], [MobileNetV2], [MobileNetV3], escolhemos a EfficientNet-B0 [EfficientNet], pré-treinada na ImageNet, pela relação entre acurácia e tamanho. A última camada foi trocada por uma de 4 saídas, e a rede ficou com 4.012.672 parâmetros. A perda foi a entropia cruzada com pesos w_c = N / (K · n_c), calculados no treino, para compensar o desbalanceamento. O otimizador foi o AdamW, com taxa de aprendizado de 10⁻⁴ na cabeça e 10⁻⁵ no restante, lotes de 32 e até 50 épocas. A época escolhida foi a de maior F1-macro na validação, com parada após 10 épocas sem melhora.

## C. Etapa 2: segmentação

Usamos uma U-Net [U-Net] com codificador EfficientNet-B0 pré-treinado (6.251.469 parâmetros) para segmentar tumor × fundo. A rede foi treinada com as quatro classes, inclusive as imagens sem tumor com máscara vazia, para aprender também a não detectar. A perda foi Dice + entropia cruzada binária, com o mesmo regime de otimização da Etapa 1 e lotes de 16. A época foi escolhida pelo Dice na validação, e o limiar de binarização foi o que maximizou o Dice na validação (grade de 0,1 a 0,9). No teste, a probabilidade foi levada à resolução original antes da binarização. Um par de máscaras vazias (real e prevista) vale Dice 1, e uma máscara vazia contra uma não vazia vale 0.

## D. Etapa 3: classificação guiada pela segmentação

A caixa do recorte é a menor caixa que envolve todos os pixels da máscara prevista, ampliada em 15% da largura em cada lateral e em 15% da altura em cima e embaixo, e limitada às bordas da imagem. O recorte, feito na resolução original, foi completado até ficar quadrado e redimensionado para 224×224. Quando a máscara prevista é vazia, o classificador recebe a imagem inteira.

O classificador, os hiperparâmetros, os pesos por classe e o aumento de dados são os da Etapa 1. O treino parte novamente da ImageNet, de modo que só a entrada muda. A normalização foi recalculada nos recortes de treino. Treino, validação e teste usam máscaras previstas pela U-Net da mesma semente, o que simula o uso real, em que não há anotação. Como controle, o mesmo modelo foi testado com recortes da máscara real, para separar o efeito do recorte do efeito dos erros de segmentação.

## E. Avaliação

A métrica principal é a F1-macro, que dá o mesmo peso a cada classe. Também reportamos a acurácia, a acurácia balanceada, as métricas por classe e a AUC-ROC do glioma, nossa classe de interesse. Na segmentação, reportamos Dice e IoU por imagem e a porcentagem de falsas detecções em imagens sem tumor. Cada etapa foi treinada com as sementes 0, 1 e 2, e os resultados são dados como média ± desvio-padrão.

A comparação entre as Etapas 1 e 3 é pareada: mesma semente e mesmas 1.000 imagens. Aplicamos o teste de McNemar exato [McNemar] aos casos discordantes, e um bootstrap pareado (1.000 reamostragens do teste) fornece o IC 95% da diferença de F1-macro. Os experimentos usaram PyTorch 2.11, torchvision 0.26 e uma GPU RTX 4060 Ti. Cada treino levou, por semente, cerca de 13 min na Etapa 1, de 16 a 29 min na Etapa 2 e 11 min na Etapa 3, e o tempo de inferência foi medido em fp32 com lote de 1 imagem. O código, a divisão (splits.csv) e as planilhas estão no repositório do projeto [REPO].
