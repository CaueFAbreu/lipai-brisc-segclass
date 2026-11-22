"""Inspeção da BRISC 2025 (classification_task): contagens, formato das imagens e duplicatas.

Uso: .venv/Scripts/python scripts/inspecionar_brisc.py
"""

import hashlib
from collections import Counter
from pathlib import Path

import pandas as pd
from PIL import Image

RAIZ = Path(__file__).resolve().parents[1] / "data" / "brisc2025" / "classification_task"

# Tabela do documento de regras (Seção 3), total treino + teste.
# Obs.: nos arquivos o sagital é "sa" (o documento escreve "as").
ESPERADO = {
    "glioma": {"ax": 432, "co": 509, "sa": 460},
    "meningioma": {"ax": 557, "co": 515, "sa": 563},
    "pituitary": {"ax": 544, "co": 594, "sa": 619},
    "no_tumor": {"ax": 404, "co": 358, "sa": 445},
}


def listar() -> pd.DataFrame:
    linhas = []
    for caminho in sorted(RAIZ.glob("*/*/*.jpg")):
        particao, classe = caminho.parts[-3], caminho.parts[-2]
        plano = caminho.stem.split("_")[4]  # brisc2025_<split>_<idx>_<tumor>_<plano>_t1
        linhas.append(
            {
                "arquivo": caminho.relative_to(RAIZ).as_posix(),
                "classe": classe,
                "particao": particao,
                "plano": plano,
                "md5": hashlib.md5(caminho.read_bytes()).hexdigest(),
            }
        )
    return pd.DataFrame(linhas)


def main() -> None:
    df = listar()
    print(f"Total de imagens: {len(df)}\n")

    print("Contagem por partição x classe x plano:")
    print(pd.crosstab([df.particao, df.classe], df.plano, margins=True), "\n")

    total = pd.crosstab(df.classe, df.plano)
    esperado = pd.DataFrame(ESPERADO).T[total.columns]
    print("Diferença (encontrado - documento), treino + teste:")
    print(total - esperado.loc[total.index], "\n")

    # Formato: amostra de 300 imagens
    amostra = df.sample(300, random_state=0)
    tamanhos, modos = Counter(), Counter()
    for arq in amostra.arquivo:
        with Image.open(RAIZ / arq) as im:
            tamanhos[im.size] += 1
            modos[im.mode] += 1
    print("Modos (amostra de 300):", dict(modos))
    print("Tamanhos mais comuns (amostra de 300):", tamanhos.most_common(5), "\n")

    # Duplicatas exatas
    grupos = df.groupby("md5")
    dup = df[df.md5.isin([h for h, g in grupos if len(g) > 1])]
    print(f"Grupos de duplicatas exatas: {dup.md5.nunique()} ({len(dup)} arquivos)")
    if len(dup):
        resumo = dup.groupby("md5").agg(
            particoes=("particao", lambda s: "+".join(sorted(set(s)))),
            classes=("classe", lambda s: "+".join(sorted(set(s)))),
            n=("arquivo", "size"),
        )
        print("Por combinação de partições:")
        print(resumo.particoes.value_counts().to_string())
        print("Grupos com classes diferentes:", (resumo.classes.str.contains(r"\+")).sum())
        print("\nExemplos:")
        print(dup.sort_values("md5").head(10)[["arquivo", "md5"]].to_string(index=False))


if __name__ == "__main__":
    main()
