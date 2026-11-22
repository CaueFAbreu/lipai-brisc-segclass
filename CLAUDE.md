# Projeto Final — Onboarding LIPAI (2S-2026): Classificação guiada por segmentação

Fontes oficiais (em `../`): `Projeto_Final_Onboarding_LIPAI_Apresentacao.pdf` (vale em caso de
divergência) e `Projeto Final-Onboarding-LIPAI-Doc-Regras.pdf` (detalhes).

## Pergunta e hipótese
- Pergunta: regiões de interesse obtidas por segmentação melhoram a classificação em relação à
  imagem completa?
- H1: a classificação guiada obtém F1-macro superior no mesmo teste. H0: não obtém.
- Analisar também o desempenho por classe. A classe de interesse ainda será escolhida pelo aluno
  e deve ser declarada antes da avaliação final (o documento sugere atenção à sensibilidade do
  glioma).

## Escolhas (confirmadas em 2026-11-10)
| Item | Escolha | Parâmetros |
|---|---|---|
| Dataset | BRISC 2025 (Mendeley Data), divisão oficial, sem combinar com outras bases | 6.000 imagens, 4 classes × 3 planos |
| Classificação | EfficientNet-B0, pesos ImageNet (torchvision) | ~4,0 M |
| Segmentação | U-Net com encoder EfficientNet-B0 (segmentation_models_pytorch) | ~6,25 M |

Limite: ≤ 12 M de parâmetros por modelo (ensemble opcional: soma ≤ 20 M). Contar os parâmetros no
código e usar esse número, não o da tabela.

## Dataset: particularidades da BRISC 2025
- Classes: glioma, meningioma, pituitária, sem tumor. Planos: axial (`ax`), coronal (`co`), sagital
  (`sa` nos arquivos; o documento escreve `as`). Pastas das classes: `glioma`, `meningioma`,
  `no_tumor`, `pituitary`.
- Inspeção (2026-11-22, `scripts/inspecionar_brisc.py`): 6.000 imagens (5.000 treino, 1.000 teste),
  totais por classe batem com o documento, mas a distribuição por plano não (ex.: glioma ax 479 × 432).
  Usamos o plano do nome do arquivo. 659 imagens não quadradas; metade RGB, metade L.
  Duplicatas exatas (MD5): 46 grupos — 34 só no treino, 5 só no teste, 7 entre treino e teste
  (9 arquivos de treino).
- Imagens `.jpg`, máscaras `.png` com o mesmo nome-base. Padrão do nome:
  `brisc2025_<split>_<índice>_<tumor>_<plano>_t1`.
- `classification_task/` separa por classe; `segmentation_task/` tem só as 4.793 imagens com tumor.
- "Sem tumor" não tem máscara: gerar máscaras vazias (toda zero).
- "Sem tumor" inclui cistos e abscessos, o que favorece falsas detecções.
- Sem ID de paciente: manter a divisão oficial e considerar o risco de vazamento ao separar a
  validação a partir do treino. Discutir no artigo.
- Reportar obrigatoriamente: falsas detecções em "sem tumor", sensibilidade do glioma e resultados
  por plano.

## Protocolo fixo (não alterar sem decisão explícita)
- **Divisão:** `splits.csv` (colunas `arquivo, classe, particao`), versionado. Nenhuma etapa refaz
  a divisão. Teste usado uma vez por configuração final; época, limiar e hiperparâmetros só na
  validação.
- **Anti-vazamento:** normalização e pesos por classe calculados só no treino. Augmentation só no
  treino (flip horizontal, rotação ≤ 15°, brilho/contraste); na segmentação, a mesma transformação
  geométrica na imagem e na máscara.
- **Etapa 1 (classificação, imagem completa):** 224×224, AdamW, batch 32, até 50 épocas, early
  stopping pela F1-macro na validação (paciência 10). Entropia cruzada com pesos
  w_c = N / (K × n_c). Taxa de aprendizado: cabeça 1e-4 e backbone 1e-5 (padrão, a confirmar com
  o professor; os PDFs pedem "taxa menor no backbone" e citam lr 1e-4).
- **Etapa 2 (segmentação binária):** 256×256, perda Dice + BCE, todas as classes (inclusive máscaras
  vazias). Limiar 0,5 ou o que maximiza o Dice na validação. Salvar as máscaras previstas do teste.
  Regra das máscaras vazias: vazia/vazia = 1; vazia/não vazia = 0; não vazia/vazia = 0;
  não vazia/não vazia = fórmula normal. Painel: imagem | real | prevista | sobreposição
  (VP verde, FP vermelho, FN azul).
