"""Monta o artigo no modelo IEEE Conference (Word, A4) a partir dos rascunhos, tabelas e figuras.

O modelo oficial (conference-template-a4.docx, site do IEEE) vem em "Strict Open XML", que o
python-docx não lê; artigo/modelo_ieee_a4.docx é a mesma cópia salva pelo Word no formato padrão.
O modelo numera sozinho as seções (I., A.), as tabelas, as figuras e as referências.
Uso: python -m scripts.montar_artigo  →  artigo/montagem_teste.docx (o PDF sai pelo Word).
"""

import copy
import re
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm

from scripts.rascunho_docx import blocos
from scripts.tabelas_artigo import (
    COLUNAS_MAIOR_MELHOR_T3,
    LEGENDAS,
    RESULTADOS,
    melhores,
    tabela1,
    tabela2,
    tabela3,
)

RAIZ = Path(__file__).resolve().parent.parent
ARTIGO = RAIZ / "artigo"
MODELO = ARTIGO / "modelo_ieee_a4.docx"
RASCUNHO = ARTIGO / "rascunho"
SAIDA = ARTIGO / "montagem_teste.docx"
REPO = "https://github.com/CaueFAbreu/lipai-brisc-segclass"

AUTOR = (
    "Cauê F. Abreu\nOnboarding LIPAI\nUniversidade Federal de Uberlândia\nUberlândia, Brasil\n"
    "caue.abreu@ufu.br"
)
# Provisórias: o aluno reescreve junto com o texto.
LEGENDA_FIG1 = (
    "Desenho experimental: a linha de base (imagem inteira) e a classificação guiada pela "
    "segmentação partem da mesma imagem e são avaliadas no mesmo teste."
)
LEGENDA_FIG2 = (
    "Exemplos do teste: imagem, máscara real, máscara prevista, sobreposição (verde: acerto; "
    "vermelho: falso positivo; azul: falso negativo) e recorte usado na Etapa 3."
)

ETIQUETA = re.compile(r"\[([A-Za-z][\w-]*)\]")  # [U-Net]; não pega [Tabela 1] nem [Fig. 2]


def ler_referencias(md: Path) -> dict[str, str]:
    """Linhas `[Etiqueta] texto` do arquivo de referências, na ordem do arquivo."""
    refs = {}
    for linha in md.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\[([^\]]+)\]\s+(.+)$", linha.strip())
        if m:
            refs[m.group(1)] = m.group(2)
    return refs


def numerar_citacoes(textos: list[str], refs: dict[str, str]) -> dict[str, int]:
    """Número de cada referência pela ordem da primeira citação; etiqueta desconhecida é erro."""
    numeros: dict[str, int] = {}
    for texto in textos:
        for etiqueta in ETIQUETA.findall(texto):
            if etiqueta == "REPO":
                continue
            if etiqueta not in refs:
                raise ValueError(f"citação sem referência: [{etiqueta}]")
            numeros.setdefault(etiqueta, len(numeros) + 1)
    return numeros


def substituir_citacoes(texto: str, numeros: dict[str, int]) -> str:
    def troca(m: re.Match) -> str:
        etiqueta = m.group(1)
        return f"({REPO})" if etiqueta == "REPO" else f"[{numeros[etiqueta]}]"

    return ETIQUETA.sub(troca, texto)


def sem_prefixo(titulo: str) -> str:
    """'II. Metodologia' → 'Metodologia'; 'A. Dados' → 'Dados' (o modelo numera sozinho)."""
    return re.sub(r"^(?:[IVX]+|[A-Z])\.\s+", "", titulo)


def trechos_italico(texto: str) -> list[tuple[str, bool]]:
    """'a *b* c' → [('a ', False), ('b', True), (' c', False)]."""
    return [(t, i % 2 == 1) for i, t in enumerate(texto.split("*")) if t]


def titulo_resumo_chaves(md: Path) -> tuple[str, str, str]:
    """Título recomendado (1.º da lista, sem o comentário entre parênteses), resumo e palavras."""
    titulo = resumo = chaves = ""
    secao = ""
    for tipo, texto in blocos(md.read_text(encoding="utf-8")):
        if tipo == "titulo1":
            secao = texto
        elif tipo == "item" and secao.startswith("Título") and not titulo:
            titulo = re.sub(r"\s*\([^)]*\)$", "", texto)
        elif tipo == "paragrafo" and texto.startswith("Palavras-chave:"):
            chaves = texto.removeprefix("Palavras-chave:").strip()
        elif tipo == "paragrafo" and secao == "Resumo":
            resumo = texto
    return titulo, resumo, chaves


def transpor(df: pd.DataFrame, cabecalho: list[str]) -> pd.DataFrame:
    """Tabela larga (uma linha por configuração) → uma linha por métrica, para caber na coluna."""
    t = df.T.reset_index()
    t.columns = cabecalho
    return t


# ---------- escrita no modelo ----------


