"""Gera o splits.csv (colunas: arquivo, classe, particao).

Mantém o teste oficial da BRISC 2025. A validação é 15% do treino oficial,
estratificada por classe e plano (random_state=42). Imagens de treino idênticas
a imagens do teste ficam como "excluida_duplicata_teste".

Uso: .venv/Scripts/python scripts/gerar_splits.py
"""

import hashlib
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

PROJETO = Path(__file__).resolve().parents[1]
RAIZ = PROJETO / "data" / "brisc2025" / "classification_task"
SAIDA = PROJETO / "splits.csv"
FRACAO_VAL = 0.15
SEMENTE = 42


def main() -> None:
    linhas = []
    for caminho in sorted(RAIZ.glob("*/*/*.jpg")):
        linhas.append(
            {
                "arquivo": caminho.relative_to(RAIZ).as_posix(),
                "classe": caminho.parts[-2],
                "particao": caminho.parts[-3],
                "plano": caminho.stem.split("_")[4],
                "md5": hashlib.md5(caminho.read_bytes()).hexdigest(),
            }
        )
    df = pd.DataFrame(linhas)

    # Cópias de imagens do teste não entram no treino (regra 3 da divisão)
    md5_teste = set(df.loc[df.particao == "test", "md5"])
    dup_teste = (df.particao == "train") & df.md5.isin(md5_teste)

    # Sorteio por imagem distinta, para cópias ficarem na mesma partição
    treino = df[(df.particao == "train") & ~dup_teste]
    grupos = treino.groupby("md5").first().reset_index()
    estrato = grupos.classe + "_" + grupos.plano
    _, val_md5 = train_test_split(
        grupos.md5, test_size=FRACAO_VAL, stratify=estrato, random_state=SEMENTE
    )

    df["particao"] = df.particao.map({"train": "treino", "test": "teste"})
    df.loc[(df.particao == "treino") & df.md5.isin(set(val_md5)), "particao"] = "validacao"
    df.loc[dup_teste, "particao"] = "excluida_duplicata_teste"

    df[["arquivo", "classe", "particao"]].to_csv(SAIDA, index=False)
    print(f"Salvo: {SAIDA} ({len(df)} linhas)\n")
    print(pd.crosstab([df.particao, df.classe], df.plano, margins=True))


if __name__ == "__main__":
    main()
