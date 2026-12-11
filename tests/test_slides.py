from pathlib import Path

import pytest

from scripts.slides import RAIZ, montar, numeros

TEM_DADOS = (RAIZ / "data" / "brisc2025").exists()


@pytest.fixture(scope="module")
def n():
    return numeros()


def test_numeros_batem_com_os_valores_registrados(n):
    # valores registrados no CLAUDE.md / guia de estudo
    assert (n["n_treino"], n["n_val"], n["n_teste"], n["n_excluidas"]) == (
        "4.241",
        "750",
        "1.000",
        "9",
    )
    assert n["f1_e1"] == "0,989 ± 0,005"
    assert n["f1_e3"] == "0,967 ± 0,004"
    assert n["delta_f1"] == "−0,021 ± 0,001"
    assert (n["piorados"], n["corrigidos"]) == ("92", "20")
    assert (n["glioma_para_men"], n["gliomas_perdidos"]) == ("16", "18")
    assert n["fd_sem_tumor_e1"] == "0"
    assert n["fp_sem_tumor"] == "3"
    assert (n["pit_piorados"], n["pit_corrigidos"]) == ("40", "0")
    assert (n["n_caixa_peq"], n["acc_caixa_peq"]) == ("59", "0,797")
    assert (n["dice_med_piorou"], n["dice_med_manteve"]) == ("0,892", "0,930")
    assert n["dice_glioma_ax"] == "0,658"
    assert (n["sem_tumor_inteiras"], n["sem_tumor_aval"]) == ("417", "420")
    assert n["acc_caixa_peq_pct"] == "79,7"
    # por plano (abas P1_por_plano e P3_por_plano): a maior perda do recorte é no axial
    assert (n["f1_e1_ax"], n["f1_e3_ax"], n["f1_e3_sa"]) == ("0,990", "0,961", "0,975")
    # pipeline guiado = U-Net (~11,5 ms) + classificador (~10,0 ms): cerca do dobro da E1
    assert (n["inf_e1"], n["inf_guiada"]) == ("10,9", "21,5")


@pytest.mark.skipif(not TEM_DADOS, reason="precisa das imagens da BRISC em data/")
def test_apresentacao_tem_8_slides_com_notas_e_resposta_no_final(n, tmp_path):
    prs = montar(n)
    assert len(prs.slides) == 8
    for slide in prs.slides:
        assert slide.notes_slide.notes_text_frame.text.strip()
    titulo_final = prs.slides[7].shapes[0].text_frame.text
    assert titulo_final.startswith("Não:")
    # roteiro de ~10 min: entre 1.100 e 1.450 palavras (≈ 130 palavras/min com pausas)
    palavras = sum(len(s.notes_slide.notes_text_frame.text.split()) for s in prs.slides)
    assert 1100 <= palavras <= 1450
    caminho = Path(tmp_path) / "x.pptx"
    prs.save(caminho)
    assert caminho.stat().st_size > 0