def _limpar_modelo(doc: Document) -> tuple:
    """Tira o texto de exemplo do modelo. Devolve (parágrafo-âncora do corpo, sectPr de 2 colunas)."""
    pars = doc.paragraphs
    com_secao = [
        p for p in pars if p._p.find(qn("w:pPr")) is not None and p._p.pPr.sectPr is not None
    ]
    fim_autores, fim_cabecalho, fim_corpo = com_secao[1], com_secao[2], com_secao[3]
    # autores: 1 bloco, 1 coluna
    for sect in (fim_autores._p.pPr.sectPr, fim_cabecalho._p.pPr.sectPr):
        sect.find(qn("w:cols")).set(qn("w:num"), "1")
    for p in (fim_autores, fim_cabecalho):  # quebras de coluna do layout de 3 colunas
        for br in p._p.iter(qn("w:br")):
            if br.get(qn("w:type")) == "column":
                br.getparent().remove(br)
    autores = [p for p in pars if p.style.name == "Author" and p.text.startswith("line 1")]
    for p in pars[1:3]:  # nota "Sub-titles are not captured" e linha vazia
        p._p.getparent().remove(p._p)
    autores[0].text = AUTOR
    for p in autores[1:]:
        p._p.getparent().remove(p._p)
    # corpo: apaga tudo entre o fim do cabeçalho e o parágrafo que fecha a seção de 2 colunas
    corpo = doc.element.body
    filhos = list(corpo)
    ini, fim = filhos.index(fim_cabecalho._p), filhos.index(fim_corpo._p)
    for el in filhos[ini + 1 : fim]:
        corpo.remove(el)
    # o parágrafo que fecha o corpo e os seguintes (aviso do IEEE, caixa de texto de exemplo)
    for par in filhos[fim:]:
        if par.tag == qn("w:p"):
            for r in list(par):
                if r.tag != qn("w:pPr"):
                    par.remove(r)
    fim_corpo.style = doc.styles["Normal"]
    # rodapé de copyright do IEEE (XXX-X-XXXX… ©20XX IEEE): não é publicação do IEEE
    for par in doc.sections[0].first_page_footer.paragraphs:
        for r in list(par._p):
            if r.tag != qn("w:pPr"):
                par._p.remove(r)
    # numeração das tabelas em português
    for lvl in doc.part.numbering_part.element.iter(qn("w:lvlText")):
        if lvl.get(qn("w:val")) == "TABLE %1. ":
            lvl.set(qn("w:val"), "TABELA %1. ")
    return fim_corpo, fim_corpo._p.pPr.sectPr


def _par(ancora, texto: str, estilo: str, italico_md: bool = False):
    p = ancora.insert_paragraph_before(style=estilo)
    for trecho, italico in trechos_italico(texto) if italico_md else [(texto, False)]:
        p.add_run(trecho).italic = italico or None
    return p


def _bordas(tabela) -> None:
    tblPr = tabela._tbl.tblPr
    bordas = OxmlElement("w:tblBorders")
    for lado in ("top", "left", "bottom", "right", "insideH", "insideV"):
        b = OxmlElement(f"w:{lado}")
        b.set(qn("w:val"), "single")
        b.set(qn("w:sz"), "4")
        b.set(qn("w:color"), "000000")
        bordas.append(b)
    tblPr.append(bordas)


def celula_sem_quebra(texto: str) -> str:
    """Espaço não separável após '±' e em volta de '×': '0,989 ± 0,005' só quebra antes do '±'."""
    return texto.replace(" ± ", " ± ").replace(" × ", " × ")


def _tabela(doc, ancora, legenda: str, df: pd.DataFrame, negrito: set[tuple[int, int]]) -> None:
    _par(ancora, re.sub(r"^Tabela \d+ — ", "", legenda), "table head")
    tabela = doc.add_table(rows=len(df) + 1, cols=len(df.columns))
    tabela.alignment = WD_TABLE_ALIGNMENT.CENTER
    _bordas(tabela)
    for j, col in enumerate(df.columns):
        cel = tabela.cell(0, j)
        cel.text = str(col)
        cel.paragraphs[0].style = doc.styles["table col head"]
    for i, linha in enumerate(df.itertuples(index=False), start=1):
        for j, valor in enumerate(linha):
            cel = tabela.cell(i, j)
            cel.text = celula_sem_quebra(str(valor))
            cel.paragraphs[0].style = doc.styles["table copy"]
            if j > 0:  # o estilo do modelo é justificado e estica os espaços
                cel.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            if (i - 1, j) in negrito:
                cel.paragraphs[0].runs[0].bold = True
    ancora._p.addprevious(tabela._tbl)


def _figura(ancora, caminho: Path, largura: Cm, legenda: str):
    p = ancora.insert_paragraph_before(style="Normal")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(caminho), width=largura)
    return _par(ancora, legenda, "figure caption")


