# Protocole expérimental et résultats

Ce document consigne le protocole, puis les résultats au fur et à mesure de la campagne. Il est le pendant écrit de `configs/experiments.yaml`.

---

## Principes

**Un facteur à la fois.** Chaque expérience fait varier une seule variable, les autres restant à la valeur de référence (`baseline` dans la configuration). Faire varier deux facteurs simultanément rend les résultats ininterprétables.

**Les résultats bruts sont conservés.** Chaque requête est stockée dans `query_results` avec ses chunks récupérés et sa réponse. Les métriques peuvent donc être recalculées sans relancer les appels au LLM — ce qui compte, car une campagne complète représente plusieurs milliers d'appels.

**Le juge automatique est lui-même évalué.** Le LLM-as-a-judge est faillible. Un échantillon de 30 réponses est annoté manuellement, et l'accord entre juge et humain est reporté. Sans cette mesure, les scores de génération n'ont pas de valeur probante.

---

## Corpus

| | |
|---|---|
| Nature | *à compléter* |
| Volume | *à compléter* (nombre de documents, de pages) |
| Langue | *à compléter* |
| Période couverte | *à compléter* |

---

## Jeu de test

| Catégorie | Effectif visé | Effectif réel |
|---|---|---|
| `factual` | 40 | |
| `multi_hop` | 25 | |
| `unanswerable` | 15 | |
| **Total** | **80** | |

**Méthode d'annotation** — pour chaque question, les passages pertinents sont identifiés par lecture du corpus, avec un niveau de pertinence gradué de 0 à 3. L'annotation porte sur le couple (document, page) et non sur l'identifiant de chunk, puisque ce dernier change à chaque stratégie de découpage.

**Biais à signaler** — les questions rédigées après lecture du corpus tendent à en reprendre le vocabulaire, ce qui avantage artificiellement la recherche lexicale. Reformuler une partie des questions avec un vocabulaire différent limite ce biais ; le noter explicitement dans le rapport quoi qu'il arrive.

---

## E1 — Stratégie de découpage

**Hypothèse** — le découpage récursif devrait dominer le découpage fixe en préservant les unités de sens. Le découpage sémantique, nettement plus coûteux à l'ingestion, ne se justifie que s'il apporte un gain net.

| Variante | Recall@5 | nDCG@5 | Faithfulness | Latence ingestion | Nb chunks |
|---|---|---|---|---|---|
| fixed | | | | | |
| recursive | | | | | |
| semantic | | | | | |

**Observations** — *à compléter*

---

## E2 — Index vectoriel

**Hypothèse** — le scan séquentiel donne le rappel de référence (exact). HNSW devrait s'en approcher avec une latence bien moindre ; IVFFlat devrait être plus rapide à construire mais moins précis à rappel équivalent.

| Variante | Recall@10 vs exact | Latence P50 | Latence P95 | Temps de build | Taille index |
|---|---|---|---|---|---|
| Scan séquentiel | 1.000 | | | — | — |
| HNSW (m=16, ef_c=64) | | | | | |
| HNSW (m=32, ef_c=128) | | | | | |
| IVFFlat (lists=100) | | | | | |

**Note méthodologique** — ne jamais laisser coexister HNSW et IVFFlat sur la même colonne : le planificateur n'en emprunterait qu'un, et la comparaison serait faussée. Vérifier le plan avec `EXPLAIN ANALYZE` à chaque variante.

**Observations** — *à compléter*

---

## E3 — Mode de recherche

**Hypothèse** — c'est l'expérience centrale du projet. La recherche dense devrait dominer sur les reformulations et les synonymes, la recherche lexicale sur les termes rares, les acronymes et les identifiants. La fusion hybride devrait dominer les deux, mais le gain reste à quantifier.

| Variante | Recall@5 | MRR | nDCG@5 | Faithfulness | Latence P50 |
|---|---|---|---|---|---|
| dense | | | | | |
| lexical | | | | | |
| hybrid (RRF) | | | | | |

**Analyse par catégorie de question** — ventiler les résultats par `factual` / `multi_hop` / `unanswerable`. C'est là que les écarts entre modes deviennent interprétables : une moyenne globale masque le fait que chaque mode excelle sur un type de question différent.

**Observations** — *à compléter*

---

## E4 — Reranking

**Hypothèse** — le cross-encoder devrait améliorer la précision du contexte au prix d'une latence supplémentaire. Le gain dépend fortement de la qualité de l'étage de récupération : si le rappel initial est déjà élevé, le reranking n'a plus grand-chose à corriger.

| Variante | Precision@5 | Context precision | Faithfulness | Latence P50 |
|---|---|---|---|---|
| sans rerank | | | | |
| avec rerank (pool=50) | | | | |

**Observations** — *à compléter*

---

## E5 — Taille du contexte

**Hypothèse** — augmenter `k` améliore le rappel mais dilue le contexte utile et augmente le coût. Un optimum intermédiaire est attendu, au-delà duquel la qualité stagne ou régresse.

| k | Recall@k | Context precision | Faithfulness | Tokens/requête | Coût relatif |
|---|---|---|---|---|---|
| 3 | | | | | |
| 5 | | | | | |
| 10 | | | | | |
| 20 | | | | | |

**Observations** — *à compléter*

---

## E6 — Modèle de génération

**Hypothèse** — un contexte bien construit devrait réduire l'écart entre petit et grand modèle. Si l'écart reste important, c'est que la récupération ne fournit pas un contexte suffisamment exploitable.

| Variante | Faithfulness | Answer relevance | Refus correct | Latence P50 | Coût relatif |
|---|---|---|---|---|---|
| petit | | | | | |
| grand | | | | | |

**Observations** — *à compléter*

---

## Accord juge automatique / annotation humaine

| Métrique | Corrélation (Spearman) | Accord exact | Échantillon |
|---|---|---|---|
| Faithfulness | | | 30 |
| Answer relevance | | | 30 |

**Cas de désaccord notables** — *à compléter*

---

## Synthèse

*À rédiger en fin de campagne : quelle configuration retenir, à quel coût, et quelles conclusions généralisables — en distinguant ce qui tient au corpus de ce qui tient aux méthodes.*

Les résultats négatifs sont conservés et commentés : établir qu'une technique coûteuse n'apporte rien sur ce corpus est un résultat en soi.
