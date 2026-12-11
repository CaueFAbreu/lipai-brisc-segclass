# Referências do artigo: candidatas e seleção

Pesquisa feita em 2026-12-08 por subagente, que abriu as páginas listadas em "Fonte". O aluno
completa e confere pelo Google Scholar. Limite do artigo: 8 a 12 referências (regras, Seção 8.6).

Legenda: ✅ metadados confirmados na fonte aberta · ⚠️ falta confirmar algum campo.

## Proposta de seleção (12)

A Seção 8.6 chama a lista-base de "base mínima". Por isso a proposta mantém as 7 referências-base
(a do BUSI sai, porque não usamos essa base) e completa com a BRISC, 2 trabalhos recentes na
BRISC, 1 trabalho de ROI × contexto e 1 referência clínica.

| # | Referência | Onde entra no texto |
|---|---|---|
| 1 | Fateh et al., BRISC (Sci. Data, 2026) | Metodologia: dataset |
| 2 | Ostrom et al., CBTRUS 2016–2020 | Introdução §1: incidência e gravidade |
| 3 | Nguyen-Le et al., NanoNet (BRISC) | Introdução §3: trabalhos na mesma base |
| 4 | Noriega Cedeño, StyleGAN2-ADA na BRISC | Introdução §3 e discussão (testes pareados) |
| 5 | Cheng et al., região tumoral aumentada | Introdução §2 e discussão: contexto ao redor do tumor |
| 6 | Ronneberger et al., U-Net | Metodologia: Etapa 2 |
| 7 | Tan e Le, EfficientNet | Metodologia: Etapas 1 e 3 |
| 8 | He et al., ResNet | Metodologia: escolha do backbone (alternativas leves) |
| 9 | Sandler et al., MobileNetV2 | Metodologia: escolha do backbone |
| 10 | Howard et al., MobileNetV3 | Metodologia: escolha do backbone |
| 11 | McNemar | Metodologia: avaliação |
| 12 | Dietterich, ensembles | Conclusão: trabalho futuro (soft voting) |

Ficam de fora, mas podem entrar no lugar de uma das anteriores: Efron e Tibshirani (bootstrap,
que de fato usamos), Louis et al. (OMS 2021), LoGSAM e Movahedisefat (segmentação na BRISC) e
Alshomrani (pipeline classificação + segmentação).

## 1. Dataset

✅ A. Fateh, Y. Rezvani, S. Moayedi, S. Rezvani, F. Fateh, M. Fateh, and V. Abolghasemi, "BRISC:
Annotated dataset for brain tumor segmentation and classification," *Sci. Data*, vol. 13, art. 361,
2026, doi: 10.1038/s41597-026-06753-y.
Fonte: https://arxiv.org/abs/2506.14318 (o campo "Journal ref" dá Sci. Data 13, 361; a página da
Nature pediu login). ⚠️ Mês de publicação não confirmado. Os números do artigo mudaram entre as
versões do arXiv; cite a versão publicada.

✅ (opcional, pode ir só como DOI no texto) BRISC 2025, Mendeley Data, v1, 2026,
doi: 10.17632/c7dj4pwhcv.1. Fonte: https://data.mendeley.com/datasets/c7dj4pwhcv/1 (CC BY 4.0). A
página tem um texto de metodologia com "chest and abdominal scans", provavelmente erro de cópia;
não usar essa descrição.

## 2. Trabalhos recentes na BRISC 2025

Todos são preprints. Só os resumos foram lidos, e em nenhum foi confirmado se usaram a divisão
oficial 5.000/1.000. ⚠️ Se a divisão não for a mesma, compare os números com cautela no texto.

✅ T. Nguyen-Le, H.-T. Huynh, and T.-N. Le, "NanoNet: Ultra-lightweight network for MRI brain tumor
classification toward edge AI," arXiv:2611.11071, 2026.
Fonte: https://arxiv.org/abs/2611.11071. Aceito no SOICT 2026, segundo os comentários do arXiv (⚠️
anais não confirmados). CNN inspirada no MobileNetV2, com 8.132 parâmetros. Acurácia 92,80% e
F1-macro 92,97%; em INT8, 89,70% e 90,22%.

✅ J. R. Noriega Cedeño, "Do synthetic brain MRIs reliably improve tumour classification? A
StyleGAN2-ADA class-plane augmentation study on BRISC 2025," arXiv:2605.23094, 2026.
Fonte: https://arxiv.org/abs/2605.23094. Imagens sintéticas por classe × plano. No MobileViTV2, o
ganho foi de +1,02 p.p. de acurácia (IC 95% 0,54–1,54; p = 0,0104 com correção de Holm). Nos
demais modelos não houve ganho robusto. Usa testes pareados. ⚠️ O resumo não traz a acurácia
absoluta.

✅ M. R. I. Bhuiyan et al., "LoGSAM: Parameter-efficient cross-modal grounding for MRI
segmentation," arXiv:2603.17576, 2026. Fonte: https://arxiv.org/abs/2603.17576. Dice de 80,32% na
BRISC, com MedSAM guiado por caixa.

✅ A. Movahedisefat, A. Fateh, and M. R. Mohammadi, "Enhancing MedSAM with a lightweight box
predictor for medical image segmentation," arXiv:2606.04705, 2026.
Fonte: https://arxiv.org/abs/2606.04705. Dice de 0,88 na BRISC. Um dos autores também assina a
BRISC.

## 3. ROI e contexto na classificação de tumor cerebral (outra base)

