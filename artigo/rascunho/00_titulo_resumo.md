# Título (opções)

- Recorte guiado por segmentação versus imagem inteira na classificação de tumores cerebrais em RM (14 palavras; recomendado)
- Classificação leve de tumores cerebrais em RM guiada por segmentação na base BRISC 2025 (14 palavras)
- Regiões de interesse obtidas por segmentação melhoram a classificação de tumores cerebrais em RM? (14 palavras)

# Resumo

Classificadores convolucionais de tumores cerebrais em ressonância magnética costumam usar a imagem inteira, o que pode apoiar a decisão em regiões fora da lesão, e recortes guiados por segmentação são uma alternativa cujo benefício raramente é testado de forma controlada. Na BRISC 2025, com 6.000 imagens e quatro classes, treinamos a mesma EfficientNet-B0, por transfer learning, na imagem completa e em recortes da região prevista por uma U-Net, com três sementes, e avaliamos as duas abordagens no mesmo teste de 1.000 imagens. A abordagem guiada obteve F1-macro de 0,967 ± 0,004, contra 0,989 ± 0,005 da linha de base (ΔF1 = −0,021; McNemar p < 0,001), com a maior perda na revocação da pituitária (de 0,997 para 0,952), e recortes de máscaras reais também ficaram abaixo da linha de base. Nessa base, o recorte guiado não melhorou a classificação, pois remove contexto anatômico útil ao diagnóstico, e H0 não foi rejeitada.

Palavras-chave: tumor cerebral, ressonância magnética, classificação, segmentação, U-Net, EfficientNet.
