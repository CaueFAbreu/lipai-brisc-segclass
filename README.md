# Classificação de tumores cerebrais guiada por segmentação (BRISC 2025)

Projeto final do Onboarding LIPAI (2S-2026). Pergunta: **regiões de interesse obtidas por
segmentação melhoram a classificação em relação à imagem completa?**

Resposta: **não**. No mesmo teste de 1.000 imagens, a F1-macro caiu de 0,989 para 0,967 com o
recorte guiado. O IC 95% da diferença ficou abaixo de zero e o McNemar deu p < 0,001 nas 3 sementes.

| Etapa | Modelo | Resultado no teste (média ± DP, 3 sementes) |
|---|---|---|
| 1. Classificação, imagem inteira | EfficientNet-B0 (4,01 M parâmetros) | F1-macro 0,989 ± 0,005 |
| 2. Segmentação binária | U-Net + EfficientNet-B0 (6,25 M) | Dice 0,874 ± 0,004 |
| 3. Classificação no recorte da máscara prevista | EfficientNet-B0 | F1-macro 0,967 ± 0,004 (ΔF1 −0,021) |
| 3. Controle: recorte da máscara real | EfficientNet-B0 | F1-macro 0,962 ± 0,004 |

Os números vêm das planilhas em `resultados/` (P1–P4).

## Estrutura

```
splits.csv                    divisão congelada (arquivo, classe, particao)
etapa1_classificacao.ipynb    Etapa 1: classificação com a imagem inteira
etapa2_segmentacao.ipynb      Etapa 2: segmentação (U-Net), máscaras previstas do teste
etapa3_guiada.ipynb           Etapa 3: recorte guiado, controle com máscara real, comparação
scripts/
  inspecionar_brisc.py        diagnóstico do dataset (contagens, formatos, duplicatas MD5)
  gerar_splits.py             gera o splits.csv (já versionado; não precisa rodar de novo)
  recorte.py                  regra da caixa do recorte (+15% de margem)
  comparacao.py               McNemar exato, bootstrap pareado do ΔF1, planilha P4
  tabelas_artigo.py           Tabelas 1–3 do artigo a partir das planilhas
  figura1.py, figura2.py      figuras do artigo
  rascunho_docx.py            rascunhos do artigo (markdown) para .docx
  montar_artigo.py            artigo no modelo IEEE (Word) a partir dos rascunhos e tabelas
  slides.py                   apresentação final (8 slides) a partir das planilhas
tests/                        testes (pytest)
resultados/etapa{1,2,3}/      planilhas P1–P4, predições, matrizes de confusão, painéis, curvas
artigo/                       tabelas, figuras, referências e rascunhos do artigo
apresentacao/                 apresentacao.pptx e os gráficos dos slides
```

Não versionados (`.gitignore`): `data/`, `checkpoints/`, `mascaras_previstas/`, `recortes/` e as
pastas de entrega.

## Dados

BRISC 2025 (Fateh et al., *Scientific Data*, 2026; Mendeley Data,
[doi:10.17632/c7dj4pwhcv.1](https://doi.org/10.17632/c7dj4pwhcv.1), licença CC BY 4.0). Extraia em
`data/brisc2025/`, de modo que existam `data/brisc2025/classification_task/{train,test}/<classe>/`
e `data/brisc2025/segmentation_task/{train,test}/{images,masks}/`.

## Ambiente

Python 3.13 e GPU NVIDIA com CUDA 12.8. Os resultados foram obtidos numa RTX 4060 Ti 8 GB.

```
python -m venv .venv
.venv\Scripts\activate            # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

O kernel usa cerca de 9 GB de RAM durante o treino.

## Ordem de execução

1. (Opcional) `python scripts/inspecionar_brisc.py` e `python scripts/gerar_splits.py`. O
   `splits.csv` versionado é a divisão usada; não a refaça.
2. `etapa1_classificacao.ipynb`: 3 sementes, cerca de 13 min cada.
3. `etapa2_segmentacao.ipynb`: 3 sementes, de 16 a 29 min cada. Grava as máscaras previstas em
   `mascaras_previstas/etapa2/s<semente>/`.
4. `etapa3_guiada.ipynb`: depende dos checkpoints da Etapa 2 e das predições da Etapa 1. 3 sementes,
   cerca de 12 min cada.
5. Artigo: `python -m scripts.tabelas_artigo`, `python -m scripts.figura1`,
   `python -m scripts.figura2`, `python -m scripts.rascunho_docx` e `python -m scripts.montar_artigo`
   (usa `artigo/modelo_ieee_a4.docx`, o modelo IEEE Conference A4 salvo pelo Word no formato padrão;
   o PDF é exportado pelo Word).
6. Apresentação: `python -m scripts.slides` (depois do passo 5, pois usa as figuras do artigo).

Para testar o código sem o treino completo, defina `ETAPA1_RAPIDO=1` (o mesmo vale para
`ETAPA2_RAPIDO` e `ETAPA3_RAPIDO`) antes de abrir o notebook. Ele roda 1 semente e 1–2 épocas (a
Etapa 3 também usa só 64 imagens por partição) e grava os resultados numa subpasta `_rapido/`.

## Verificações

```
pytest tests
ruff check scripts tests
ruff format --check scripts tests
```

Use `pytest tests`, e não `pytest` puro, para não coletar cópias de testes em pastas de entrega.

## Protocolo e reprodutibilidade

- Divisão oficial da BRISC (5.000 treino / 1.000 teste). A validação é 15% do treino, estratificada
  por classe × plano (semente 42). Cópias exatas (MD5) ficam na mesma partição, e 9 imagens de treino
  idênticas a imagens do teste foram excluídas.
- Normalização e pesos por classe calculados só no treino. Época e limiar escolhidos na validação;
  o teste é usado uma vez por configuração.
- Sementes 0, 1 e 2, com cuDNN determinístico. O treino usa precisão mista (AMP), que pode causar
  pequenas diferenças entre máquinas.
- Comparação Etapa 1 × Etapa 3 pareada por semente: McNemar exato e IC 95% do ΔF1-macro por
  bootstrap pareado (1.000 reamostragens).
- Limitação: a BRISC não identifica pacientes, então cortes do mesmo paciente podem estar em
  partições diferentes.
