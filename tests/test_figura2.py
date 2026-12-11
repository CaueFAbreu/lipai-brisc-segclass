import numpy as np
import pandas as pd
import pytest

from scripts.figura2 import candidatos, sobreposicao


def _p4(linhas):
    return pd.DataFrame(
        linhas, columns=["arquivo", "classe_real", "transicao", "dice", "semente_etapa3"]
    )


def test_candidatos_pega_os_mais_proximos_da_mediana_e_respeita_categoria():
    p4 = _p4(
        [
            ("a", "glioma", "erro→acerto", 0.10, 0),
            ("b", "glioma", "erro→acerto", 0.50, 0),  # mediana = 0,50
            ("c", "glioma", "erro→acerto", 0.55, 1),
            ("d", "glioma", "erro→acerto", 0.90, 2),
            ("e", "glioma", "erro→acerto", 0.40, 1),
            ("x", "glioma", "acerto→erro", 0.50, 0),  # outra transição
            ("y", "meningioma", "erro→acerto", 0.50, 0),  # outra classe
        ]
    )
    cand = candidatos(p4, "glioma", "erro→acerto", n=3)
    assert list(cand["arquivo"]) == ["b", "c", "e"]  # distâncias 0; 0,05; 0,10


def test_candidatos_desempate_deterministico_por_arquivo_e_semente():
    p4 = _p4(
        [("b", "no_tumor", "acerto→acerto", 1.0, s) for s in (2, 0)]
        + [("a", "no_tumor", "acerto→acerto", 1.0, 1)]
    )
    cand = candidatos(p4, "no_tumor", "acerto→acerto", n=3)
    # a mesma imagem em outra semente não conta como novo candidato
    assert list(zip(cand["arquivo"], cand["semente_etapa3"])) == [("a", 1), ("b", 0)]


def test_candidatos_devolve_menos_quando_a_categoria_e_pequena():
    p4 = _p4([("a", "glioma", "erro→erro", 0.3, 0)])
    assert len(candidatos(p4, "glioma", "erro→erro", n=3)) == 1


def test_candidatos_categoria_vazia_falha():
    with pytest.raises(ValueError):
        candidatos(_p4([("a", "glioma", "erro→erro", 0.3, 0)]), "pituitary", "erro→acerto")


def test_sobreposicao_cores_vp_fp_fn():
    img = np.zeros((1, 4), dtype=np.uint8)
    real = np.array([[1, 0, 1, 0]])
    prev = np.array([[1, 1, 0, 0]])
    rgb = sobreposicao(img, real, prev)
    assert rgb[0, 0].argmax() == 1  # VP verde
    assert rgb[0, 1].argmax() == 0  # FP vermelho
    assert rgb[0, 2].argmax() == 2  # FN azul
    assert (rgb[0, 3] == 0).all()  # VN: só a imagem (preta)
