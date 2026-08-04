"""Stratégies de découpage de documents.

Les trois stratégies implémentées ici constituent la variable étudiée
par l'expérience E1. Elles partagent une interface commune afin d'être
interchangeables dans le pipeline d'ingestion.

Le découpage est l'une des décisions les plus structurantes d'un système
RAG : un chunk trop court perd son contexte, un chunk trop long dilue le
signal dans l'embedding.
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class Chunk:
    """Fragment de document, avec sa provenance."""

    content: str
    chunk_index: int
    page_number: int | None = None
    section_path: str | None = None
    metadata: dict = field(default_factory=dict)

    @property
    def token_count(self) -> int:
        """Approximation. À remplacer par le tokenizer réel du modèle
        d'embedding si la précision devient nécessaire."""
        return len(self.content) // 4


class ChunkingStrategy(ABC):
    """Interface commune aux stratégies de découpage."""

    name: str

    @abstractmethod
    def split(self, text: str, **kwargs) -> list[Chunk]:
        """Découpe un texte en chunks."""
        ...


class FixedSizeChunking(ChunkingStrategy):
    """Découpage en fenêtres de taille fixe avec recouvrement.

    Stratégie de référence (baseline). Simple et prévisible, mais coupe
    au milieu des phrases et des idées.
    """

    name = "fixed"

    def __init__(self, chunk_size: int = 512, overlap: int = 64) -> None:
        if overlap >= chunk_size:
            raise ValueError("overlap doit être strictement inférieur à chunk_size")
        self.chunk_size = chunk_size
        self.overlap = overlap

    def split(self, text: str, **kwargs) -> list[Chunk]:
        # TODO: implémenter
        # Fenêtre glissante de chunk_size caractères, pas de
        # (chunk_size - overlap). Attention au dernier chunk, qui peut
        # être très court : décider s'il est conservé ou fusionné.
        raise NotImplementedError


class RecursiveChunking(ChunkingStrategy):
    """Découpage récursif respectant la structure du document.

    Tente de couper sur les séparateurs les plus significatifs d'abord
    (titres, paragraphes), puis descend vers des séparateurs plus fins
    (phrases, mots) uniquement si le fragment reste trop long.
    """

    name = "recursive"

    DEFAULT_SEPARATORS = ["\n## ", "\n### ", "\n\n", "\n", ". ", " "]

    def __init__(
        self,
        chunk_size: int = 512,
        overlap: int = 64,
        separators: list[str] | None = None,
    ) -> None:
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.separators = separators or self.DEFAULT_SEPARATORS

    def split(self, text: str, **kwargs) -> list[Chunk]:
        # TODO: implémenter
        # Algorithme récursif :
        #   1. Essayer de couper sur separators[0]
        #   2. Pour chaque fragment encore trop long, rappeler la
        #      fonction avec separators[1:]
        #   3. Recoller les fragments trop courts entre eux
        # Conserver le chemin de section (ex. "2.1 > Architecture") en
        # suivant les titres rencontrés : c'est ce qui alimente
        # Chunk.section_path, utilisé ensuite dans les citations.
        raise NotImplementedError


class SemanticChunking(ChunkingStrategy):
    """Découpage sur les ruptures de sens.

    Calcule l'embedding de chaque phrase, puis coupe là où la similarité
    entre phrases consécutives chute sous un seuil. Nettement plus coûteux
    à l'ingestion — l'expérience E1 doit précisément établir si ce coût
    est justifié par un gain de qualité.
    """

    name = "semantic"

    def __init__(
        self,
        embedder,
        percentile_threshold: float = 95.0,
        min_chunk_chars: int = 200,
        max_chunk_chars: int = 2000,
    ) -> None:
        self.embedder = embedder
        self.percentile_threshold = percentile_threshold
        self.min_chunk_chars = min_chunk_chars
        self.max_chunk_chars = max_chunk_chars

    def split(self, text: str, **kwargs) -> list[Chunk]:
        # TODO: implémenter
        #   1. Segmenter en phrases (voir _split_sentences)
        #   2. Embedder chaque phrase
        #   3. Calculer la distance cosinus entre phrases consécutives
        #   4. Couper aux distances dépassant le percentile choisi
        #   5. Faire respecter min_chunk_chars et max_chunk_chars
        #
        # Le seuil est exprimé en percentile plutôt qu'en valeur absolue
        # car la distribution des distances varie fortement d'un corpus
        # à l'autre.
        raise NotImplementedError

    @staticmethod
    def _split_sentences(text: str) -> list[str]:
        """Segmentation en phrases.

        Heuristique volontairement simple. Si le corpus contient beaucoup
        d'abréviations ou de nombres décimaux, remplacer par un
        segmenteur linguistique (spaCy, NLTK).
        """
        parts = re.split(r"(?<=[.!?])\s+", text)
        return [p.strip() for p in parts if p.strip()]


STRATEGIES: dict[str, type[ChunkingStrategy]] = {
    "fixed": FixedSizeChunking,
    "recursive": RecursiveChunking,
    "semantic": SemanticChunking,
}


def get_strategy(name: str, **kwargs) -> ChunkingStrategy:
    """Fabrique une stratégie à partir de son nom."""
    if name not in STRATEGIES:
        raise ValueError(
            f"Stratégie inconnue : {name!r}. Choix possibles : {sorted(STRATEGIES)}"
        )
    return STRATEGIES[name](**kwargs)
