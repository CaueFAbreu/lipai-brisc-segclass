import numpy as np
from PIL import Image

from scripts.recorte import caixa_recorte, recortar


def mascara(alt, larg, *blocos):
    """Máscara 0/255 com blocos (y0, y1, x0, x1), fins exclusivos."""
    m = np.zeros((alt, larg), dtype=np.uint8)
    for y0, y1, x0, x1 in blocos:
        m[y0:y1, x0:x1] = 255
    return m


def test_mascara_vazia_usa_imagem_inteira():
    img = Image.new("L", (64, 48))
    assert caixa_recorte(np.zeros((48, 64))) is None
    saida, caixa = recortar(img, np.zeros((48, 64)))
    assert caixa is None
    assert saida is img


def test_caixa_simples_com_margem():
    # caixa x 20..40, y 40..60 (20 px); margem 3 px de cada lado
    m = mascara(100, 100, (40, 60, 20, 40))
    assert caixa_recorte(m) == (17, 37, 43, 63)
    saida, _ = recortar(Image.new("L", (100, 100)), m)
    assert saida.size == (26, 26)


def test_caixa_limitada_as_bordas():
    # caixa 0..10 (10 px), margem 1,5: -2 vira 0 e 11,5 arredonda para 12
    m = mascara(50, 50, (0, 10, 0, 10))
    assert caixa_recorte(m) == (0, 0, 12, 12)


def test_dois_componentes_numa_caixa():
    # x 10..70 (60 px, margem 9); y 10..40 (30 px, margem 4,5)
    m = mascara(100, 100, (10, 20, 10, 20), (30, 40, 60, 70))
    assert caixa_recorte(m) == (1, 5, 79, 45)


def test_imagem_nao_quadrada():
    # 80 x 120; x 50..60 (margem 1,5); y ocupa a altura toda (cortado na borda)
    m = mascara(80, 120, (0, 80, 50, 60))
    assert caixa_recorte(m) == (48, 0, 62, 80)
    saida, _ = recortar(Image.new("L", (120, 80)), m)
    assert saida.size == (14, 80)


def test_mascara_de_um_pixel_ainda_recorta():
    # 1 px em (y=5, x=7); margem 0,15 arredondada para fora: caixa 3 x 3
    m = mascara(20, 20, (5, 6, 7, 8))
    assert caixa_recorte(m) == (6, 4, 9, 7)
