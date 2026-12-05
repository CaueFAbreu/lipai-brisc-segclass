"""Comparação pareada Etapa 1 × Etapa 3 (mesmas imagens de teste, sementes pareadas)."""

import numpy as np
import pandas as pd
from scipy.stats import binomtest
from sklearn.metrics import f1_score

TRANSICOES = {
    (True, True): "acerto→acerto",
    (True, False): "acerto→erro",
    (False, True): "erro→acerto",
    (False, False): "erro→erro",
}


def mcnemar(acerto_e1, acerto_e3):
    """McNemar exato (binomial bilateral sobre os pares discordantes).

    b = acertos só na Etapa 1; c = acertos só na Etapa 3. Sem pares discordantes, p = 1.
    """
    a1 = np.asarray(acerto_e1, dtype=bool)
    a3 = np.asarray(acerto_e3, dtype=bool)
    b, c = int((a1 & ~a3).sum()), int((~a1 & a3).sum())
    p = 1.0 if b + c == 0 else binomtest(b, b + c, 0.5).pvalue
    return b, c, float(p)


def _f1_macro(y, pred, rotulos):
    return f1_score(y, pred, labels=rotulos, average="macro", zero_division=0)


def bootstrap_delta_f1(y, pred_e1, pred_e3, n=1000, semente=0, rotulos=None):
    """Delta de F1-macro (E3 − E1) e IC 95% por bootstrap pareado (percentis).

    Cada reamostragem sorteia os mesmos índices para os dois modelos.
    """
    y, p1, p3 = (np.asarray(v) for v in (y, pred_e1, pred_e3))
    rotulos = np.unique(y) if rotulos is None else rotulos
    delta = _f1_macro(y, p3, rotulos) - _f1_macro(y, p1, rotulos)
    rng = np.random.default_rng(semente)
    deltas = np.empty(n)
    for i in range(n):
        idx = rng.integers(0, len(y), len(y))
        deltas[i] = _f1_macro(y[idx], p3[idx], rotulos) - _f1_macro(y[idx], p1[idx], rotulos)
    inf, sup = np.percentile(deltas, [2.5, 97.5])
    return float(delta), (float(inf), float(sup))


def montar_p4(e1, e3, seg, classe_interesse, id_execucao, semente):
    """Uma linha por imagem de teste: decisões das Etapas 1 e 3 e qualidade da máscara.

    e1, e3: predições no teste (arquivo, classe_real, plano, pred, prob_<classe>; e3 com
    recorte_vazio), na mesma ordem. seg: por imagem da Etapa 2 (arquivo, dice, iou,
    area_prevista_px) da mesma semente.
    """
    assert (e1.arquivo.values == e3.arquivo.values).all()
    assert (e1.classe_real.values == e3.classe_real.values).all()
    seg = seg.set_index("arquivo")
    acerto1 = (e1.pred == e1.classe_real).values
    acerto3 = (e3.pred == e3.classe_real).values
    p4 = pd.DataFrame(
        {
            "arquivo": e1.arquivo.values,
            "classe_real": e1.classe_real.values,
            "plano": e1.plano.values,
            "pred_etapa1": e1.pred.values,
            "prob_classe_interesse_etapa1": e1[f"prob_{classe_interesse}"].values,
            "dice": e1.arquivo.map(seg.dice).values,
            "iou": e1.arquivo.map(seg.iou).values,
            "area_prevista_px": e1.arquivo.map(seg.area_prevista_px).values,
            "recorte_vazio": e3.recorte_vazio.values,
            "pred_etapa3": e3.pred.values,
            "prob_classe_interesse_etapa3": e3[f"prob_{classe_interesse}"].values,
            "acerto_etapa1": acerto1,
            "acerto_etapa3": acerto3,
            "mudou_decisao": e1.pred.values != e3.pred.values,
            "transicao": [TRANSICOES[(a, b)] for a, b in zip(acerto1, acerto3)],
            "id_execucao": id_execucao,
            "semente_etapa1": semente,
            "semente_etapa3": semente,
        }
    )
    assert p4.dice.notna().all(), "imagem de teste sem Dice da Etapa 2"
    return p4


def resumo_mudancas(p4):
    """Por classe e transição: nº de casos, Dice médio e quantos tinham recorte vazio."""
    return (
        p4.groupby(["classe_real", "transicao"])
        .agg(
            n=("arquivo", "size"),
            dice_medio=("dice", "mean"),
            recorte_vazio=("recorte_vazio", "sum"),
        )
        .reset_index()
    )