- **Etapa 3 (classificação guiada):** caixa da máscara prevista (envolvendo todos os componentes),
  com +15% de margem em cada lado, limitada às bordas, redimensionada para 224×224. Máscara prevista
  vazia → imagem inteira (contar e reportar). Mesmo modelo, regime, hiperparâmetros e pesos da
  Etapa 1. Teste sempre com a máscara prevista. Controle: avaliar com recortes da máscara real.
- **Comparação 1 × 3:** diferença por métrica (F1-macro, acurácia balanceada, métricas por classe);
  IC 95% por bootstrap pareado (1.000 reamostragens, mesmas observações nos dois modelos) da
  diferença de F1-macro; McNemar (α = 0,05) como análise complementar. Listar os casos que mudaram
  de decisão (acerto → erro, erro → acerto) por classe e relacioná-los ao Dice. Sementes não são
  observações independentes do teste: parear execuções comparáveis. O bootstrap deveria agrupar por
  paciente, mas a BRISC não tem ID: registrar como limitação.
- **Reprodutibilidade:** 3 sementes (0, 1, 2), média ± DP. Registrar versões do PyTorch e do
  torchvision, dispositivo, tempo de treino, nº de parâmetros e tempo médio de inferência por imagem.

## Métricas obrigatórias
- **Classificação:** acurácia, acurácia balanceada, F1-macro (principal), precisão, revocação e F1
  por classe; matriz de confusão em contagens e normalizada por linha. Complementar: AUC-ROC da
  classe de interesse.
- **Segmentação:** Dice e IoU por imagem, agregados no total e por classe; Dice sem máscaras reais
  vazias; % de FP em imagens sem tumor (máscara real vazia e prevista não vazia).
- **BRISC:** resultados por plano (ax, co, as), sensibilidade do glioma, falsas detecções em "sem tumor".

## Planilhas (uma linha por execução: modelo × regime × semente)
- **P1_classificacao:** id_execucao, modelo, semente, n_parametros, epoca_escolhida,
  tempo_treino_min, tempo_inferencia_ms, acuracia, acuracia_balanceada, f1_macro,
  precisao_[classe], revocacao_[classe], f1_[classe], auc_classe_interesse, arquivo_matriz_confusao.
- **P2_segmentacao:** id_execucao, modelo, semente, n_parametros, limiar, dice_total,
  dice_sem_mascaras_vazias, iou_total, dice_[classe], iou_[classe], fp_mascaras_vazias_pct,
  arquivo_paineis.
- **P3_guiada:** id_execucao, modelo, semente, origem_mascara_treino, origem_mascara_teste,
  n_recortes_vazios_teste, mesmas métricas da P1, delta_f1_macro_vs_P1,
  delta_rev_classe_interesse_vs_P1, mcnemar_b, mcnemar_c, mcnemar_p, ic95_delta_f1_macro_vs_P1.
- **P4_por_imagem:** arquivo, classe_real, pred_etapa1, prob_classe_interesse_etapa1, dice, iou,
  pred_etapa3, prob_classe_interesse_etapa3, mudou_decisao, id_execucao, semente_etapa1,
  semente_etapa3. É a fonte do McNemar (b = acertos só na Etapa 1, c = acertos só na Etapa 3) e
  dos exemplos da Fig. 2.
- Adaptar às classes da BRISC; prever colunas ou planilha por plano. As tabelas do artigo saem
  das planilhas, nunca de números digitados.

## Cronograma e entregas (Teams)
| Semana | Etapa | Entregáveis |
|---|---|---|
| 1 | Classificação | `splits.csv`, notebook da Etapa 1, P1, matrizes de confusão |
| 2 | Segmentação | notebook da Etapa 2, máscaras previstas do teste, P2, painel de sobreposições |
| 3 | Classificação guiada | notebook da Etapa 3, recortes, P3, McNemar e IC da diferença de F1-macro |
| 4 | Artigo e apresentação | artigo IEEE de 4 páginas, apresentação, repositório |

## Artigo e apresentação
- **Artigo:** IEEE Conference, 2 colunas, 4 páginas incluindo referências. Resumo de 150–200
  palavras em 4 frases (contexto; o que foi feito; número principal com p do McNemar; resposta à
  pergunta). Seções: Introdução, Metodologia (Fig. 1: fluxo imagem → segmentação → recorte →
  classificação, ao lado da linha de base), Resultados e discussão (Tabelas 1–3), Conclusão.
- **Fig. 2:** grade 4×4 (imagem, máscara real, máscara prevista, sobreposição), com ao menos 2
  acertos e 2 erros, um caso em que a Etapa 3 corrigiu e um em que errou, e se possível um
  exemplo por classe.
