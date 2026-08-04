#!/usr/bin/env python3
"""Ingestion d'un corpus : parsing, decoupage, embeddings, insertion.

Usage :
    python scripts/ingest.py --strategy recursive --chunk-size 512 --overlap 64

Chaque execution cree un `chunking_run` distinct : plusieurs strategies
peuvent donc coexister sur le meme corpus, ce qui est la condition pour
comparer E1 sans reconstruire la base.
"""

from __future__ import annotations

import argparse
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=Path("data/corpus"))
    parser.add_argument(
        "--strategy",
        choices=["fixed", "recursive", "semantic"],
        default="recursive",
    )
    parser.add_argument("--chunk-size", type=int, default=512)
    parser.add_argument("--overlap", type=int, default=64)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument(
        "--skip-index",
        action="store_true",
        help="Ne pas reconstruire l'index vectoriel apres insertion.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    # TODO: implementer le pipeline
    #
    #   1. Lister les fichiers du corpus, calculer leur hash, ignorer
    #      ceux deja ingeres a l'identique.
    #   2. Parser selon l'extension (pdf / markdown / html).
    #   3. Creer un chunking_run, puis decouper chaque document.
    #   4. Embedder par lots (batch-size) — c'est l'etape lente.
    #   5. Inserer les chunks avec leur provenance.
    #   6. Reconstruire l'index HNSW, sauf si --skip-index.
    #
    # Point d'attention : construire l'index vectoriel APRES l'insertion.
    # L'inverse ralentit considerablement l'ingestion.
    raise NotImplementedError


if __name__ == "__main__":
    main()
