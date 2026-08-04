"""Métriques d'évaluation de l'étage de récupération.

Ces métriques comparent les chunks récupérés à la vérité terrain annotée
dans `relevant_chunks`. Elles sont indépendantes du modèle de génération,
ce qui permet d'isoler la contribution de la récupération.

Convention : la vérité terrain porte sur le couple (document, page) et non
sur l'identifiant de chunk, car ce dernier change à chaque stratégie de
découpage. Comparer des identifiants de chunks entre deux runs n'aurait
aucun sens.
"""

from __future__ import annotations

import math

# Un passage est identifié par (document_id, page_number)
Passage = tuple[int, int | None]


def recall_at_k(retrieved: list[Passage], relevant: set[Passage], k: int) -> float:
    """Proportion des passages pertinents retrouvés dans le top-k.

    C'est la métrique la plus importante pour un RAG : un passage non
    récupéré est définitivement perdu, aucun modèle de génération ne
    peut le compenser.
    """
    if not relevant:
        return float("nan")  # indéfini pour les questions sans réponse
    hits = len(set(retrieved[:k]) & relevant)
    return hits / len(relevant)


def precision_at_k(retrieved: list[Passage], relevant: set[Passage], k: int) -> float:
    """Proportion du top-k qui est effectivement pertinente.

    Compte moins que le rappel dans un contexte RAG, mais une précision
    faible dilue le contexte utile et augmente le coût en tokens.
    """
    if k == 0:
        return 0.0
    hits = len(set(retrieved[:k]) & relevant)
    return hits / k


def reciprocal_rank(retrieved: list[Passage], relevant: set[Passage]) -> float:
    """Inverse du rang du premier passage pertinent.

    Moyennée sur le jeu de test, cette valeur donne le MRR.
    """
    for i, passage in enumerate(retrieved, start=1):
        if passage in relevant:
            return 1.0 / i
    return 0.0


def dcg(gains: list[float]) -> float:
    """Discounted Cumulative Gain."""
    return sum(g / math.log2(i + 1) for i, g in enumerate(gains, start=1))


def ndcg_at_k(
    retrieved: list[Passage],
    relevance_map: dict[Passage, int],
    k: int,
) -> float:
    """nDCG@k, avec pertinence graduée.

    Contrairement au rappel, le nDCG tient compte de l'ordre ET du degré
    de pertinence. Il est donc plus adapté quand l'annotation distingue
    plusieurs niveaux (colonne `relevance`, 0 à 3).
    """
    actual = dcg([float(relevance_map.get(p, 0)) for p in retrieved[:k]])

    ideal_gains = sorted(relevance_map.values(), reverse=True)[:k]
    ideal = dcg([float(g) for g in ideal_gains])

    return actual / ideal if ideal > 0 else 0.0


def evaluate_retrieval(
    retrieved: list[Passage],
    relevance_map: dict[Passage, int],
    k_values: tuple[int, ...] = (1, 3, 5, 10),
) -> dict[str, float]:
    """Calcule l'ensemble des métriques de récupération pour une question."""
    relevant = {p for p, rel in relevance_map.items() if rel > 0}

    results: dict[str, float] = {"reciprocal_rank": reciprocal_rank(retrieved, relevant)}

    for k in k_values:
        results[f"recall@{k}"] = recall_at_k(retrieved, relevant, k)
        results[f"precision@{k}"] = precision_at_k(retrieved, relevant, k)
        results[f"ndcg@{k}"] = ndcg_at_k(retrieved, relevance_map, k)

    return results


def aggregate(per_question: list[dict[str, float]]) -> dict[str, float]:
    """Moyenne les métriques sur le jeu de test.

    Les valeurs NaN (questions sans réponse attendue) sont exclues plutôt
    que traitées comme des zéros : les inclure ferait chuter artificiellement
    le rappel moyen.
    """
    if not per_question:
        return {}

    keys = per_question[0].keys()
    out: dict[str, float] = {}

    for key in keys:
        values = [
            q[key] for q in per_question if key in q and not math.isnan(q[key])
        ]
        out[key] = sum(values) / len(values) if values else float("nan")

    # Le MRR est la moyenne des reciprocal ranks
    if "reciprocal_rank" in out:
        out["mrr"] = out.pop("reciprocal_rank")

    return out