def _fechar_secao(paragrafo, sect_modelo, colunas: int) -> None:
    """Põe uma quebra de seção contínua no fim do parágrafo (Word guarda a seção no seu fim)."""
    sect = copy.deepcopy(sect_modelo)
    sect.find(qn("w:cols")).set(qn("w:num"), str(colunas))
    paragrafo._p.get_or_add_pPr().append(sect)


def montar(saida: Path = SAIDA) -> dict[str, int]:
    """Gera o .docx e devolve as palavras de texto corrido por seção (para o orçamento)."""
    refs = ler_referencias(ARTIGO / "referencias_ieee.md")
    titulo, resumo, chaves = titulo_resumo_chaves(RASCUNHO / "00_titulo_resumo.md")
    secoes = sorted(RASCUNHO.glob("0[1-9]_*.md"))
    textos = [s.read_text(encoding="utf-8") for s in secoes]
    numeros = numerar_citacoes(textos, refs)

    p1 = pd.read_csv(RESULTADOS / "etapa1" / "P1_classificacao.csv")
    p2 = pd.read_csv(RESULTADOS / "etapa2" / "P2_segmentacao.csv")
    p3 = pd.read_csv(RESULTADOS / "etapa3" / "P3_guiada.csv")
    t3 = tabela3(p1, p3)
    negrito_t3 = {(i, t3.columns.get_loc(c)) for i, c in melhores(t3, COLUNAS_MAIOR_MELHOR_T3)}
    # (legenda, tabela, células em negrito, largura de 2 colunas?). Tabelas 1 e 2 têm uma linha
    # só: transpostas cabem numa coluna. A Tabela 3 (central) vai larga, uma linha por entrada.
    tabelas = {
        "[Tabela 1]": (LEGENDAS[0], transpor(tabela1(p1), ["Métrica", "Valor"]), set(), False),
        "[Tabela 2]": (LEGENDAS[1], transpor(tabela2(p2), ["Métrica", "Valor"]), set(), False),
        "[Tabela 3]": (LEGENDAS[2], t3, negrito_t3, True),
    }

    doc = Document(MODELO)
    doc.paragraphs[0].text = titulo
    ancora, sect_2col = _limpar_modelo(doc)

    p = _par(ancora, "", "Abstract")
    p.add_run("Resumo").italic = True
    p.add_run("—" + resumo)
    p = _par(ancora, "", "Keywords")
    p.add_run("Palavras-chave—" + chaves)

    palavras: dict[str, int] = {"Resumo": len(resumo.split())}
    fig1_posta = False
    ultimo = p
    for texto in textos:
        secao = ""
        for tipo, conteudo in blocos(texto):
            if tipo == "titulo1":
                secao = sem_prefixo(conteudo)
                ultimo = _par(ancora, secao, "Heading 1")
            elif tipo == "titulo2":
                ultimo = _par(ancora, sem_prefixo(conteudo), "Heading 2")
            elif conteudo in tabelas:
                legenda, df, negrito, larga = tabelas[conteudo]
                if larga:  # mesma ideia da Fig. 2: seção de 1 coluna só para a tabela
                    _fechar_secao(ultimo, sect_2col, 2)
                _tabela(doc, ancora, legenda, df, negrito)
                if larga:
                    ultimo = _par(ancora, "", "Normal")  # a seção precisa fechar num parágrafo
                    _fechar_secao(ultimo, sect_2col, 1)
            elif conteudo == "[Fig. 2]":  # largura de 2 colunas: seção de 1 coluna só para ela
                _fechar_secao(ultimo, sect_2col, 2)
                ultimo = _figura(ancora, ARTIGO / "figura2.png", Cm(14.4), LEGENDA_FIG2)
                _fechar_secao(ultimo, sect_2col, 1)
            else:
                estilo = "bullet list" if tipo == "item" else "Body Text"
                ultimo = _par(ancora, substituir_citacoes(conteudo, numeros), estilo)
                palavras[secao] = palavras.get(secao, 0) + len(conteudo.split())
                if not fig1_posta and "Fig. 1" in conteudo:
                    ultimo = _figura(ancora, ARTIGO / "figura1.png", Cm(8.5), LEGENDA_FIG1)
                    fig1_posta = True

    # título junto da 1.ª referência (sem isso, pode ficar sozinho no pé da coluna)
    _par(ancora, "Referências", "Heading 5").paragraph_format.keep_with_next = True
    for etiqueta in numeros:
        _par(ancora, refs[etiqueta], "references", italico_md=True)

    saida.parent.mkdir(parents=True, exist_ok=True)
    doc.save(saida)
    nao_citadas = [e for e in refs if e not in numeros]
    if nao_citadas:
        print("Referências não citadas no texto (ficaram de fora):", ", ".join(nao_citadas))
    return palavras


def main() -> None:
    palavras = montar()
    for secao, n in palavras.items():
        print(f"{secao:28s} {n:5d} palavras")
    print(f"{'Total':28s} {sum(palavras.values()):5d}")
    print(f"Salvo em {SAIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
