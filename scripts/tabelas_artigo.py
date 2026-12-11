"""Gera as Tabelas 1–3 do artigo a partir das planilhas P1–P3 (nenhum número digitado).

Uso: python -m scripts.tabelas_artigo  →  artigo/tabelas.docx
"""

from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.shared import Pt

RAIZ = Path(__file__).resolve().parent.parent
RESULTADOS = RAIZ / "resultados"
SAIDA = RAIZ / "artigo" / "tabelas.docx"

CLASSES = ["glioma", "meningioma", "no_tumor", "pituitary"]
NOMES = {
    "glioma": "glioma",
    "meningioma": "meningioma",
    "no_tumor": "sem tumor",
    "pituitary": "pituitária",
}
MENOS = "−"
SOBRESCRITO = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")


def _numero(x: float, casas: int) -> str:
    return f"{x:.{casas}f}".replace("-", MENOS).replace(".", ",")


def fmt(serie: pd.Series, casas: int = 3, pct: bool = False) -> str:
    """Média ± DP (ddof=1) com vírgula decimal; pct=True multiplica por 100."""
    fator = 100 if pct else 1
    media, dp = serie.mean() * fator, serie.std(ddof=1) * fator
    return f"{_numero(media, casas)} ± {_numero(dp, casas)}"


def fmt_p(p: float) -> str:
    """p em notação científica: 8,2 × 10⁻⁴ (ou 0,065 se p ≥ 0,001)."""
    if p >= 1e-3:
        return _numero(p, 3)
    mantissa, expoente = f"{p:.1e}".split("e")
    return f"{mantissa.replace('.', ',')} × 10{str(int(expoente)).translate(SOBRESCRITO)}"


def ic_mais_conservador(linhas: pd.DataFrame) -> str:
    """IC 95% da semente cujo limite superior fica mais perto de zero (o menos favorável)."""
    linha = linhas.loc[linhas["ic95_delta_f1_macro_sup"].idxmax()]
    inf, sup = linha["ic95_delta_f1_macro_inf"], linha["ic95_delta_f1_macro_sup"]
    return f"[{_numero(inf, 3)}; {_numero(sup, 3)}]"


def _revocacoes(df: pd.DataFrame) -> dict[str, str]:
    return {f"Rev. {NOMES[c]}": fmt(df[f"revocacao_{c}"]) for c in CLASSES}


def tabela1(p1: pd.DataFrame) -> pd.DataFrame:
    linha = {
        "Modelo": "EfficientNet-B0",
        "Regime": "Transfer",
        "Parâm. (M)": _numero(p1["n_parametros"].iloc[0] / 1e6, 2),
        "Acur. (%)": fmt(p1["acuracia"], 1, pct=True),
        "Acur. bal. (%)": fmt(p1["acuracia_balanceada"], 1, pct=True),
        "F1-macro": fmt(p1["f1_macro"]),
        **_revocacoes(p1),
        "AUC glioma": fmt(p1["auc_glioma"], 4),  # com 3 casas, 0,9996 viraria "1,000"
        "Inferência (ms)": fmt(p1["tempo_inferencia_ms"], 1),
    }
    return pd.DataFrame([linha])


def tabela2(p2: pd.DataFrame) -> pd.DataFrame:
    linha = {
        "Modelo": "U-Net (EfficientNet-B0)",
        "Regime": "Transfer",
        "Dice total": fmt(p2["dice_total"]),
        "Dice sem vazias": fmt(p2["dice_sem_mascaras_vazias"]),
        "IoU total": fmt(p2["iou_total"]),
        **{f"Dice {NOMES[c]}": fmt(p2[f"dice_{c}"]) for c in ["glioma", "meningioma", "pituitary"]},
        "FP sem tumor (%)": fmt(p2["fp_mascaras_vazias_pct"], 1),
    }
    return pd.DataFrame([linha])


