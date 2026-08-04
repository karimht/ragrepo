"""Recherche hybride : interface Python vers les fonctions SQL.

La logique de fusion vit dans PostgreSQL (voir sql/003_hybrid_search.sql).
Ce module ne fait que l'appeler et typer les resultats : c'est
deliberate, pour que le planificateur puisse combiner les filtres de
metadonnees avec la recherche plutot que de filtrer apres coup.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class SearchMode(str, Enum):
    DENSE = "dense"
    LEXICAL = "lexical"
    HYBRID = "hybrid"


@dataclass
class RetrievedChunk:
    """Chunk recupere, avec sa provenance et ses scores."""

    chunk_id: int
    document_id: int
    title: str | None
    page_number: int | None
    section_path: str | None
    content: str
    score: float
    dense_rank: int | None = None
    lexical_rank: int | None = None

    def citation(self) -> str:
        """Reference lisible, a inserer dans la reponse generee."""
        parts = [self.title or f"doc#{self.document_id}"]
        if self.section_path:
            parts.append(self.section_path)
        if self.page_number is not None:
            parts.append(f"p. {self.page_number}")
        return " — ".join(parts)


class HybridRetriever:
    """Acces aux trois modes de recherche.

    Le mode est un parametre plutot qu'une sous-classe : l'experience E3
    compare les trois modes toutes choses egales par ailleurs, il faut
    donc pouvoir basculer sans reconstruire l'objet.
    """

    def __init__(self, conn, embedder, run_id: int) -> None:
        self.conn = conn
        self.embedder = embedder
        self.run_id = run_id

    def search(
        self,
        query: str,
        mode: SearchMode = SearchMode.HYBRID,
        k: int = 10,
        pool: int = 50,
        rrf_k: int = 60,
        doc_type: str | None = None,
        min_date: datetime | None = None,
    ) -> list[RetrievedChunk]:
        """Recupere les k chunks les plus pertinents."""
        # TODO: implementer
        #
        # 1. Encoder la question si le mode requiert la branche dense.
        #    Attention : certains modeles (e5, bge) attendent un prefixe
        #    different pour les requetes et les documents. Ne pas
        #    l'appliquer degrade nettement le rappel.
        #
        # 2. Appeler la fonction SQL correspondante :
        #       HYBRID  -> hybrid_search(...)
        #       DENSE   -> dense_search(...)
        #       LEXICAL -> lexical_search(...)
        #
        # 3. Mapper les lignes vers RetrievedChunk.
        raise NotImplementedError

    def explain(self, query: str, mode: SearchMode = SearchMode.HYBRID) -> str:
        """Retourne le plan d'execution de la requete.

        Utilise pour l'experience E2 : verifier que l'index vectoriel est
        bien emprunte, et mesurer l'effet des filtres de metadonnees sur
        le plan choisi.
        """
        # TODO: prefixer la requete par EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT)
        raise NotImplementedError
