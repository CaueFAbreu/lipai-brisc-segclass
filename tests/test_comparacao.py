import numpy as np
import pytest

from scripts.comparacao import bootstrap_delta_f1, mcnemar


def test_mcnemar_sem_pares_discordantes():
    acertos = [True, True, False, True]
    assert mcnemar(acertos, acertos) == (0, 0, 1.0)


def test_mcnemar_exato_valor_conhecido():
    # 10 acertos só na E1, nenhum só na E3: p = 2 × 0,5^10
    e1 = [True] * 10 + [True] * 5
    e3 = [False] * 10 + [True] * 5
    b, c, p = mcnemar(e1, e3)
    assert (b, c) == (10, 0)
    assert p == pytest.approx(2 * 0.5**10)


def test_mcnemar_simetrico():
    rng = np.random.default_rng(1)
    e1, e3 = rng.random(200) > 0.2, rng.random(200) > 0.3
    b, c, p = mcnemar(e1, e3)
    assert mcnemar(e3, e1) == (c, b, pytest.approx(p))


def test_bootstrap_predicoes_identicas():
    rng = np.random.default_rng(2)
    y = rng.integers(0, 4, 300)
    pred = np.where(rng.random(300) < 0.9, y, (y + 1) % 4)
    delta, (inf, sup) = bootstrap_delta_f1(y, pred, pred, n=200)
    assert delta == 0.0
    assert (inf, sup) == (0.0, 0.0)


def test_bootstrap_reprodutivel_com_mesma_semente():
    rng = np.random.default_rng(3)
    y = rng.integers(0, 4, 300)
    p1 = np.where(rng.random(300) < 0.85, y, (y + 1) % 4)
    p3 = np.where(rng.random(300) < 0.85, y, (y + 2) % 4)
    assert bootstrap_delta_f1(y, p1, p3, n=200, semente=7) == bootstrap_delta_f1(
        y, p1, p3, n=200, semente=7
    )


def test_bootstrap_e3_perfeita_ic_acima_de_zero():
    rng = np.random.default_rng(4)
    y = rng.integers(0, 4, 400)
    p1 = np.where(rng.random(400) < 0.8, y, (y + 1) % 4)
    delta, (inf, sup) = bootstrap_delta_f1(y, p1, y, n=500)
    assert delta > 0
    assert 0 < inf <= delta <= sup
