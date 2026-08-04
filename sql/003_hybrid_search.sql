-- =============================================================
-- RAG-Eval — Recherche hybride par Reciprocal Rank Fusion
-- =============================================================
-- La fusion est réalisée en SQL plutôt qu'en Python pour deux raisons :
--   1. Éviter de rapatrier deux listes de candidats côté application.
--   2. Permettre au planificateur de combiner les filtres de métadonnées
--      avec la recherche, plutôt que de filtrer après coup.
--
-- RRF : score(d) = Σ  1 / (k + rang_i(d))
-- Le RRF fusionne des classements dont les scores ne sont pas
-- commensurables (distance cosinus vs ts_rank_cd) sans normalisation.
-- =============================================================

-- -------------------------------------------------------------
-- Recherche hybride
-- -------------------------------------------------------------
-- p_rrf_k : constante d'amortissement. Plus elle est élevée, moins
--           l'écart entre les premiers rangs est marqué. 60 est la
--           valeur de la publication d'origine (Cormack et al., 2009).
-- p_pool  : nombre de candidats retenus par branche avant fusion.
--           Doit rester nettement supérieur à p_limit.
-- -------------------------------------------------------------
CREATE OR REPLACE FUNCTION hybrid_search(
    p_query_embedding   VECTOR(768),
    p_query_text        TEXT,
    p_run_id            BIGINT,
    p_limit             INT     DEFAULT 10,
    p_pool              INT     DEFAULT 50,
    p_rrf_k             INT     DEFAULT 60,
    p_doc_type          TEXT    DEFAULT NULL,
    p_min_date          TIMESTAMPTZ DEFAULT NULL
)
RETURNS TABLE (
    chunk_id        BIGINT,
    document_id     BIGINT,
    title           TEXT,
    page_number     INT,
    section_path    TEXT,
    content         TEXT,
    rrf_score       DOUBLE PRECISION,
    dense_rank_pos  INT,
    lexical_rank_pos INT
)
LANGUAGE sql STABLE
AS $$
    WITH
    -- Candidats filtrés en amont des deux branches, pour que les
    -- prédicats de métadonnées soient poussés dans le plan d'exécution.
    filtered AS (
        SELECT c.id, c.document_id, c.page_number, c.section_path,
               c.content, c.embedding, c.content_tsv, d.title
        FROM chunks c
        JOIN documents d ON d.id = c.document_id
        WHERE c.run_id = p_run_id
          AND (p_doc_type IS NULL OR d.doc_type = p_doc_type)
          AND (p_min_date IS NULL OR d.ingested_at >= p_min_date)
    ),

    -- Branche dense : distance cosinus via pgvector
    dense AS (
        SELECT id,
               ROW_NUMBER() OVER (ORDER BY embedding <=> p_query_embedding) AS pos
        FROM filtered
        WHERE embedding IS NOT NULL
        ORDER BY embedding <=> p_query_embedding
        LIMIT p_pool
    ),

    -- Branche lexicale : full-text search natif
    lexical AS (
        SELECT id,
               ROW_NUMBER() OVER (
                   ORDER BY ts_rank_cd(content_tsv, query) DESC
               ) AS pos
        FROM filtered, websearch_to_tsquery('french', p_query_text) AS query
        WHERE content_tsv @@ query
        ORDER BY ts_rank_cd(content_tsv, query) DESC
        LIMIT p_pool
    ),

    -- Fusion : FULL OUTER JOIN car un chunk peut n'apparaître
    -- que dans une seule des deux branches.
    fused AS (
        SELECT
            COALESCE(dense.id, lexical.id) AS id,
            COALESCE(1.0 / (p_rrf_k + dense.pos),   0.0)
          + COALESCE(1.0 / (p_rrf_k + lexical.pos), 0.0) AS score,
            dense.pos   AS dense_pos,
            lexical.pos AS lexical_pos
        FROM dense
        FULL OUTER JOIN lexical ON dense.id = lexical.id
    )

    SELECT
        f.id,
        fl.document_id,
        fl.title,
        fl.page_number,
        fl.section_path,
        fl.content,
        f.score,
        f.dense_pos::INT,
        f.lexical_pos::INT
    FROM fused f
    JOIN filtered fl ON fl.id = f.id
    ORDER BY f.score DESC
    LIMIT p_limit;
$$;

COMMENT ON FUNCTION hybrid_search IS
    'Recherche hybride dense + lexicale fusionnée par RRF. '
    'Les branches dense et lexicale sont isolables en appelant '
    'dense_search() ou lexical_search() pour l''expérience E3.';


-- -------------------------------------------------------------
-- Branches isolées — nécessaires pour l'expérience E3
-- -------------------------------------------------------------
CREATE OR REPLACE FUNCTION dense_search(
    p_query_embedding   VECTOR(768),
    p_run_id            BIGINT,
    p_limit             INT DEFAULT 10
)
RETURNS TABLE (
    chunk_id    BIGINT,
    document_id BIGINT,
    content     TEXT,
    distance    DOUBLE PRECISION
)
LANGUAGE sql STABLE
AS $$
    SELECT c.id, c.document_id, c.content,
           (c.embedding <=> p_query_embedding)::DOUBLE PRECISION
    FROM chunks c
    WHERE c.run_id = p_run_id
      AND c.embedding IS NOT NULL
    ORDER BY c.embedding <=> p_query_embedding
    LIMIT p_limit;
$$;


CREATE OR REPLACE FUNCTION lexical_search(
    p_query_text    TEXT,
    p_run_id        BIGINT,
    p_limit         INT DEFAULT 10
)
RETURNS TABLE (
    chunk_id    BIGINT,
    document_id BIGINT,
    content     TEXT,
    rank        REAL
)
LANGUAGE sql STABLE
AS $$
    SELECT c.id, c.document_id, c.content,
           ts_rank_cd(c.content_tsv, query)
    FROM chunks c, websearch_to_tsquery('french', p_query_text) AS query
    WHERE c.run_id = p_run_id
      AND c.content_tsv @@ query
    ORDER BY ts_rank_cd(c.content_tsv, query) DESC
    LIMIT p_limit;
$$;
