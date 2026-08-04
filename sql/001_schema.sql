-- =============================================================
-- RAG-Eval — Schéma principal
-- =============================================================
-- Objectif : stocker le corpus découpé en chunks, avec pour chacun
-- son embedding dense ET sa représentation lexicale, afin de pouvoir
-- exécuter les deux modes de recherche sur la même table.
--
-- La provenance (document, page, position) est conservée à ce niveau :
-- sans elle, il est impossible de produire des citations vérifiables.
-- =============================================================

CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- -------------------------------------------------------------
-- Documents sources
-- -------------------------------------------------------------
CREATE TABLE IF NOT EXISTS documents (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_path     TEXT        NOT NULL UNIQUE,
    title           TEXT,
    doc_type        TEXT        NOT NULL,          -- pdf | markdown | html
    lang            TEXT        NOT NULL DEFAULT 'fr',
    metadata        JSONB       NOT NULL DEFAULT '{}'::jsonb,
    content_hash    TEXT        NOT NULL,          -- détection des doublons
    ingested_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

COMMENT ON COLUMN documents.content_hash IS
    'SHA-256 du contenu brut — évite de réingérer un document inchangé.';

-- -------------------------------------------------------------
-- Chunks
-- -------------------------------------------------------------
-- chunking_run_id permet de faire coexister plusieurs stratégies de
-- découpage sur le même corpus, condition nécessaire pour l'expérience E1.
-- -------------------------------------------------------------
CREATE TABLE IF NOT EXISTS chunking_runs (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    strategy        TEXT        NOT NULL,          -- fixed | recursive | semantic
    chunk_size      INT,
    overlap         INT,
    embedder_name   TEXT        NOT NULL,
    embedding_dim   INT         NOT NULL,
    params          JSONB       NOT NULL DEFAULT '{}'::jsonb,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT chunking_runs_strategy_chk
        CHECK (strategy IN ('fixed', 'recursive', 'semantic'))
);

CREATE TABLE IF NOT EXISTS chunks (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    document_id     BIGINT      NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    run_id          BIGINT      NOT NULL REFERENCES chunking_runs(id) ON DELETE CASCADE,

    -- Provenance : indispensable pour les citations
    chunk_index     INT         NOT NULL,          -- position dans le document
    page_number     INT,
    section_path    TEXT,                          -- ex. "2.1 > Architecture"

    content         TEXT        NOT NULL,
    token_count     INT         NOT NULL,

    -- Représentation dense
    embedding       VECTOR(768),

    -- Représentation lexicale, maintenue automatiquement
    content_tsv     TSVECTOR
        GENERATED ALWAYS AS (to_tsvector('french', content)) STORED,

    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT chunks_unique_position UNIQUE (run_id, document_id, chunk_index)
);

COMMENT ON COLUMN chunks.content_tsv IS
    'Colonne générée : évite toute désynchronisation entre le texte et son index lexical.';

-- -------------------------------------------------------------
-- Jeu de test annoté
-- -------------------------------------------------------------
CREATE TABLE IF NOT EXISTS test_questions (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    question        TEXT        NOT NULL,
    category        TEXT        NOT NULL,          -- factual | multi_hop | unanswerable
    reference_answer TEXT,                         -- NULL si unanswerable
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT test_questions_category_chk
        CHECK (category IN ('factual', 'multi_hop', 'unanswerable')),

    -- Une question sans réponse ne doit pas avoir de réponse de référence
    CONSTRAINT test_questions_unanswerable_chk
        CHECK (
            (category = 'unanswerable' AND reference_answer IS NULL)
            OR (category <> 'unanswerable' AND reference_answer IS NOT NULL)
        )
);

-- Chunks attendus pour chaque question (vérité terrain de la récupération)
CREATE TABLE IF NOT EXISTS relevant_chunks (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    question_id     BIGINT      NOT NULL REFERENCES test_questions(id) ON DELETE CASCADE,
    document_id     BIGINT      NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    page_number     INT,                            -- NULL = document sans pagination
    relevance       SMALLINT    NOT NULL DEFAULT 1, -- gradué pour le nDCG

    -- NULLS NOT DISTINCT (PG 15+) : deux annotations sans numéro de page
    -- sur le même document sont considérées comme un doublon. Une clé
    -- primaire composite ne conviendrait pas ici, car elle imposerait
    -- page_number NOT NULL.
    CONSTRAINT relevant_chunks_unique
        UNIQUE NULLS NOT DISTINCT (question_id, document_id, page_number),

    CONSTRAINT relevant_chunks_relevance_chk CHECK (relevance BETWEEN 0 AND 3)
);

COMMENT ON TABLE relevant_chunks IS
    'La vérité terrain porte sur le document et la page, pas sur le chunk : '
    'les identifiants de chunks changent à chaque stratégie de découpage.';

-- -------------------------------------------------------------
-- Traçabilité des expérimentations
-- -------------------------------------------------------------
CREATE TABLE IF NOT EXISTS experiment_runs (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    experiment_id   TEXT        NOT NULL,          -- E1 .. E6
    config          JSONB       NOT NULL,
    started_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at     TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS query_results (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id          BIGINT      NOT NULL REFERENCES experiment_runs(id) ON DELETE CASCADE,
    question_id     BIGINT      NOT NULL REFERENCES test_questions(id) ON DELETE CASCADE,

    retrieved       JSONB       NOT NULL,          -- chunks + rangs + scores
    answer          TEXT,
    refused         BOOLEAN     NOT NULL DEFAULT FALSE,

    latency_ms      INT,
    prompt_tokens   INT,
    completion_tokens INT,

    metrics         JSONB       NOT NULL DEFAULT '{}'::jsonb,

    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
