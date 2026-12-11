from docx import Document

from scripts.rascunho_docx import blocos, converter

MD = """# II. Metodologia

Primeira linha
continua no mesmo parágrafo.

## A. Dados
- item um
- item dois

Outro parágrafo.
"""


def test_blocos_titulos_paragrafos_e_itens():
    assert blocos(MD) == [
        ("titulo1", "II. Metodologia"),
        ("paragrafo", "Primeira linha continua no mesmo parágrafo."),
        ("titulo2", "A. Dados"),
        ("item", "item um"),
        ("item", "item dois"),
        ("paragrafo", "Outro parágrafo."),
    ]


def test_converter_grava_docx(tmp_path):
    md, docx = tmp_path / "x.md", tmp_path / "x.docx"
    md.write_text(MD, encoding="utf-8")
    converter(md, docx)
    textos = [(p.style.name, p.text) for p in Document(docx).paragraphs]
    assert textos[0] == ("Heading 1", "II. Metodologia")
    assert ("List Bullet", "item dois") in textos
    assert textos[-1] == ("Normal", "Outro parágrafo.")
