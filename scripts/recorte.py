"""Recorte guiado pela máscara (Etapa 3)."""

import math

import numpy as np

MARGEM = 0.15


def caixa_recorte(mascara, margem=MARGEM):
    """Caixa (esq, topo, dir, base) da máscara, com margem e limitada às bordas.

    A caixa envolve todos os componentes. A margem é uma fração da largura
    (horizontal) e da altura (vertical) da caixa, aplicada em cada lado e
    arredondada para fora. Coordenadas no formato de `Image.crop` (dir e base
    exclusivos). Máscara vazia: devolve None (o chamador usa a imagem inteira).
    """
    m = np.asarray(mascara) > 0
    linhas, colunas = np.nonzero(m)
    if len(linhas) == 0:
        return None
    alt, larg = m.shape
    x0, x1 = colunas.min(), colunas.max() + 1
    y0, y1 = linhas.min(), linhas.max() + 1
    mx, my = margem * (x1 - x0), margem * (y1 - y0)
    return (
        max(0, math.floor(x0 - mx)),
        max(0, math.floor(y0 - my)),
        min(larg, math.ceil(x1 + mx)),
        min(alt, math.ceil(y1 + my)),
    )


def recortar(imagem, mascara, margem=MARGEM):
    """Recorta a imagem PIL pela caixa da máscara; máscara vazia: imagem inteira."""
    caixa = caixa_recorte(mascara, margem)
    if caixa is None:
        return imagem, None
    return imagem.crop(caixa), caixa