- **Discussão:** onde a Etapa 3 ganhou ou perdeu por classe e se os casos que mudaram têm Dice alto
  ou baixo; contexto perdido no recorte; limitações obrigatórias (tamanho e características do
  dataset, distribuição das classes, ausência de validação externa, dependência das máscaras
  previstas, perda de contexto, anotações imprecisas ou imagens relacionadas, efeito das máscaras
  vazias, tamanho do teste, desbalanceamento).
- **Referências:** 8–12, formato IEEE. Lista-base de 8 (Seção 8.6 do documento de regras) +
  referência original da BRISC 2025 + 2–4 trabalhos recentes no mesmo dataset.
- Link para o repositório com código, `splits.csv` e planilhas.
- **Apresentação:** 10 min + 5 de perguntas, até 8 slides (problema e hipótese, dataset e
  protocolo, Etapa 1, Etapa 2, Etapa 3 e Tabela 3 (2), exemplos, conclusão). O último slide
  responde à pergunta central em uma frase.

## Perguntas abertas para o professor
1. O trabalho é individual ou em grupo? Os documentos usam os dois termos.
2. Na Etapa 1, o lr 1e-4 vale para a cabeça, com uma taxa menor no backbone (padrão adotado:
   1e-5), ou para a rede inteira?

## Decisões pendentes (decidir no passo em que surgirem)

## Decisões tomadas (2026-11-22, Etapa 1)
- Ambiente local: `.venv` com PyTorch 2.11 + CUDA 12.8, RTX 4060 Ti 8 GB.
- Cinza → 3 canais: replicar o canal; normalização com média/DP do treino.
- Validação: 15% do treino oficial, estratificada por classe × plano, `random_state=42`;
  duplicatas idênticas na mesma partição. Resultado: treino 4.241, validação 750, teste 1.000.
- As 9 imagens de treino idênticas a imagens do teste ficam em `splits.csv` com
  `particao = excluida_duplicata_teste` (regra 3 da divisão; teste oficial intacto).
- Imagens não quadradas: completar com preto até ficarem quadradas e redimensionar para 224 (sem distorção).
- Classe de interesse: **glioma** (confirmada em 2026-11-22). Motivos: o documento exige a
  sensibilidade do glioma na BRISC; é o tipo mais agressivo (FN mais custoso); bordas
  infiltrativas tornam a relação Dice × decisão interessante na Etapa 3. A P1 também guarda
  AUC e revocação de todas as classes.
- Máscaras de treino e validação da Etapa 3: previstas (recomendado) ou reais.

## Situação atual
- 2026-11-10: tema, dataset e arquiteturas escolhidos. CLAUDE.md criado e revisado no
  encerramento da sessão. Nada implementado. Decidido não combinar datasets. Parkinson e ISIC
  descartados: não estão entre os datasets permitidos, e a base NTUA (Parkinson), inspecionada,
  mostrou problemas de qualidade.
- 2026-11-22: Etapa 1 concluída (modo compactado, a pedido, por prazo). `splits.csv` gerado e
  congelado; `etapa1_classificacao.ipynb` executado com 3 sementes (~12,7 min cada).
  Teste: F1-macro 0,9887 ± 0,0047; acurácia 98,77 ± 0,51%; revocação do glioma 0,9764 ± 0,0208;
  0/420 falsas detecções em sem tumor; erro dominante glioma → meningioma (16 de 18 gliomas
  perdidos). Épocas escolhidas 40/47/49 (2 sementes bateram o limite de 50).
  Pacote para o Teams: `entrega_semana1_etapa1.zip`. Guia de estudo (Claude Docs):
  https://claude.ai/artifact/MENdTr5uL96vHBQQ1oMQoC
- Git iniciado, mas sem nenhum commit ainda.
- O notebook é gerado por um script no scratchpad da sessão (montar_nb_etapa1.py), que pode ter
  sido apagado; editar o .ipynb diretamente daqui em diante.

## Próximos passos
1. Enviar a Entrega 1 no Teams (zip pronto).
2. Primeiro commit (splits.csv, scripts/, notebook, resultados/etapa1 sem checkpoints).
3. Perguntar ao professor sobre o lr (cabeça × rede inteira) e sobre o limite de 50 épocas,
   já que 2 sementes ainda escolheram épocas no fim.
4. Etapa 2 (segmentação): máscaras vazias para sem tumor, U-Net com encoder EfficientNet-B0.

## Ideias para depois
- Ensemble por soft voting de imagem completa + recorte (EfficientNet-B0 × 2 ≈ 8 M ≤ 20 M).
- Grad-CAM da Etapa 1 comparado à máscara real (IoU), para ver se o classificador olha o tumor.
- Validação externa em outra base: só como trabalho futuro no artigo (decidido não combinar).
