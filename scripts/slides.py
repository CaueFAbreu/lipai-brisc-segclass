"""Gera a apresentação final (8 slides, 16:9) a partir das planilhas e figuras do projeto.

Os números vêm de resultados/ (exceto os clínicos, citados do CBTRUS). Cada slide tem, nas notas
do apresentador, o roteiro de fala (≈ 10 min no total). Uso: python -m scripts.slides  →
apresentacao/apresentacao.pptx
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

from scripts.figura2 import ESCOLHIDOS, NOMES, candidatos, paineis
from scripts.recorte import caixa_recorte
from scripts.tabelas_artigo import fmt, fmt_p, ic_mais_conservador, tabela3

RAIZ = Path(__file__).resolve().parent.parent
RES = RAIZ / "resultados"
SAIDA = RAIZ / "apresentacao"
FIGS = SAIDA / "figuras"

AUTOR = "Cauê F. Abreu · Universidade Federal de Uberlândia"
RODAPE = "Cauê F. Abreu · Classificação guiada por segmentação · BRISC 2025"
REPO = "github.com/CaueFAbreu/lipai-brisc-segclass"
FONTE = "Calibri"

# paleta: azul = imagem inteira (E1), laranja = recorte previsto (E3), verde = controle
SERIES = ["#257de0", "#f47230", "#00b894"]
MARINHO = RGBColor(0x12, 0x1F, 0x36)
TINTA = RGBColor(0x1E, 0x24, 0x30)
TINTA_2 = RGBColor(0x5B, 0x64, 0x72)
AZUL = RGBColor(0x25, 0x7D, 0xE0)
LARANJA = RGBColor(0xF4, 0x72, 0x30)
FUNDO_KPI = RGBColor(0xEE, 0xF4, 0xFC)
FUNDO_MSG = RGBColor(0xF3, 0xF5, 0xF8)
LINHA = RGBColor(0xD5, 0xDC, 0xE6)
BRANCO = RGBColor(0xFF, 0xFF, 0xFF)

CLASSES = ["glioma", "meningioma", "no_tumor", "pituitary"]
PLANOS = {"ax": "Axial", "co": "Coronal", "sa": "Sagital"}
L, W = 0.6, 12.133  # margem esquerda e largura útil (polegadas)


def _virgula(x: float, casas: int) -> str:
    return f"{x:.{casas}f}".replace(".", ",").replace("-", "−")


def _por_plano():
    """Abas por plano das planilhas: E1, E3 (máscara prevista), controle e Dice da E2."""
    p1 = pd.read_excel(RES / "etapa1" / "P1_classificacao.xlsx", sheet_name="P1_por_plano")
    p3 = pd.read_excel(RES / "etapa3" / "P3_guiada.xlsx", sheet_name="P3_por_plano")
    p2 = pd.read_excel(RES / "etapa2" / "P2_segmentacao.xlsx", sheet_name="P2_por_plano")
    return (
        p1,
        p3[p3["origem_mascara_teste"] == "prevista"],
        p3[p3["origem_mascara_teste"] == "real"],
        p2,
    )


def numeros() -> dict[str, str]:
    """Todos os números citados nos slides, calculados dos arquivos de resultados."""
    p1 = pd.read_csv(RES / "etapa1" / "P1_classificacao.csv")
    p2 = pd.read_csv(RES / "etapa2" / "P2_segmentacao.csv")
    p3 = pd.read_csv(RES / "etapa3" / "P3_guiada.csv")
    p4 = pd.read_csv(RES / "etapa3" / "P4_por_imagem.csv")
    splits = pd.read_csv(RAIZ / "splits.csv")
    prev = p3[p3["origem_mascara_teste"] == "prevista"]
    real = p3[p3["origem_mascara_teste"] == "real"]
    e1_plano, e3_plano, _, p2_plano = _por_plano()

    e1 = pd.concat(
        pd.read_csv(RES / "etapa1" / f"predicoes_teste_E1_effb0_transfer_s{s}.csv")
        for s in range(3)
    )
    gliomas_perdidos = e1[(e1["classe_real"] == "glioma") & (e1["pred"] != "glioma")]
    tumores = p4[p4["classe_real"] != "no_tumor"]
    pit = p4[p4["classe_real"] == "pituitary"]
    sem_tumor = p4[p4["classe_real"] == "no_tumor"]
    part = splits["particao"].value_counts()

    def f1_plano(df: pd.DataFrame, plano: str) -> float:
        return df.loc[df["plano"] == plano, "f1_macro"].mean()

    return {
        "n_treino": f"{part['treino']:,}".replace(",", "."),
        "n_val": f"{part['validacao']:,}".replace(",", "."),
        "n_teste": f"{part['teste']:,}".replace(",", "."),
        "n_excluidas": str(part["excluida_duplicata_teste"]),
        "param_e1": _virgula(p1["n_parametros"].iloc[0] / 1e6, 2),
        "param_e2": _virgula(p2["n_parametros"].iloc[0] / 1e6, 2),
        "f1_e1": fmt(p1["f1_macro"]),
        "acc_e1": fmt(p1["acuracia"], 1, pct=True),
        "acc_e1_media": _virgula(p1["acuracia"].mean() * 100, 1),
        "rev_glioma_e1": fmt(p1["revocacao_glioma"]),
        "fd_sem_tumor_e1": str(round(((1 - p1["revocacao_no_tumor"]) * 140).sum())),
        "glioma_para_men": str(int((gliomas_perdidos["pred"] == "meningioma").sum())),
        "gliomas_perdidos": str(len(gliomas_perdidos)),
        "dice_e2": fmt(p2["dice_total"]),
        "dice_sem_vazias": _virgula(p2["dice_sem_mascaras_vazias"].mean(), 3),
        "dice_glioma": _virgula(p2["dice_glioma"].mean(), 3),
        "dice_men": _virgula(p2["dice_meningioma"].mean(), 3),
        "dice_glioma_ax": _virgula(
            p2_plano.loc[p2_plano["plano"] == "ax", "dice_glioma"].mean(), 3
        ),
        "glioma_nao_det": _virgula(p2["tumor_nao_detectado_glioma_pct"].mean(), 1),
        "fp_sem_tumor": str(int(p2["n_fp_mascaras_vazias"].sum())),
        "sem_tumor_inteiras": str(int(sem_tumor["recorte_vazio"].sum())),
        "sem_tumor_aval": str(len(sem_tumor)),
        "f1_e3": fmt(prev["f1_macro"]),
        "f1_real": fmt(real["f1_macro"]),
        "delta_f1": fmt(prev["delta_f1_macro_vs_P1"]),
        "ic_delta": ic_mais_conservador(prev),
        "p_max": fmt_p(prev["mcnemar_p"].max()),
        "piorados": str(int((p4["transicao"] == "acerto→erro").sum())),
        "corrigidos": str(int((p4["transicao"] == "erro→acerto").sum())),
        "rev_pit_e1": _virgula(p1["revocacao_pituitary"].mean(), 3),
        "rev_pit_e3": _virgula(prev["revocacao_pituitary"].mean(), 3),
        "pit_piorados": str(int((pit["transicao"] == "acerto→erro").sum())),
        "pit_corrigidos": str(int((pit["transicao"] == "erro→acerto").sum())),
        "dice_med_piorou": _virgula(
            tumores.loc[tumores["transicao"] == "acerto→erro", "dice"].median(), 3
        ),
        "dice_med_manteve": _virgula(
            tumores.loc[tumores["transicao"] == "acerto→acerto", "dice"].median(), 3
        ),
        "acc_caixa_peq": _virgula(
            tumores.loc[tumores["lado_min_caixa_px"] < 32, "acerto_etapa3"].mean(), 3
        ),
        "acc_caixa_peq_pct": _virgula(
            tumores.loc[tumores["lado_min_caixa_px"] < 32, "acerto_etapa3"].mean() * 100, 1
        ),
        "n_caixa_peq": str(int((tumores["lado_min_caixa_px"] < 32).sum())),
        "f1_e1_ax": _virgula(f1_plano(e1_plano, "ax"), 3),
        "f1_e3_ax": _virgula(f1_plano(e3_plano, "ax"), 3),
        "f1_e3_sa": _virgula(f1_plano(e3_plano, "sa"), 3),
        "inf_e1": _virgula(p1["tempo_inferencia_ms"].mean(), 1),
        # pipeline guiado = U-Net (E2) + classificador no recorte (E3)
        "inf_guiada": _virgula(
            p2["tempo_inferencia_ms"].mean() + prev["tempo_inferencia_ms"].mean(), 1
        ),
    }


# ---------- gráficos (gerados dos dados, no tamanho em que entram no slide) ----------


def _rc() -> None:
    plt.rcParams.update(
        {
            "font.family": [FONTE, "DejaVu Sans"],
            "font.size": 12,
            "axes.titlesize": 13,
            "axes.labelcolor": "#5B6472",
            "xtick.color": "#5B6472",
            "ytick.color": "#1E2430",
        }
    )


def _estilo(ax):
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    for lado in ("left", "bottom"):
        ax.spines[lado].set_color("#B8C0CC")
    ax.tick_params(length=0)


def _salvar(fig, nome: str) -> Path:
    caminho = FIGS / nome
    fig.savefig(caminho, dpi=220, transparent=False, facecolor="white")
    plt.close(fig)
    return caminho


def _quadrada(img: Image.Image) -> Image.Image:
    lado = max(img.size)
    fundo = Image.new("L", (lado, lado), 0)
    fundo.paste(img, ((lado - img.width) // 2, (lado - img.height) // 2))
    return fundo


def grafico_exemplos_classes() -> Path:
    """Uma imagem de cada classe (os mesmos casos da Fig. 2), completadas até quadradas."""
    _rc()
    fig, eixos = plt.subplots(1, 4, figsize=(6.2, 1.95))
    for ax, (arquivo, _) in zip(eixos, ESCOLHIDOS, strict=True):
        img = Image.open(RAIZ / "data" / "brisc2025" / "classification_task" / arquivo).convert("L")
        ax.imshow(_quadrada(img), cmap="gray")
        ax.set_title(NOMES[arquivo.split("/")[1]].capitalize(), fontsize=13, color="#1E2430")
        ax.axis("off")
    fig.subplots_adjust(left=0.01, right=0.99, top=0.86, bottom=0.01, wspace=0.06)
    return _salvar(fig, "exemplos_classes.png")


def grafico_regra_recorte() -> Path:
    """Regra do recorte em 4 casos típicos (acerto nas 2 etapas, Dice perto da mediana).

    Linha de cima: imagem com a caixa da máscara prevista (+15%); de baixo: o recorte que entra
    no classificador (completado até quadrado). Máscara vazia: a imagem inteira.
    """
    _rc()
    p4 = pd.read_csv(RES / "etapa3" / "P4_por_imagem.csv")
    ordem = ["glioma", "meningioma", "pituitary", "no_tumor"]
    fig, eixos = plt.subplots(2, 4, figsize=(6.2, 3.55))
    for j, classe in enumerate(ordem):
        linha = candidatos(p4, classe, "acerto→acerto", n=1).iloc[0]
        img, _, prev, _, recorte = paineis(linha)
        caixa = caixa_recorte(prev)
        ax = eixos[0, j]
        ax.imshow(_quadrada(Image.fromarray(img)), cmap="gray")
        if caixa is not None:
            dx = (max(img.shape) - img.shape[1]) / 2
            dy = (max(img.shape) - img.shape[0]) / 2
            x0, y0, x1, y1 = caixa
            ax.add_patch(
                plt.Rectangle(
                    (x0 + dx, y0 + dy),
                    x1 - x0,
                    y1 - y0,
                    fill=False,
                    edgecolor=SERIES[1],
                    linewidth=1.8,
                )
            )
        ax.set_title(NOMES[classe].capitalize(), fontsize=13, color="#1E2430")
        eixos[1, j].imshow(_quadrada(Image.fromarray(recorte)), cmap="gray")
        eixos[1, j].set_title(
            "imagem inteira" if caixa is None else "recorte", fontsize=11, color="#5B6472"
        )
        for ax in eixos[:, j]:
            ax.set_xticks([])
            ax.set_yticks([])
            for lado in ax.spines.values():
                lado.set_visible(False)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.92, bottom=0.01, wspace=0.06, hspace=0.18)
    return _salvar(fig, "regra_recorte.png")


def grafico_matriz_e1() -> Path:
    """Matriz de confusão da E1 (3 sementes somadas): contagem e % da linha em cada célula."""
    _rc()
    e1 = pd.concat(
        pd.read_csv(RES / "etapa1" / f"predicoes_teste_E1_effb0_transfer_s{s}.csv")
        for s in range(3)
    )
    m = pd.crosstab(e1["classe_real"], e1["pred"]).reindex(
        index=CLASSES, columns=CLASSES, fill_value=0
    )
    norm = m.div(m.sum(axis=1), axis=0).to_numpy()
    fig, ax = plt.subplots(figsize=(5.6, 4.35))
    ax.imshow(norm, cmap="Blues", vmin=0, vmax=1)
    for i in range(4):
        for j in range(4):
            claro = norm[i, j] > 0.5
            ax.text(
                j,
                i,
                f"{m.iat[i, j]}\n{_virgula(norm[i, j] * 100, 1)}%",
                ha="center",
                va="center",
                fontsize=12,
                color="white" if claro else "#1E2430",
                fontweight="bold" if claro else "normal",
            )
    rotulos = [NOMES[c].capitalize() for c in CLASSES]
    ax.set_xticks(range(4), [r.replace(" ", "\n") for r in rotulos])
    ax.set_yticks(range(4), rotulos)
    ax.set_xlabel("Classe prevista")
    ax.set_ylabel("Classe real")
    ax.set_title("Teste, 3 sementes somadas (contagem e % da linha)", color="#5B6472", fontsize=12)
    for lado in ax.spines.values():
        lado.set_visible(False)
    ax.tick_params(length=0)
    fig.tight_layout()
    return _salvar(fig, "matriz_confusao_e1.png")


def grafico_dice_plano() -> Path:
    """Mapa de calor do Dice (média de 3 sementes) por classe com tumor × plano."""
    _rc()
    _, _, _, p2 = _por_plano()
    linhas = [("glioma", "Glioma"), ("meningioma", "Meningioma"), ("pituitary", "Pituitária")]
    linhas.append(("total", "Total (4 classes)"))
    planos = list(PLANOS)
    valores = np.array(
        [[p2.loc[p2["plano"] == pl, f"dice_{c}"].mean() for pl in planos] for c, _ in linhas]
    )
    fig, ax = plt.subplots(figsize=(5.6, 4.0))
    ax.imshow(valores, cmap="Blues", vmin=0.45, vmax=1.0, aspect="auto")
    for i in range(valores.shape[0]):
        for j in range(valores.shape[1]):
            v = valores[i, j]
            ax.text(
                j,
                i,
                _virgula(v, 3),
                ha="center",
                va="center",
                fontsize=14,
                color="white" if v > 0.8 else "#1E2430",
                fontweight="bold",
            )
    ax.set_xticks(range(3), [PLANOS[p] for p in planos])
    ax.set_yticks(range(len(linhas)), [r for _, r in linhas])
    ax.axhline(2.5, color="white", linewidth=4)
    ax.set_title(
        "Dice no teste por classe e plano (média de 3 sementes)", fontsize=12, color="#5B6472"
    )
    for lado in ax.spines.values():
        lado.set_visible(False)
    ax.tick_params(length=0)
    ax.xaxis.tick_top()
    fig.tight_layout()
    return _salvar(fig, "dice_classe_plano.png")


def grafico_revocacao_e_planos() -> Path:
    """Dois painéis de pontos (eixo não começa em zero): revocação por classe e F1 por plano."""
    _rc()
    p1 = pd.read_csv(RES / "etapa1" / "P1_classificacao.csv")
    p3 = pd.read_csv(RES / "etapa3" / "P3_guiada.csv")
    e1_pl, e3_pl, real_pl, _ = _por_plano()
    grupos = [
        ("Imagem inteira (E1)", p1, e1_pl),
        ("Recorte, máscara prevista (E3)", p3[p3["origem_mascara_teste"] == "prevista"], e3_pl),
        ("Recorte, máscara real (controle)", p3[p3["origem_mascara_teste"] == "real"], real_pl),
    ]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.9, 3.3), gridspec_kw={"wspace": 0.45})
    y1, y2 = np.arange(len(CLASSES)), np.arange(len(PLANOS))
    for k, (nome, df, df_pl) in enumerate(grupos):
        desloc = (k - 1) * 0.2
        estilo = {
            "s": 70,
            "color": SERIES[k],
            "zorder": 3,
            "edgecolors": "white",
            "linewidths": 1.2,
        }
        ax1.scatter(
            [df[f"revocacao_{c}"].mean() for c in CLASSES], y1 + desloc, label=nome, **estilo
        )
        ax2.scatter(
            [df_pl.loc[df_pl["plano"] == p, "f1_macro"].mean() for p in PLANOS],
            y2 + desloc,
            **estilo,
        )
    ax1.set_yticks(y1, [NOMES[c].capitalize() for c in CLASSES])
    ax1.set_xlim(0.90, 1.005)
    ax1.set_title("Revocação por classe", loc="left", color="#1E2430", fontweight="bold")
    ax2.set_yticks(y2, list(PLANOS.values()))
    ax2.set_xlim(0.93, 1.0)
    ax2.set_title("F1-macro por plano", loc="left", color="#1E2430", fontweight="bold")
    for ax in (ax1, ax2):
        ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: _virgula(x, 2)))
        ax.grid(axis="x", color="#E6EAF0", zorder=0)
        ax.invert_yaxis()
        _estilo(ax)
    fig.legend(
        loc="lower center",
        ncol=3,
        frameon=False,
        fontsize=11,
        bbox_to_anchor=(0.5, 0.0),
        handletextpad=0.2,
        columnspacing=1.6,
    )
    fig.subplots_adjust(left=0.12, right=0.98, top=0.9, bottom=0.25)
    return _salvar(fig, "revocacao_e_planos.png")


# ---------- primitivas do .pptx ----------


def _fonte(run, tamanho, cor=TINTA, negrito=False, italico=False):
    run.font.name = FONTE
    run.font.size = Pt(tamanho)
    run.font.color.rgb = cor
    run.font.bold = negrito
    run.font.italic = italico


def _marcador(par, cor=AZUL):
    """Marcador '■' colorido com recuo pendente (python-pptx não tem API para isso)."""
    pPr = par._p.get_or_add_pPr()
    pPr.set("marL", str(Inches(0.28)))
    pPr.set("indent", str(-Inches(0.28)))
    clr = pPr.makeelement(qn("a:buClr"), {})
    srgb = clr.makeelement(qn("a:srgbClr"), {"val": str(cor)})
    clr.append(srgb)
    pPr.append(clr)
    pPr.append(pPr.makeelement(qn("a:buSzPct"), {"val": "70000"}))
    pPr.append(pPr.makeelement(qn("a:buFont"), {"typeface": "Arial"}))
    pPr.append(pPr.makeelement(qn("a:buChar"), {"char": "■"}))


def _caixa(slide, x, y, w, h):
    caixa = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = caixa.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    return caixa


def _texto(
    slide,
    x,
    y,
    w,
    h,
    linhas,
    tamanho=18,
    cor=TINTA,
    negrito=False,
    marcadores=False,
    espaco=10,
    alinhamento=None,
):
    caixa = _caixa(slide, x, y, w, h)
    tf = caixa.text_frame
    for i, linha in enumerate(linhas):
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        par.space_after = Pt(espaco)
        if alinhamento is not None:
            par.alignment = alinhamento
        run = par.add_run()
        _fonte(run, tamanho, cor, negrito)
        run.text = linha
        if marcadores:
            _marcador(par)
    return caixa


def _retangulo(slide, x, y, w, h, cor, arredondado=False):
    forma = MSO_SHAPE.ROUNDED_RECTANGLE if arredondado else MSO_SHAPE.RECTANGLE
    r = slide.shapes.add_shape(forma, Inches(x), Inches(y), Inches(w), Inches(h))
    if arredondado:
        r.adjustments[0] = 0.08
    r.fill.solid()
    r.fill.fore_color.rgb = cor
    r.line.fill.background()
    r.shadow.inherit = False
    return r


def _kpi(slide, x, y, w, h, valor, rotulo, cor=AZUL, tam_valor=30, tam_rotulo=12):
    """Cartão com um número grande e um rótulo curto embaixo."""
    r = _retangulo(slide, x, y, w, h, FUNDO_KPI, arredondado=True)
    tf = r.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Inches(0.14)
    tf.margin_top = tf.margin_bottom = Inches(0.05)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    _fonte(p.add_run(), tam_valor, cor, negrito=True)
    p.runs[0].text = valor
    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.LEFT
    _fonte(p2.add_run(), tam_rotulo, TINTA_2)
    p2.runs[0].text = rotulo
    return r


def _mensagem(slide, texto, y=6.12, h=0.58, tamanho=16):
    """Faixa com a mensagem do slide (barra azul à esquerda)."""
    _retangulo(slide, L, y, W, h, FUNDO_MSG)
    _retangulo(slide, L, y, 0.07, h, AZUL)
    caixa = _texto(slide, L + 0.25, y, W - 0.4, h, [texto], tamanho=tamanho, espaco=0)
    caixa.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE


def _imagem(slide, caminho: Path, x, y, w, h):
    """Insere a imagem no maior tamanho que cabe na caixa, centralizada, sem distorcer."""
    largura, altura = Image.open(caminho).size
    escala = min(w / largura, h / altura)
    lw, lh = largura * escala, altura * escala
    slide.shapes.add_picture(
        str(caminho), Inches(x + (w - lw) / 2), Inches(y + (h - lh) / 2), Inches(lw), Inches(lh)
    )


def _slide(prs, rotulo, titulo, notas, numero, tam_titulo=30):
    """Slide em branco com título (1.ª forma), rótulo da seção, régua e rodapé."""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    caixa = _texto(
        slide, L, 0.62, W, 1.05, [titulo], tamanho=tam_titulo, cor=MARINHO, negrito=True, espaco=0
    )
    caixa.text_frame.vertical_anchor = MSO_ANCHOR.TOP
    _texto(slide, L, 0.3, W, 0.3, [rotulo.upper()], tamanho=12, cor=AZUL, negrito=True, espaco=0)
    _retangulo(slide, L, 6.95, W, 0.012, LINHA)
    _texto(slide, L, 7.02, 10, 0.3, [RODAPE], tamanho=10, cor=TINTA_2, espaco=0)
    _texto(
        slide,
        L + W - 1.0,
        7.02,
        1.0,
        0.3,
        [f"{numero} / 8"],
        tamanho=10,
        cor=TINTA_2,
        espaco=0,
        alinhamento=PP_ALIGN.RIGHT,
    )
    slide.notes_slide.notes_text_frame.text = notas
    return slide


def _tabela(slide, df: pd.DataFrame, x, y, w, h, destaque: int | None = None, larguras=None):
    forma = slide.shapes.add_table(
        len(df) + 1, len(df.columns), Inches(x), Inches(y), Inches(w), Inches(h)
    )
    tab = forma.table
    tab.horz_banding = False
    if larguras:
        for j, lw in enumerate(larguras):
            tab.columns[j].width = Inches(lw)
    for i in range(len(df) + 1):
        for j in range(len(df.columns)):
            cel = tab.cell(i, j)
            cel.margin_left = cel.margin_right = Inches(0.1)
            cel.margin_top = cel.margin_bottom = Inches(0.05)
            cel.vertical_anchor = MSO_ANCHOR.MIDDLE
            cel.fill.solid()
            if i == 0:
                cel.fill.fore_color.rgb = MARINHO
                texto, cor, negrito = str(df.columns[j]), BRANCO, True
            else:
                cel.fill.fore_color.rgb = FUNDO_KPI if i - 1 == destaque else BRANCO
                texto, cor, negrito = str(df.iat[i - 1, j]), TINTA, (j == 0 or i - 1 == destaque)
            par = cel.text_frame.paragraphs[0]
            par.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
            _fonte(par.add_run(), 15, cor, negrito)
            par.runs[0].text = texto


# ---------- roteiro (notas do apresentador) ----------


def roteiro(n: dict[str, str]) -> list[str]:
    """Fala de cada slide, em primeira pessoa (≈ 1.350 palavras, ≈ 10 min)."""
    f1_e1, f1_e3 = n["f1_e1"].split(" ±")[0], n["f1_e3"].split(" ±")[0]
    return [
        # 1 · problema e hipótese (≈ 1 min 10 s)
        (
            "Bom dia a todos. Eu sou o Cauê, e o meu projeto responde a uma pergunta: recortes "
            "guiados por segmentação melhoram a classificação de tumores cerebrais em ressonância "
            "magnética? "
            "O contexto é clínico. Os gliomas são 26,3% dos tumores do sistema nervoso central, e "
            "entre os tumores malignos a sobrevida em cinco anos é de só 35,7%. Distinguir glioma, "
            "meningioma e tumor de pituitária, e separar esses casos dos exames sem tumor, muda o "
            "tratamento; o erro mais caro é deixar passar um glioma. "
            "Um classificador que vê a imagem inteira pode acertar pelos motivos errados, olhando o "
            "crânio, o fundo ou artefatos. A ideia testada é segmentar o tumor primeiro e classificar "
            "só a região dele. O risco é o oposto: o recorte também joga fora o contexto anatômico. "
            "A hipótese H1 é que a classificação guiada tem F1-macro maior no mesmo teste; H0 é que "
            "não tem."
        ),
        # 2 · dataset e protocolo (≈ 1 min 15 s)
        (
            "Usei a BRISC 2025: seis mil imagens de RM ponderadas em T1, com quatro classes, três "
            "planos e máscara do tumor anotada. Mantive o teste oficial de mil imagens e separei "
            f"{n['n_val']} imagens do treino para validação, estratificando por classe e plano. A base "
            "não identifica pacientes, então procurei cópias exatas por MD5: "
            f"{n['n_excluidas']} imagens de treino eram idênticas a imagens do teste e foram excluídas. "
            "O desenho está à direita. Os dois ramos partem da mesma imagem e terminam no mesmo "
            "teste. À esquerda, a linha de base classifica a imagem inteira. À direita, a U-Net "
            "prevê a máscara, eu recorto a caixa do tumor e o mesmo classificador decide no recorte. "
            "A rede, os hiperparâmetros e os pesos por classe são os mesmos; só muda a entrada. "
            "Normalização, pesos e aumento de dados foram calculados só no treino. Cada etapa rodou "
            "com três sementes, e a comparação é pareada, imagem a imagem: teste de McNemar exato e "
            "intervalo de confiança da diferença de F1 por bootstrap."
        ),
        # 3 · Etapa 1 (≈ 1 min 10 s)
        (
            "A Etapa 1 é a linha de base. Usei uma EfficientNet-B0 pré-treinada na ImageNet, com "
            f"{n['param_e1']} milhões de parâmetros, bem abaixo do limite de 12. Troquei a última "
            "camada por quatro saídas e usei entropia cruzada com pesos por classe, AdamW com taxa de "
            "dez elevado a menos quatro na cabeça e dez vezes menor no backbone, e early stopping pela "
            "F1-macro da validação. "
            f"No teste, a F1-macro foi {f1_e1}, com acurácia de {n['acc_e1_media']}%. A revocação do "
            f"glioma, a classe de interesse, foi {n['rev_glioma_e1'].split(' ±')[0]}. E nenhuma das "
            "420 avaliações de imagens sem tumor virou tumor. "
            "A matriz soma as três sementes. O erro que domina é glioma classificado como "
            f"meningioma: {n['glioma_para_men']} dos {n['gliomas_perdidos']} gliomas perdidos. Ou "
            "seja, a linha de base já é muito forte, e sobra pouco espaço para o recorte melhorar."
        ),
        # 4 · Etapa 2 (≈ 1 min 10 s)
        (
            "Na Etapa 2 treinei uma U-Net com codificador EfficientNet-B0, com "
            f"{n['param_e2']} milhões de parâmetros e perda Dice mais entropia cruzada binária. Ela "
            "foi treinada com as quatro classes: as imagens sem tumor entram com máscara vazia, para "
            "a rede aprender também a não detectar. O limiar foi escolhido na validação. "
            f"O Dice no teste foi {n['dice_e2'].split(' ±')[0]}. Sem as máscaras vazias, que valem 1 "
            f"quando a rede acerta o vazio, fica em {n['dice_sem_vazias']}. As falsas detecções em "
            f"imagens sem tumor foram só {n['fp_sem_tumor']} de 420. "
            "O mapa à direita mostra o Dice por classe e por plano. O meningioma, bem delimitado, "
            "passa de 0,93 em todos os planos. O glioma é a classe difícil: tem bordas "
            f"infiltrativas, Dice de {n['dice_glioma']} no geral e {n['dice_glioma_ax']} no axial, e "
            f"{n['glioma_nao_det']}% dos gliomas ficaram sem nenhuma região detectada. Guardem esse "
            "ponto, porque o recorte depende dessa máscara."
        ),
        # 5 · Etapa 3, método (≈ 1 min 05 s)
        (
            "A Etapa 3 usa a máscara prevista para recortar. A regra foi fixada antes do treino: a "
            "menor caixa que envolve toda a máscara, mais 15% de margem de cada lado, limitada à "
            "borda da imagem e redimensionada para 224. Se a máscara sai vazia, o classificador "
            f"recebe a imagem inteira; isso aconteceu em {n['sem_tumor_inteiras']} das "
            f"{n['sem_tumor_aval']} avaliações de imagens sem tumor. "
            "O classificador é o mesmo da Etapa 1, com os mesmos hiperparâmetros e pesos por classe, "
            "treinado de novo a partir da ImageNet. Usei máscaras previstas no treino, na validação e "
            "no teste, porque é assim que o sistema funcionaria na prática, sem anotação. "
            "E fiz um controle: o mesmo modelo testado com recortes da máscara real. Se a perda viesse "
            "só dos erros da U-Net, o controle deveria recuperar o desempenho."
        ),
        # 6 · Etapa 3, resultado (≈ 1 min 45 s)
        (
            f"Este é o resultado principal. No mesmo teste, a F1-macro caiu de {f1_e1} para {f1_e3}. "
            f"A diferença é de {n['delta_f1'].split(' ±')[0]}, e é consistente: o intervalo de "
            "confiança de 95% fica abaixo de zero nas três sementes, e o McNemar dá p menor que "
            "0,001 em todas. Então H0 não é rejeitada; pelo contrário, o recorte piorou. "
            f"Somando as sementes, o recorte transformou {n['piorados']} acertos em erros e corrigiu "
            f"só {n['corrigidos']}. "
            "À esquerda, a revocação por classe: azul é a imagem inteira, laranja o recorte com "
            "máscara prevista e verde o controle. As três classes com tumor perdem, e a maior perda é "
            f"na pituitária, de {n['rev_pit_e1']} para {n['rev_pit_e3']}. "
            "À direita, por plano: a linha de base é estável nos três planos, e a perda do recorte é "
            f"maior no axial, de {n['f1_e1_ax']} para {n['f1_e3_ax']}, justamente onde a segmentação "
            "do glioma é pior. "
            "O ponto mais importante é o verde: com a máscara real, a F1 foi "
            f"{n['f1_real'].split(' ±')[0]}, também abaixo da linha de base. Então a perda não é só "
            "culpa da segmentação."
        ),
        # 7 · exemplos (≈ 1 min 15 s)
        (
            "Para entender por quê, olhei os casos que mudaram de decisão. Cada linha mostra a "
            "imagem, a máscara real, a prevista, a sobreposição e o recorte. "
            "Primeiro mecanismo: máscara ruim gera recorte ruim. Os casos que passaram de acerto para "
            f"erro têm Dice mediano de {n['dice_med_piorou']}, contra {n['dice_med_manteve']} dos que "
            "continuaram certos, e as caixas com menos de 32 pixels acertam só "
            f"{n['acc_caixa_peq_pct']}%. Na terceira linha, um "
            "único pixel solto alonga a caixa do meningioma, e a rede erra. "
            "Segundo mecanismo, o mais interessante: contexto perdido. Na quarta linha, a máscara da "
            "pituitária está boa, com Dice de 0,87, mas o recorte apaga a localização na sela túrcica "
            f"e o tumor vira meningioma. A pituitária teve {n['pit_piorados']} casos piorados e "
            "nenhum corrigido. "
            "Terceiro: um atalho. As imagens sem tumor quase sempre chegam inteiras, então o "
            "classificador pode aprender que imagem inteira significa ausência de tumor."
        ),
        # 8 · conclusão (≈ 1 min)
        (
            f"Respondendo à pergunta: não. Na BRISC 2025, o recorte guiado reduziu a F1-macro de "
            f"{f1_e1} para {f1_e3}, e o controle indica que o motivo principal é o contexto anatômico "
            "perdido, não só a segmentação. A melhor configuração foi a mais simples, a imagem "
            "inteira com transfer learning, que ainda leva metade do tempo de inferência. "
            "As limitações principais: a base não identifica pacientes, então pode haver cortes do "
            "mesmo paciente no treino e no teste; usei uma única base, sem validação externa; e o "
            "intervalo por bootstrap mede só a incerteza do teste. "
            "Como trabalho futuro, proponho um classificador de duas entradas, imagem inteira mais "
            "recorte, e a validação em outra base. O código, a divisão e as planilhas estão no "
            "repositório. Obrigado, fico à disposição para perguntas."
        ),
    ]


# ---------- montagem ----------


def montar(n: dict[str, str]) -> Presentation:
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    FIGS.mkdir(parents=True, exist_ok=True)
    fala = roteiro(n)
    f1_e1, f1_e3 = n["f1_e1"].split(" ±")[0], n["f1_e3"].split(" ±")[0]

    # 1. Problema e hipótese
    s = _slide(
        prs,
        "Projeto final · Onboarding LIPAI 2S-2026",
        "Recortes guiados por segmentação melhoram a classificação de tumores cerebrais em RM?",
        fala[0],
        1,
        tam_titulo=30,
    )
    _texto(s, L, 1.72, W, 0.35, [AUTOR], tamanho=15, cor=TINTA_2, espaco=0)
    _kpi(s, L, 2.35, 2.75, 1.2, "26,3%", "dos tumores do SNC são gliomas [CBTRUS]")
    _kpi(s, L + 2.95, 2.35, 2.75, 1.2, "35,7%", "sobrevida em 5 anos (tumores malignos)")
    _texto(
        s,
        L,
        3.85,
        5.7,
        2.1,
        [
            "Imagem inteira: a rede pode se apoiar em crânio, fundo e artefatos",
            "Recorte da lesão: foca o tumor, mas remove o contexto anatômico",
        ],
        tamanho=18,
        marcadores=True,
        espaco=12,
    )
    _imagem(s, grafico_exemplos_classes(), 6.75, 2.3, 5.98, 3.5)
    _mensagem(
        s, "H1: a classificação guiada obtém F1-macro superior no mesmo teste   ·   H0: não obtém"
    )

    # 2. Dataset e protocolo
    s = _slide(
        prs,
        "Dataset e protocolo",
        "Mesmo teste, mesma rede: só a entrada do classificador muda",
        fala[1],
        2,
    )
    for k, (valor, rotulo) in enumerate(
        [(n["n_treino"], "treino"), (n["n_val"], "validação"), (n["n_teste"], "teste oficial")]
    ):
        _kpi(s, L + k * 1.9, 1.85, 1.75, 1.05, valor, rotulo, tam_valor=26)
    _texto(
        s,
        L,
        3.15,
        5.6,
        3.6,
        [
            "BRISC 2025: 6.000 RM T1, 4 classes, 3 planos, máscaras anotadas",
            (
                f"Validação estratificada por classe × plano; {n['n_excluidas']} cópias do teste (MD5) "
                "excluídas do treino"
            ),
            "Normalização, pesos por classe e aumento de dados só no treino",
            "3 sementes (0, 1, 2); comparação pareada: McNemar exato e bootstrap do ΔF1",
        ],
        tamanho=17,
        marcadores=True,
        espaco=12,
    )
    _imagem(s, RAIZ / "artigo" / "figura1.png", 6.55, 1.75, 6.15, 5.05)

    # 3. Etapa 1
    s = _slide(
        prs, "Etapa 1 · imagem inteira", f"Linha de base forte: F1-macro {n['f1_e1']}", fala[2], 3
    )
    kpis = [
        (f1_e1, "F1-macro (média de 3 sementes)"),
        (f"{n['acc_e1_media']}%", "acurácia"),
        (n["rev_glioma_e1"].split(" ±")[0], "revocação do glioma"),
        (f"{n['fd_sem_tumor_e1']} / 420", "sem tumor classificadas como tumor"),
    ]
    for k, (valor, rotulo) in enumerate(kpis):
        _kpi(s, L + (k % 2) * 2.85, 1.85 + (k // 2) * 1.3, 2.7, 1.15, valor, rotulo)
    _texto(
        s,
        L,
        4.55,
        5.6,
        1.5,
        [
            f"EfficientNet-B0 (ImageNet), {n['param_e1']} M parâmetros",
            (
                "Entropia cruzada com pesos por classe; AdamW, lr 10⁻⁴ (cabeça) e 10⁻⁵ (backbone); "
                "early stopping pela F1-macro"
            ),
        ],
        tamanho=15,
        marcadores=True,
        espaco=8,
    )
    _imagem(s, grafico_matriz_e1(), 6.55, 1.7, 6.15, 4.3)
    _mensagem(
        s,
        f"Erro dominante: glioma → meningioma ({n['glioma_para_men']} dos "
        f"{n['gliomas_perdidos']} gliomas perdidos) — pouco espaço para o recorte melhorar",
    )

    # 4. Etapa 2
    s = _slide(
        prs,
        "Etapa 2 · segmentação",
        f"U-Net: Dice {n['dice_e2']}, mas o glioma é a classe difícil",
        fala[3],
        4,
    )
    kpis = [
        (n["dice_e2"].split(" ±")[0], "Dice total"),
        (n["dice_sem_vazias"], "Dice sem máscaras vazias"),
        (f"{n['fp_sem_tumor']} / 420", "falsas detecções em sem tumor"),
        (f"{n['glioma_nao_det']}%", "gliomas sem região detectada", LARANJA),
    ]
    for k, kpi in enumerate(kpis):
        valor, rotulo, *cor = kpi
        _kpi(
            s,
            L + (k % 2) * 2.85,
            1.85 + (k // 2) * 1.3,
            2.7,
            1.15,
            valor,
            rotulo,
            cor=cor[0] if cor else AZUL,
        )
    _texto(
        s,
        L,
        4.55,
        5.6,
        1.5,
        [
            f"U-Net + EfficientNet-B0, {n['param_e2']} M parâmetros; perda Dice + BCE",
            "Treinada com as 4 classes (sem tumor = máscara vazia); limiar escolhido na validação",
        ],
        tamanho=15,
        marcadores=True,
        espaco=8,
    )
    _imagem(s, grafico_dice_plano(), 6.55, 1.7, 6.15, 4.3)
    _mensagem(
        s,
        f"Bordas infiltrativas: glioma com Dice {n['dice_glioma']} no geral e "
        f"{n['dice_glioma_ax']} no plano axial",
    )

    # 5. Etapa 3: método
    s = _slide(
        prs,
        "Etapa 3 · classificação guiada",
        "O mesmo classificador, agora no recorte da lesão",
        fala[4],
        5,
    )
    _texto(
        s,
        L,
        1.9,
        5.8,
        4.1,
        [
            "Caixa da máscara prevista + 15% por lado, limitada à imagem → 224×224",
            (
                f"Máscara vazia → imagem inteira ({n['sem_tumor_inteiras']} de "
                f"{n['sem_tumor_aval']} sem tumor)"
            ),
            "Mesma rede, hiperparâmetros e pesos por classe da Etapa 1; parte da ImageNet",
            "Máscaras previstas no treino, na validação e no teste (como no uso real)",
            "Controle: o mesmo modelo testado com recortes da máscara real",
        ],
        tamanho=18,
        marcadores=True,
        espaco=14,
    )
    _imagem(s, grafico_regra_recorte(), 6.75, 1.75, 5.98, 4.2)
    _mensagem(s, "Só a entrada muda: qualquer diferença entre as Etapas 1 e 3 vem do recorte")

    # 6. Etapa 3: resultado (tabela comparativa)
    s = _slide(
        prs,
        "Etapa 3 · resultado no mesmo teste",
        f"O recorte piorou: ΔF1 = {n['delta_f1']} (McNemar p ≤ {n['p_max']})",
        fala[5],
        6,
    )
    p1 = pd.read_csv(RES / "etapa1" / "P1_classificacao.csv")
    p3 = pd.read_csv(RES / "etapa3" / "P3_guiada.csv")
    t3 = tabela3(p1, p3)[
        ["Entrada", "Acur. (%)", "F1-macro", "ΔF1-macro", "IC 95% do ΔF1", "McNemar p"]
    ]
    t3["Entrada"] = [
        "Imagem inteira (Etapa 1)",
        "Recorte, máscara prevista (Etapa 3)",
        "Recorte, máscara real (controle)",
    ]
    _tabela(s, t3, L, 1.8, W, 1.6, destaque=1, larguras=[3.6, 1.55, 1.7, 1.7, 1.95, 1.633])
    _imagem(s, grafico_revocacao_e_planos(), L - 0.1, 3.6, 9.0, 3.3)
    _kpi(s, 9.75, 3.75, 2.98, 1.3, n["piorados"], "acertos viraram erros", cor=LARANJA)
    _kpi(s, 9.75, 5.25, 2.98, 1.3, n["corrigidos"], "erros foram corrigidos")

    # 7. Exemplos
    s = _slide(
        prs,
        "Exemplos de acerto e erro",
        "Por que o recorte errou: máscara ruim ou contexto perdido",
        fala[6],
        7,
    )
    _imagem(s, RAIZ / "artigo" / "figura2.png", 0.45, 1.7, 8.5, 5.15)
    cartoes = [
        (
            "1  Máscara ruim → recorte ruim",
            (
                f"Casos que pioraram: Dice mediano {n['dice_med_piorou']} (contra "
                f"{n['dice_med_manteve']}); caixas < 32 px acertam só {n['acc_caixa_peq_pct']}%"
            ),
        ),
        (
            "2  Contexto perdido",
            (
                "Pituitária com máscara boa (Dice 0,87) perde a sela túrcica; "
                f"{n['pit_piorados']} piorados, {n['pit_corrigidos']} corrigidos"
            ),
        ),
        (
            "3  Atalho",
            "Máscara vazia → imagem inteira: a rede pode associar imagem inteira a sem tumor",
        ),
    ]
    for k, (titulo, texto) in enumerate(cartoes):
        y = 1.8 + k * 1.7
        _retangulo(s, 9.2, y, 3.53, 1.55, FUNDO_KPI, arredondado=True)
        _texto(s, 9.38, y + 0.14, 3.2, 0.35, [titulo], tamanho=15, cor=AZUL, negrito=True, espaco=0)
        _texto(s, 9.38, y + 0.55, 3.2, 0.95, [texto], tamanho=13, espaco=0)

    # 8. Conclusão (o título responde à pergunta central em uma frase)
    s = _slide(
        prs,
        "Conclusão e limitações",
        f"Não: o recorte guiado reduziu a F1-macro de {f1_e1} para {f1_e3}; "
        "o contexto anatômico importa",
        fala[7],
        8,
        tam_titulo=28,
    )
    kpis = [
        (n["delta_f1"].split(" ±")[0], "ΔF1-macro; IC 95% < 0 nas 3 sementes", LARANJA),
        (n["f1_real"].split(" ±")[0], "F1-macro com máscara real (controle)", SERIES[2]),
        (f"{n['inf_guiada']} ms", f"por imagem no pipeline guiado (contra {n['inf_e1']} ms)", AZUL),
    ]
    for k, (valor, rotulo, cor) in enumerate(kpis):
        cor_rgb = cor if isinstance(cor, RGBColor) else RGBColor.from_string(cor[1:])
        _kpi(
            s, L + k * 2.02, 1.9, 1.9, 1.35, valor, rotulo, cor=cor_rgb, tam_valor=24, tam_rotulo=11
        )
    _texto(
        s,
        L,
        3.55,
        6.0,
        2.4,
        [
            (
                "Com a máscara real o recorte também perde: a causa principal é o contexto "
                "removido, não só a segmentação"
            ),
            "Melhor configuração: imagem inteira com transfer learning",
            (
                "Trabalho futuro: classificador de duas entradas (imagem inteira + recorte) e "
                "validação em outra base"
            ),
        ],
        tamanho=17,
        marcadores=True,
        espaco=12,
    )
    _texto(s, 7.15, 1.9, 5.58, 0.4, ["Limitações"], tamanho=17, cor=MARINHO, negrito=True, espaco=0)
    _texto(
        s,
        7.15,
        2.4,
        5.58,
        3.6,
        [
            "Sem identificação de pacientes: possível vazamento entre treino e teste",
            "Base única, sem validação externa; teste de 1.000 imagens, classes desbalanceadas",
            "O IC por bootstrap mede só a incerteza da amostra de teste",
            "Depende da qualidade das máscaras previstas (sobretudo no glioma)",
        ],
        tamanho=15,
        cor=TINTA_2,
        marcadores=True,
        espaco=10,
    )
    _mensagem(s, f"Código, divisão (splits.csv) e planilhas: {REPO}")
    return prs


def main() -> None:
    n = numeros()
    prs = montar(n)
    SAIDA.mkdir(exist_ok=True)
    caminho = SAIDA / "apresentacao.pptx"
    prs.save(caminho)
    for chave, valor in n.items():
        print(f"{chave:20s} {valor}")
    palavras = sum(len(t.split()) for t in roteiro(n))
    print(f"\nRoteiro: {palavras} palavras (≈ {palavras / 135:.1f} min a 135 palavras/min)")
    print(f"Salvo em {caminho.relative_to(RAIZ)} ({len(prs.slides)} slides)")


if __name__ == "__main__":
    main()
