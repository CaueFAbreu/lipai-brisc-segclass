"""Fig. 2 do artigo: exemplos de acerto e erro (imagem, máscara real, prevista, sobreposição, recorte).

Uma linha por categoria (classe × transição E1 → E3). Os candidatos de cada categoria são as
imagens com Dice mais perto da mediana da categoria (3 sementes juntas), para evitar escolha a dedo.

Uso:
    python -m scripts.figura2 --candidatos   →  artigo/fig2_candidatos.png (3 por categoria)
    python -m scripts.figura2                →  artigo/figura2.png e .pdf (com ESCOLHIDOS)
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image

RAIZ = Path(__file__).resolve().parent.parent
DADOS = RAIZ / "data" / "brisc2025"
P4 = RAIZ / "resultados" / "etapa3" / "P4_por_imagem.csv"
SAIDA = RAIZ / "artigo"

CATEGORIAS = [
    ("no_tumor", "acerto→acerto"),
    ("glioma", "erro→acerto"),
    ("meningioma", "acerto→erro"),
    ("pituitary", "acerto→erro"),
]
NOMES = {
    "glioma": "glioma",
    "meningioma": "meningioma",
    "no_tumor": "sem tumor",
    "pituitary": "pituitária",
}
CODIGOS = {"glioma": "GLI", "meningioma": "MEN", "no_tumor": "SEM", "pituitary": "PIT"}
COLUNAS = ["Imagem", "Máscara real", "Máscara prevista", "Sobreposição", "Recorte (Etapa 3)"]

# Escolhidos pelo aluno na folha de candidatos (2026-12-08): (arquivo da P4, semente), na ordem
# de CATEGORIAS. SEM-1: atalho da imagem inteira; GLI-3: o recorte corrigiu; MEN-1: pixel solto
# alarga a caixa; PIT-1: perda de contexto (sela túrcica).
ESCOLHIDOS: list[tuple[str, int]] = [
    ("test/no_tumor/brisc2025_test_00561_no_ax_t1.jpg", 0),
    ("test/glioma/brisc2025_test_00225_gl_sa_t1.jpg", 1),
    ("test/meningioma/brisc2025_test_00335_me_ax_t1.jpg", 1),
    ("test/pituitary/brisc2025_test_00890_pi_co_t1.jpg", 0),
]


def candidatos(p4: pd.DataFrame, classe: str, transicao: str, n: int = 3) -> pd.DataFrame:
    """As n linhas da categoria com Dice mais perto da mediana (desempate: arquivo, semente)."""
    sub = p4[(p4["classe_real"] == classe) & (p4["transicao"] == transicao)].copy()
    if sub.empty:
        raise ValueError(f"categoria vazia: {classe} / {transicao}")
    sub["dist_mediana"] = (sub["dice"] - sub["dice"].median()).abs()
    ordenado = sub.sort_values(["dist_mediana", "arquivo", "semente_etapa3"])
    return ordenado.drop_duplicates("arquivo").head(n)  # imagens distintas entre os candidatos


def sobreposicao(img: np.ndarray, real: np.ndarray, prev: np.ndarray) -> np.ndarray:
    """VP verde, FP vermelho, FN azul sobre a imagem em cinza (mesma regra do painel da E2)."""
    base = np.repeat((img / 255.0)[..., None], 3, axis=2) * 0.6
    cores = {(1, 1): (0, 1, 0), (0, 1): (1, 0, 0), (1, 0): (0, 0, 1)}
    for (r, p), cor in cores.items():
        sel = (real == r) & (prev == p)
        base[sel] = 0.4 * base[sel] + 0.6 * np.array(cor)
    return base


def paineis(linha: pd.Series) -> list[np.ndarray]:
    """Os 5 painéis de uma linha da P4, lidos do disco."""
    nome = Path(linha["arquivo"]).stem
    s = int(linha["semente_etapa3"])
    img = np.array(Image.open(DADOS / "classification_task" / linha["arquivo"]).convert("L"))
    caminho_real = DADOS / "segmentation_task" / "test" / "masks" / f"{nome}.png"
    real = (
        (np.array(Image.open(caminho_real).convert("L")) > 127).astype(np.uint8)
        if caminho_real.exists()
        else np.zeros_like(img)
    )
    prev_png = RAIZ / "mascaras_previstas" / "etapa2" / f"s{s}" / f"{nome}.png"
    prev = (np.array(Image.open(prev_png).convert("L")) > 127).astype(np.uint8)
    recorte = np.array(
        Image.open(RAIZ / "recortes" / "etapa3" / f"s{s}" / f"{nome}.png").convert("L")
    )
    assert img.shape == real.shape == prev.shape, f"tamanhos diferentes em {nome}"
    return [img, real * 255, prev * 255, sobreposicao(img, real, prev), recorte]


PLANOS = {"ax": "axial", "co": "coronal", "sa": "sagital"}


def rotulo(linha: pd.Series) -> str:
    """Rótulo da linha em 4 linhas curtas (cabe na coluna à esquerda dos painéis)."""

    def pred(col_pred: str, col_acerto: str) -> str:
        return f"{NOMES[linha[col_pred]]} ({'acerto' if linha[col_acerto] else 'erro'})"

    dice = f"{linha['dice']:.2f}".replace(".", ",")
    return (
        f"Real: {NOMES[linha['classe_real']]}\n"
        f"E1: {pred('pred_etapa1', 'acerto_etapa1')}\n"
        f"E3: {pred('pred_etapa3', 'acerto_etapa3')}\n"
        f"Dice {dice} · {PLANOS[linha['plano']]} · s{int(linha['semente_etapa3'])}"
    )


def desenhar(linhas: list[pd.Series], lado: float, fonte: float, prefixos=None):
    """Grade: coluna de rótulos + 5 painéis quadrados de `lado` polegadas por linha."""
    n, ncol = len(linhas), len(COLUNAS)
    col_rotulo, folga, topo = 1.25 * fonte / 7, 0.04, 0.2 * fonte / 7
    largura = col_rotulo + ncol * lado + (ncol - 1) * folga + 0.02
    altura = topo + n * lado + (n - 1) * folga + 0.02
    fig = plt.figure(figsize=(largura, altura))
    for i, linha in enumerate(linhas):
        y0 = altura - topo - (i + 1) * lado - i * folga
        prefixo = f"{prefixos[i]}\n" if prefixos else ""
        fig.text(
            0.02 / largura,
            (y0 + lado / 2) / altura,
            prefixo + rotulo(linha),
            fontsize=fonte,
            ha="left",
            va="center",
            linespacing=1.3,
        )
        for j, painel in enumerate(paineis(linha)):
            x0 = col_rotulo + j * (lado + folga)
            ax = fig.add_axes([x0 / largura, y0 / altura, lado / largura, lado / altura])
            if painel.ndim == 2:
                ax.imshow(painel, cmap="gray", vmin=0, vmax=255)
            else:
                ax.imshow(painel)
            ax.set_xticks([])
            ax.set_yticks([])
            if i == 0:
                ax.set_title(COLUNAS[j], fontsize=fonte, weight="bold", pad=2)
    return fig


def main() -> None:
    plt.rcParams["font.family"] = ["Arial", "DejaVu Sans"]
    p4 = pd.read_csv(P4)
    SAIDA.mkdir(exist_ok=True)
    if "--candidatos" in sys.argv:
        linhas, prefixos = [], []
        for classe, transicao in CATEGORIAS:
            cand = candidatos(p4, classe, transicao)
            print(
                f"\n{NOMES[classe]} · {transicao} (mediana do Dice na categoria: "
                f"{p4[(p4.classe_real == classe) & (p4.transicao == transicao)].dice.median():.3f})"
            )
            for k, (_, linha) in enumerate(cand.iterrows(), start=1):
                cod = f"{CODIGOS[classe]}-{k}"
                print(
                    f"  {cod}: {linha['arquivo']} · semente {linha['semente_etapa3']} · "
                    f"Dice {linha['dice']:.3f}"
                )
                linhas.append(linha)
                prefixos.append(f"[{cod}]")
        fig = desenhar(linhas, lado=1.6, fonte=9, prefixos=prefixos)
        fig.savefig(SAIDA / "fig2_candidatos.png", dpi=110)
        print("\nSalvo em artigo/fig2_candidatos.png")
        return
    if len(ESCOLHIDOS) != len(CATEGORIAS):
        raise SystemExit("Preencha ESCOLHIDOS (um por categoria) ou use --candidatos.")
    linhas = []
    for (arquivo, s), (classe, transicao) in zip(ESCOLHIDOS, CATEGORIAS, strict=True):
        linha = p4[(p4["arquivo"] == arquivo) & (p4["semente_etapa3"] == s)].iloc[0]
        assert (linha["classe_real"], linha["transicao"]) == (classe, transicao), arquivo
        linhas.append(linha)
    fig = desenhar(linhas, lado=0.85, fonte=7)  # ≈ 13,5 × 9,5 cm: cabe na largura de 2 colunas
    for ext in ("png", "pdf"):
        fig.savefig(SAIDA / f"figura2.{ext}", dpi=300)
    print("Salvo em artigo/figura2.png e .pdf")


if __name__ == "__main__":
    main()
