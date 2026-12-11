"""Fig. 1 do artigo: fluxo da linha de base (Etapa 1) ao lado do ramo guiado (Etapas 2 e 3).

Largura de uma coluna IEEE (3,5 pol ≈ 8,9 cm). Uso: python -m scripts.figura1
→ artigo/figura1.png (300 dpi) e artigo/figura1.pdf
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "artigo"

LARGURA, ALTURA = 3.5, 3.3  # polegadas; o eixo usa as mesmas unidades
MARGEM_INF = 0.17  # corta a faixa vazia abaixo da última caixa
FONTE = 7
ENTRELINHA = 0.115
TINTA, BORDA = "#222222", "#555555"
DESTAQUE, DESTAQUE_FUNDO = "#1f5fbf", "#e3ecfa"

plt.rcParams.update({"font.family": ["Arial", "DejaVu Sans"], "font.size": FONTE})


def caixa(ax, cx, cy, w, h, titulo, linhas=(), destaque=False):
    """Caixa com título em negrito e linhas abaixo, bloco centralizado verticalmente."""
    ax.add_patch(
        FancyBboxPatch(
            (cx - w / 2, cy - h / 2),
            w,
            h,
            boxstyle="round,pad=0,rounding_size=0.05",
            facecolor=DESTAQUE_FUNDO if destaque else "white",
            edgecolor=DESTAQUE if destaque else BORDA,
            linewidth=1.2 if destaque else 0.8,
        )
    )
    n = 1 + len(linhas)
    y = cy + (n - 1) * ENTRELINHA / 2
    ax.text(cx, y, titulo, ha="center", va="center", weight="bold", color=TINTA)
    for linha in linhas:
        y -= ENTRELINHA
        ax.text(cx, y, linha, ha="center", va="center", color=TINTA)


def seta(ax, x0, y0, x1, y1):
    ax.add_patch(
        FancyArrowPatch(
            (x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=7, color=BORDA, linewidth=0.8
        )
    )


def desenhar():
    fig = plt.figure(figsize=(LARGURA, ALTURA - MARGEM_INF))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, LARGURA)
    ax.set_ylim(MARGEM_INF, ALTURA)
    ax.axis("off")

    esq, dir_ = 0.84, 2.585  # centros das colunas
    we, wd = 1.52, 1.67  # larguras das colunas
    topo, base = 2.56, 0.94  # faixa vertical das etapas

    caixa(ax, LARGURA / 2, 3.08, 1.7, 0.3, "Imagem de RM (T1)", ["teste: 1.000 imagens"])
    ax.text(esq, 2.70, "Linha de base", ha="center", va="center", style="italic", color=BORDA)
    ax.text(
        dir_, 2.70, "Guiado pela segmentação", ha="center", va="center", style="italic", color=BORDA
    )

    caixa(
        ax,
        esq,
        (topo + base) / 2,
        we,
        topo - base,
        "Etapa 1",
        ["Classificador", "EfficientNet-B0", "(ImageNet)", "", "imagem inteira", "224×224"],
    )
    caixa(
        ax, dir_, 2.35, wd, 0.42, "Etapa 2", ["U-Net (encoder EfficientNet-B0)", "máscara prevista"]
    )
    caixa(
        ax,
        dir_,
        1.70,
        wd,
        0.54,
        "Recorte",
        ["caixa da máscara + 15% por lado", "→ 224×224", "máscara vazia → imagem inteira"],
        destaque=True,
    )
    caixa(ax, dir_, 1.10, wd, 0.32, "Etapa 3", ["mesmo classificador, no recorte"])
    caixa(
        ax,
        LARGURA / 2,
        0.45,
        3.34,
        0.42,
        "Comparação pareada (mesmo teste)",
        ["ΔF1-macro com IC 95% (bootstrap) · McNemar exato", "3 sementes (0, 1, 2), média ± DP"],
    )

    seta(ax, 1.30, 2.93, esq, topo + 0.2)
    seta(ax, 2.20, 2.93, dir_, topo + 0.2)
    seta(ax, dir_, 2.14, dir_, 1.97)
    seta(ax, dir_, 1.43, dir_, 1.26)
    seta(ax, esq, base, esq, 0.66)
    seta(ax, dir_, base, dir_, 0.66)
    return fig


def main() -> None:
    SAIDA.mkdir(exist_ok=True)
    fig = desenhar()
    for ext in ("png", "pdf"):
        fig.savefig(SAIDA / f"figura1.{ext}", dpi=300)
    print(f"Salvo em artigo/figura1.png e .pdf ({LARGURA} × {ALTURA - MARGEM_INF:.2f} pol)")


if __name__ == "__main__":
    main()
