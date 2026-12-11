import pandas as pd
import pytest
from docx import Document
from docx.oxml.ns import qn

from scripts.montar_artigo import (
    ARTIGO,
    REPO,
    celula_sem_quebra,
    ler_referencias,
    montar,
    numerar_citacoes,
    sem_prefixo,
    substituir_citacoes,
    titulo_resumo_chaves,
    transpor,
    trechos_italico,
)

REFS = {"A": "ref a", "B": "ref b", "C": "ref c"}


def test_ler_referencias_ignora_linhas_sem_etiqueta(tmp_path):
    md = tmp_path / "r.md"
    md.write_text("# Título\n\ntexto solto\n[U-Net] O. R., *Proc.*\n[B] outra\n", encoding="utf-8")
    assert ler_referencias(md) == {"U-Net": "O. R., *Proc.*", "B": "outra"}


def test_numeracao_pela_primeira_citacao_e_repo_fora():
    textos = ["visto em [B] e [A].", "de novo [B], código em [REPO]; ver [Tabela 1] e [Fig. 2]."]
    assert numerar_citacoes(textos, REFS) == {"B": 1, "A": 2}


def test_citacao_sem_referencia_e_erro():
    with pytest.raises(ValueError, match=r"\[Z\]"):
        numerar_citacoes(["[A] e [Z]"], REFS)


def test_substituir_citacoes():
    texto = substituir_citacoes("[B], [A] em [REPO]", {"B": 1, "A": 2})
    assert texto == f"[1], [2] em ({REPO})"


@pytest.mark.parametrize(
    ("entrada", "saida"),
    [
        ("II. Metodologia", "Metodologia"),
        ("IV. Conclusão", "Conclusão"),
        ("A. Dados e pré-processamento", "Dados e pré-processamento"),
        ("Etapa 1: imagem inteira", "Etapa 1: imagem inteira"),
    ],
)
def test_sem_prefixo(entrada, saida):
    assert sem_prefixo(entrada) == saida


def test_trechos_italico():
    assert trechos_italico('"T," *Sci. Data*, v. 1') == [
        ('"T," ', False),
        ("Sci. Data", True),
        (", v. 1", False),
    ]


def test_titulo_resumo_chaves(tmp_path):
    md = tmp_path / "00.md"
    md.write_text(
        "# Título (opções)\n\n- Primeiro título (14 palavras; recomendado)\n- Segundo\n\n"
        "# Resumo\n\nFrase um. Frase dois.\n\nPalavras-chave: a, b.\n",
        encoding="utf-8",
    )
    assert titulo_resumo_chaves(md) == ("Primeiro título", "Frase um. Frase dois.", "a, b.")


def test_celula_sem_quebra():
    assert celula_sem_quebra("0,989 ± 0,005") == "0,989 ± 0,005"
    assert celula_sem_quebra("≤ 8,2 × 10⁻⁴") == "≤ 8,2 × 10⁻⁴"


def test_transpor():
    df = pd.DataFrame([{"x": "1", "y": "2"}, {"x": "3", "y": "4"}])
    t = transpor(df, ["Métrica", "c1", "c2"])
    assert t.values.tolist() == [["x", "1", "3"], ["y", "2", "4"]]


@pytest.mark.skipif(not (ARTIGO / "figura2.png").exists(), reason="precisa das figuras do artigo")
def test_montagem_sem_restos_do_modelo(tmp_path):
    saida = tmp_path / "a.docx"
    palavras = montar(saida)
    doc = Document(saida)
    corpo = doc.element.body
    texto = "\n".join(p.text for p in doc.paragraphs)
    assert "Recorte guiado" in doc.paragraphs[0].text
    assert "We suggest" not in texto and "line 1:" not in texto
    assert "IEEE" not in "".join(p.text for p in doc.sections[0].first_page_footer.paragraphs)
    assert not list(corpo.iter(qn("w:txbxContent")))
    assert not [b for b in corpo.iter(qn("w:br")) if b.get(qn("w:type")) == "column"]
    estilos = [p.style.name for p in doc.paragraphs]
    assert estilos.count("Heading 1") == 4
    assert estilos.count("references") == 12  # todas as de referencias_ieee.md são citadas
    assert len(doc.tables) == 3
    t3 = doc.tables[2]  # larga: cabeçalho + 3 entradas, uma coluna por métrica
    assert (len(t3.rows), t3.cell(1, 0).text) == (4, "Imagem inteira (Etapa 1)")
    assert not any(t in texto for t in ("[U-Net]", "[BRISC]", "[REPO]", "[Tabela", "[Fig."))
    rotulos = [e.get(qn("w:val")) for e in doc.part.numbering_part.element.iter(qn("w:lvlText"))]
    assert "TABELA %1. " in rotulos and "TABLE %1. " not in rotulos
    assert set(palavras) == {
        "Resumo",
        "Introdução",
        "Metodologia",
        "Resultados e discussão",
        "Conclusão",
    }
