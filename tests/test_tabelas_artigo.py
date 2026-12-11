from pathlib import Path

import pandas as pd
import pytest
from docx import Document

from scripts.tabelas_artigo import (
    COLUNAS_MAIOR_MELHOR_T3,
    fmt,
    fmt_p,
    ic_mais_conservador,
    melhores,
    salvar_docx,
    tabela1,
    tabela2,
    tabela3,
)

RESULTADOS = Path(__file__).resolve().parent.parent / "resultados"


@pytest.fixture(scope="module")
def planilhas():
    return (
        pd.read_csv(RESULTADOS / "etapa1" / "P1_classificacao.csv"),
        pd.read_csv(RESULTADOS / "etapa2" / "P2_segmentacao.csv"),
        pd.read_csv(RESULTADOS / "etapa3" / "P3_guiada.csv"),
    )


def test_fmt_virgula_decimal_e_ddof1():
    s = pd.Series([0.989, 0.982, 0.992])  # média 0,98767; DP amostral 0,00513
    assert fmt(s) == "0,988 ± 0,005"
    assert fmt(s, 1, pct=True) == "98,8 ± 0,5"


def test_fmt_negativo_usa_sinal_de_menos_tipografico():
    assert fmt(pd.Series([-0.0222, -0.0204, -0.0217])) == "−0,021 ± 0,001"


@pytest.mark.parametrize(
    ("p", "esperado"),
    [(8.241e-4, "8,2 × 10⁻⁴"), (1.93e-5, "1,9 × 10⁻⁵"), (0.0654, "0,065"), (1.0, "1,000")],
)
def test_fmt_p(p, esperado):
    assert fmt_p(p) == esperado


def test_ic_escolhe_limite_superior_mais_perto_de_zero():
    linhas = pd.DataFrame(
        {
            "ic95_delta_f1_macro_inf": [-0.03, -0.04, -0.02],
            "ic95_delta_f1_macro_sup": [-0.012, -0.005, -0.010],
        }
    )
    assert ic_mais_conservador(linhas) == "[−0,040; −0,005]"


def test_tabela1_bate_com_a_p1(planilhas):
    p1, _, _ = planilhas
    t = tabela1(p1).iloc[0]
    m, dp = p1["f1_macro"].mean(), p1["f1_macro"].std()
    assert t["F1-macro"] == f"{m:.3f} ± {dp:.3f}".replace(".", ",")
    assert t["F1-macro"] == "0,989 ± 0,005"  # valor registrado no CLAUDE.md
    assert t["Parâm. (M)"] == "4,01"
    assert t["Rev. sem tumor"] == "1,000 ± 0,000"
    assert t["AUC glioma"] == "0,9996 ± 0,0000"  # 4 casas: não pode parecer 1,000 (DP real 4,8e-5)


def test_melhores_marca_maior_media_e_mantem_empates():
    df = pd.DataFrame(
        {
            "a": ["0,900 ± 0,01", "0,950 ± 0,02", "0,950 ± 0,03"],
            "b": ["1,0 ± 0", "−1,0 ± 0", "0,5 ± 0"],
        }
    )
    assert melhores(df, ["a", "b"]) == {(1, "a"), (2, "a"), (0, "b")}


def test_melhores_na_tabela3(planilhas):
    p1, _, p3 = planilhas
    marcadas = melhores(tabela3(p1, p3), COLUNAS_MAIOR_MELHOR_T3)
    # imagem inteira (linha 0) vence em tudo; em sem tumor empata com o controle (linha 2)
    assert {(0, c) for c in COLUNAS_MAIOR_MELHOR_T3} <= marcadas
    assert marcadas - {(0, c) for c in COLUNAS_MAIOR_MELHOR_T3} == {(2, "Rev. sem tumor")}


def test_tabela2_bate_com_a_p2(planilhas):
    _, p2, _ = planilhas
    t = tabela2(p2).iloc[0]
    assert t["Dice total"] == "0,874 ± 0,004"
    assert t["Dice glioma"] == "0,741 ± 0,011"
    assert t["FP sem tumor (%)"] == "0,7 ± 1,2"


def test_tabela3_bate_com_a_p3(planilhas):
    p1, _, p3 = planilhas
    t = tabela3(p1, p3).set_index("Entrada")
    base = t.loc["Imagem inteira (Etapa 1)"]
    prev = t.loc["Recorte, máscara prevista (Etapa 3)"]
    real = t.loc["Recorte, máscara real (controle)"]
    assert base["F1-macro"] == "0,989 ± 0,005"
    assert (base["ΔF1-macro"], base["IC 95% do ΔF1"], base["McNemar p"]) == ("—", "—", "—")
    assert prev["F1-macro"] == "0,967 ± 0,004"
    assert prev["ΔF1-macro"] == "−0,021 ± 0,001"
    assert prev["IC 95% do ΔF1"] == "[−0,033; −0,008]"  # semente 1
    assert prev["McNemar p"] == "≤ 8,2 × 10⁻⁴"  # semente 1
    assert real["F1-macro"] == "0,962 ± 0,004"
    assert real["McNemar p"] == "≤ 1,3 × 10⁻⁴"


def test_tabela3_recusa_numero_errado_de_sementes(planilhas):
    p1, _, p3 = planilhas
    with pytest.raises(AssertionError):
        tabela3(p1.iloc[:2], p3)


def test_salvar_docx_grava_tres_tabelas(planilhas, tmp_path):
    p1, p2, p3 = planilhas
    caminho = tmp_path / "tabelas.docx"
    t3 = tabela3(p1, p3)
    salvar_docx([tabela1(p1), tabela2(p2), t3], caminho, [set(), set(), {(1, "F1-macro")}])
    doc = Document(caminho)
    assert len(doc.tables) == 3
    assert doc.tables[2].rows[0].cells[0].text == "Entrada"
    assert len(doc.tables[2].rows) == 4  # cabeçalho + 3 entradas
    col = list(t3.columns).index("F1-macro")
    negrito = [doc.tables[2].rows[r].cells[col].paragraphs[0].runs[0].bold for r in (1, 2, 3)]
    assert negrito == [None, True, None]  # linha de dados 1 = 2.ª linha da tabela
