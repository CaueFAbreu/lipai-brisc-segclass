"""Converte os rascunhos do artigo (markdown simples) em .docx de uma coluna, para o Google Docs.

Suporta: títulos (#, ##, ###), parágrafos separados por linha em branco e listas com "- ".
Uso: python -m scripts.rascunho_docx  →  artigo/rascunho/<nome>.docx para cada <nome>.md
"""

from pathlib import Path

from docx import Document

PASTA = Path(__file__).resolve().parent.parent / "artigo" / "rascunho"


def blocos(texto: str) -> list[tuple[str, str]]:
    """Divide o markdown em blocos (tipo, texto): titulo1..3, item ou paragrafo."""
    saida = []
    for bloco in texto.strip().split("\n\n"):
        linhas = [linha.strip() for linha in bloco.strip().splitlines() if linha.strip()]
        if not linhas:
            continue
        if linhas[0].startswith("#"):
            nivel = len(linhas[0]) - len(linhas[0].lstrip("#"))
            saida.append((f"titulo{nivel}", linhas[0].lstrip("#").strip()))
            linhas = linhas[1:]
        if linhas and all(linha.startswith("- ") for linha in linhas):
            saida += [("item", linha[2:].strip()) for linha in linhas]
        elif linhas:
            saida.append(("paragrafo", " ".join(linhas)))
    return saida


def converter(md: Path, docx: Path) -> None:
    doc = Document()
    for tipo, texto in blocos(md.read_text(encoding="utf-8")):
        if tipo.startswith("titulo"):
            doc.add_heading(texto, level=int(tipo[-1]))
        elif tipo == "item":
            doc.add_paragraph(texto, style="List Bullet")
        else:
            doc.add_paragraph(texto)
    doc.save(docx)


def main() -> None:
    for md in sorted(PASTA.glob("*.md")):
        converter(md, md.with_suffix(".docx"))
        n = len(md.read_text(encoding="utf-8").split())
        print(f"{md.name} → {md.with_suffix('.docx').name} ({n} palavras)")


if __name__ == "__main__":
    main()