def tabela3(p1: pd.DataFrame, p3: pd.DataFrame) -> pd.DataFrame:
    def linha(nome: str, df: pd.DataFrame, comparada: bool) -> dict[str, str]:
        return {
            "Entrada": nome,
            "Regime": "Transfer",
            "Acur. (%)": fmt(df["acuracia"], 1, pct=True),
            "F1-macro": fmt(df["f1_macro"]),
            "ΔF1-macro": fmt(df["delta_f1_macro_vs_P1"]) if comparada else "—",
            "IC 95% do ΔF1": ic_mais_conservador(df) if comparada else "—",
            **_revocacoes(df),
            "McNemar p": f"≤ {fmt_p(df['mcnemar_p'].max())}" if comparada else "—",
        }

    prevista = p3[p3["origem_mascara_teste"] == "prevista"]
    real = p3[p3["origem_mascara_teste"] == "real"]
    assert len(prevista) == len(real) == len(p1) == 3, "esperadas 3 sementes por configuração"
    return pd.DataFrame(
        [
            linha("Imagem inteira (Etapa 1)", p1, False),
            linha("Recorte, máscara prevista (Etapa 3)", prevista, True),
            linha("Recorte, máscara real (controle)", real, True),
        ]
    )


COLUNAS_MAIOR_MELHOR_T3 = ["Acur. (%)", "F1-macro"] + [f"Rev. {NOMES[c]}" for c in CLASSES]


def _media_exibida(celula: str) -> float:
    """Lê a média como aparece na célula ("0,989 ± 0,005" → 0.989)."""
    return float(celula.split(" ± ")[0].replace(",", ".").replace(MENOS, "-"))


def melhores(df: pd.DataFrame, colunas: list[str]) -> set[tuple[int, str]]:
    """Células (linha, coluna) com a maior média exibida em cada coluna; empates ficam todos."""
    marcadas = set()
    for col in colunas:
        medias = df[col].map(_media_exibida)
        marcadas |= {(i, col) for i in medias.index[medias == medias.max()]}
    return marcadas


LEGENDAS = [
    "Tabela 1 — Classificação com imagem inteira (Etapa 1), teste, média ± DP em 3 sementes.",
    "Tabela 2 — Segmentação (Etapa 2), teste, média ± DP em 3 sementes.",
    (
        "Tabela 3 — Comparativa: imagem inteira × recorte guiado, mesmo teste, média ± DP em "
        "3 sementes. ΔF1 em relação à Etapa 1 da mesma semente; IC 95% (bootstrap pareado) e "
        "p (McNemar exato) da semente menos favorável."
    ),
]


def salvar_docx(
    tabelas: list[pd.DataFrame],
    caminho: Path,
    negrito: list[set[tuple[int, str]]] | None = None,
) -> None:
    """Grava as tabelas num .docx; `negrito[k]` = células (linha, coluna) em negrito na tabela k."""
    negrito = negrito or [set() for _ in tabelas]
    doc = Document()
    secao = doc.sections[0]
    secao.orientation = WD_ORIENT.LANDSCAPE
    secao.page_width, secao.page_height = secao.page_height, secao.page_width
    for legenda, df, marcadas in zip(LEGENDAS, tabelas, negrito, strict=True):
        doc.add_paragraph(legenda)
        tabela = doc.add_table(rows=1, cols=len(df.columns), style="Table Grid")
        for celula, nome in zip(tabela.rows[0].cells, df.columns, strict=True):
            celula.text = nome
            celula.paragraphs[0].runs[0].bold = True
        for i, valores in df.iterrows():
            for celula, (col, valor) in zip(tabela.add_row().cells, valores.items(), strict=True):
                celula.text = str(valor)
                if (i, col) in marcadas:
                    celula.paragraphs[0].runs[0].bold = True
        for linha in tabela.rows:
            for celula in linha.cells:
                for run in celula.paragraphs[0].runs:
                    run.font.size = Pt(8)
        doc.add_paragraph()
    caminho.parent.mkdir(parents=True, exist_ok=True)
    doc.save(caminho)


def main() -> None:
    p1 = pd.read_csv(RESULTADOS / "etapa1" / "P1_classificacao.csv")
    p2 = pd.read_csv(RESULTADOS / "etapa2" / "P2_segmentacao.csv")
    p3 = pd.read_csv(RESULTADOS / "etapa3" / "P3_guiada.csv")
    tabelas = [tabela1(p1), tabela2(p2), tabela3(p1, p3)]
    negrito = [set(), set(), melhores(tabelas[2], COLUNAS_MAIOR_MELHOR_T3)]
    salvar_docx(tabelas, SAIDA, negrito)
    print("Negrito na Tabela 3:", sorted(negrito[2], key=lambda x: (x[1], x[0])))
    for legenda, df in zip(LEGENDAS, tabelas, strict=True):
        print(f"\n{legenda}\n{df.T.to_string(header=False)}")
    print(f"\nSalvo em {SAIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