✅ J. Cheng et al., "Enhanced performance of brain tumor classification via tumor region
augmentation and partition," *PLoS ONE*, vol. 10, no. 10, art. e0140381, 2015,
doi: 10.1371/journal.pone.0140381. Fonte: https://pmc.ncbi.nlm.nih.gov/articles/PMC4598126/
Base Figshare, 3 classes, features clássicas. Ampliar a região do tumor para incluir o tecido ao
redor aumentou a acurácia (BoW: de 83,54% para 88,19%, e 91,28% com partição em anéis). Apoia a
nossa explicação de que o recorte apertado perde contexto.

⚠️ F. Alshomrani, "A unified pipeline for simultaneous brain tumor classification and segmentation
using fine-tuned CNN and residual UNet architecture," *Life*, vol. 14, no. 9, art. 1143, 2024,
doi: 10.3390/life14091143. Fonte: https://www.mdpi.com/2075-1729/14/9/1143. Só o resumo foi lido;
não foi confirmado se o trabalho compara recorte com imagem inteira.

## 4. Referências-base (formato IEEE)

⚠️ O. Ronneberger, P. Fischer, and T. Brox, "U-Net: Convolutional networks for biomedical image
segmentation," in *Proc. MICCAI*, ser. LNCS, vol. 9351, 2015, pp. 234–241,
doi: 10.1007/978-3-319-24574-4_28. Fonte: https://api.crossref.org/works/10.1007/978-3-319-24574-4_28
(volume 9351 não confirmado).

✅ K. He, X. Zhang, S. Ren, and J. Sun, "Deep residual learning for image recognition," in *Proc.
IEEE Conf. Comput. Vis. Pattern Recognit. (CVPR)*, 2016, pp. 770–778, doi: 10.1109/CVPR.2016.90.
Fonte: https://api.crossref.org/works/10.1109/CVPR.2016.90

✅ M. Sandler, A. Howard, M. Zhu, A. Zhmoginov, and L.-C. Chen, "MobileNetV2: Inverted residuals and
linear bottlenecks," in *Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR)*, 2018,
pp. 4510–4520, doi: 10.1109/CVPR.2018.00474. Fonte: https://api.crossref.org/works/10.1109/CVPR.2018.00474

✅ A. Howard et al., "Searching for MobileNetV3," in *Proc. IEEE/CVF Int. Conf. Comput. Vis. (ICCV)*,
2019, pp. 1314–1324, doi: 10.1109/ICCV.2019.00140. Fonte: https://api.crossref.org/works/10.1109/ICCV.2019.00140

✅ M. Tan and Q. Le, "EfficientNet: Rethinking model scaling for convolutional neural networks," in
*Proc. 36th Int. Conf. Mach. Learn. (ICML)*, PMLR, vol. 97, 2019, pp. 6105–6114.
Fonte: https://proceedings.mlr.press/v97/tan19a.html

⚠️ T. G. Dietterich, "Ensemble methods in machine learning," in *Multiple Classifier Systems (MCS)*,
ser. LNCS, vol. 1857, 2000, pp. 1–15, doi: 10.1007/3-540-45014-9_1.
Fonte: https://api.crossref.org/works/10.1007/3-540-45014-9_1 (volume 1857 não confirmado).

⚠️ Q. McNemar, "Note on the sampling error of the difference between correlated proportions or
percentages," *Psychometrika*, vol. 12, no. 2, pp. 153–157, 1947, doi: 10.1007/BF02295996.
Fonte: https://api.crossref.org/works/10.1007/BF02295996 (o mês de junho veio de uma anotação do
registro; melhor omitir o mês).

⚠️ B. Efron and R. J. Tibshirani, *An Introduction to the Bootstrap*. New York, NY, USA: Chapman &
Hall, 1993. Fonte: https://www.routledge.com/An-Introduction-to-the-Bootstrap/Efron-Tibshirani/p/book/9780412042317
(a página da editora diz 1ª edição em 1994; conferir o ano no Scholar).

## 5. Clínicas

⚠️ Q. T. Ostrom et al., "CBTRUS statistical report: Primary brain and other central nervous system
tumors diagnosed in the United States in 2016–2020," *Neuro-Oncology*, vol. 25, suppl. 4,
pp. iv1–iv99, 2023, doi: 10.1093/neuonc/noad149.
Fontes: https://academic.oup.com/neuro-oncology/article/25/Supplement_4/iv1/7288299 e
https://scholars.duke.edu/publication/1601211 (o suplemento diverge entre as fontes: "Suppl 4" na
OUP, "12 Suppl 2" no Duke; prevalece o da editora). Números do resumo:
- incidência de 24,83 por 100.000 para tumores primários do SNC;
- gliomas são 26,3% de todos os tumores;
- o glioblastoma é 50,9% dos tumores malignos;
- sobrevida relativa em 5 anos de 35,7% para tumores malignos.

✅ D. N. Louis et al., "The 2021 WHO classification of tumors of the central nervous system: A
summary," *Neuro-Oncology*, vol. 23, no. 8, pp. 1231–1251, 2021, doi: 10.1093/neuonc/noab106.
Fonte: https://pmc.ncbi.nlm.nih.gov/articles/PMC8328013/

## Para o aluno conferir no Google Scholar

- [ ] BRISC: mês e páginas da versão publicada na Sci. Data.
- [ ] NanoNet e Noriega: usam a divisão oficial? Qual a acurácia absoluta de Noriega?
- [ ] Algum trabalho revisado por pares na BRISC 2025, que substitua um preprint?
- [ ] Algum trabalho que compare recorte guiado × imagem inteira em RM de tumor cerebral.
- [ ] Volumes LNCS: 9351 (U-Net) e 1857 (Dietterich).
- [ ] CBTRUS: o suplemento correto pelo DOI.
- [ ] Efron e Tibshirani: 1993 ou 1994.
