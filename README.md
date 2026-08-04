# RAG-Eval — Banc d'essai pour systèmes RAG sur PostgreSQL

> Un système de Retrieval-Augmented Generation construit sur PostgreSQL + pgvector, conçu pour **mesurer** l'impact des choix de récupération sur la qualité des réponses générées.

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![PostgreSQL 16](https://img.shields.io/badge/postgresql-16-336791.svg)](https://www.postgresql.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## Pourquoi ce projet

La plupart des implémentations RAG s'arrêtent à « ça répond ». Celle-ci part d'un constat différent : **la qualité d'un système RAG dépend davantage de son étage de récupération que du modèle de génération**, et cette affirmation se vérifie expérimentalement.

Ce dépôt fournit donc deux choses :

1. Une chaîne RAG complète et fonctionnelle.
2. Un **protocole d'évaluation reproductible** permettant de comparer les variantes de récupération sur des métriques objectives.

La particularité de l'implémentation : la recherche hybride (dense + lexicale, fusionnées par Reciprocal Rank Fusion) est réalisée **entièrement en SQL**, dans PostgreSQL, sans base vectorielle dédiée. Une part importante de l'ingénierie RAG relève de l'optimisation de requêtes plutôt que du prompt engineering, et ce projet le rend explicite.

---

## Architecture

```
Documents ──► Ingestion ──────────► PostgreSQL 16 + pgvector
                │                        │
          chunking (3 stratégies)   ┌────┴────┐
          embeddings                │ vector  │ HNSW / IVFFlat
                                    │ tsvector│ GIN
                                    └────┬────┘
                                         │
Question ──► Recherche hybride (RRF en SQL) ──► Reranking ──► Contexte
                                         │
                                         ▼
                              LLM ──► Réponse + citations
                                         │
                                         ▼
                              Pipeline d'évaluation
```

### Stack

| Composant | Technologie |
|---|---|
| Stockage & recherche | PostgreSQL 16, pgvector, full-text search natif |
| Backend | Python 3.11, FastAPI |
| Embeddings | `sentence-transformers` (multilingue) ou API |
| Génération | API LLM ou modèle local via Ollama |
| Orchestration | LangChain / LangGraph |
| Infra | Docker Compose |

---

## Démarrage rapide

### Prérequis

- Docker et Docker Compose
- Python 3.11+ (pour l'exécution hors conteneur)
- Une clé d'API LLM, ou Ollama installé localement

### Installation

```bash
git clone https://github.com/karimht/rag-eval.git
cd rag-eval

cp .env.example .env
# Renseigner les variables dans .env

docker compose up -d
```

Les migrations SQL du dossier `sql/` sont appliquées automatiquement au premier démarrage du conteneur PostgreSQL.

### Ingestion d'un corpus

Déposez vos documents dans `data/corpus/`, puis :

```bash
python scripts/ingest.py --strategy recursive --chunk-size 512 --overlap 64
```

Stratégies disponibles : `fixed`, `recursive`, `semantic`.

### Interroger le système

```bash
uvicorn rag_eval.api.main:app --reload
```

```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "Votre question ?", "mode": "hybrid", "k": 5}'
```

Modes disponibles : `dense`, `lexical`, `hybrid`.

### Lancer la campagne d'évaluation

```bash
python scripts/run_experiments.py --config configs/experiments.yaml
```

Les résultats sont écrits dans `results/` au format CSV et JSON.

---

## Le cœur technique : la recherche hybride en SQL

La fusion RRF est implémentée directement en PostgreSQL avec des CTE et des fonctions de fenêtrage — voir [`sql/003_hybrid_search.sql`](sql/003_hybrid_search.sql).

Principe : deux classements indépendants sont produits (similarité vectorielle et pertinence lexicale `ts_rank_cd`), puis fusionnés par la formule

```
score_RRF(d) = Σ  1 / (k + rang_i(d))
```

où `k` est une constante d'amortissement (60 par défaut). L'intérêt du RRF est qu'il fusionne des classements dont les scores ne sont pas commensurables, sans nécessiter de normalisation.

Les métadonnées de provenance (document source, page, position) sont conservées à chaque étape, ce qui permet de produire des citations vérifiables dans la réponse finale.

---

## Protocole d'évaluation

### Jeu de test

`data/testset/questions.jsonl` contient les questions annotées, réparties en trois catégories :

| Catégorie | Objectif |
|---|---|
| `factual` | Réponse unique, présente dans un seul document |
| `multi_hop` | Nécessite de croiser plusieurs documents |
| `unanswerable` | Absente du corpus — teste le refus du système |

La troisième catégorie est essentielle : un système qui répond toujours n'est pas un bon système.

### Métriques

**Récupération** — Recall@k, Precision@k, MRR, nDCG

**Génération**
- *Faithfulness* — la réponse est-elle intégralement soutenue par le contexte ?
- *Answer relevance* — répond-elle réellement à la question posée ?
- *Context precision* — quelle proportion du contexte récupéré est utile ?
- *Taux de refus correct* sur les questions sans réponse

**Opérationnelles** — latence P50/P95, coût par requête, tokens consommés

L'évaluation combine LLM-as-a-judge et validation humaine sur un échantillon, avec mesure de l'accord entre les deux. Le juge automatique étant lui-même faillible, cet accord est reporté explicitement dans les résultats.

---

## Expérimentations

| ID | Variable étudiée | Configurations |
|---|---|---|
| E1 | Stratégie de chunking | fixe / récursif / sémantique |
| E2 | Index vectoriel | HNSW / IVFFlat / scan séquentiel |
| E3 | Mode de recherche | dense / lexical / hybride RRF |
| E4 | Reranking | avec / sans cross-encoder |
| E5 | Taille du contexte | k = 3, 5, 10, 20 |
| E6 | Modèle de génération | petit / grand |

Le détail du protocole et les résultats figurent dans [`docs/EXPERIMENTS.md`](docs/EXPERIMENTS.md).

---

## Structure du dépôt

```
.
├── sql/                    Schéma, index, requêtes de recherche
├── src/rag_eval/
│   ├── ingestion/          Parsing, chunking, embeddings
│   ├── retrieval/          Recherche dense, lexicale, hybride, reranking
│   ├── generation/         Prompts et génération ancrée
│   ├── evaluation/         Métriques et exécution des campagnes
│   └── api/                API FastAPI
├── scripts/                Points d'entrée en ligne de commande
├── data/
│   ├── corpus/             Documents sources
│   └── testset/            Questions annotées
├── tests/                  Tests unitaires
└── docs/                   Protocole et résultats
```

---

## Choix du corpus

Le corpus conditionne l'interprétabilité des résultats. Critères retenus : volume suffisant (500+ pages), cohérence thématique, et possibilité de formuler des questions non triviales.

Un corpus trop petit rend le RAG inutile ; un corpus trop hétérogène rend la récupération ininterprétable.

---

## Limites connues

- Le LLM-as-a-judge introduit un biais que la validation humaine ne corrige que partiellement.
- Les résultats sont dépendants du corpus : ils indiquent des tendances, non des vérités générales.
- La recherche sémantique par chunking dépend fortement de la qualité du modèle d'embedding sur le domaine visé.

---

## Pistes d'extension

- Décomposition des questions complexes en sous-requêtes via un agent LangGraph
- GraphRAG : graphe d'entités pour le raisonnement multi-sauts
- Fine-tuning de l'embedder sur le domaine, avec mesure du gain
- Détection d'hallucination par vérification d'ancrage phrase par phrase

---

## Licence

MIT — voir [LICENSE](LICENSE).
