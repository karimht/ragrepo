-- =============================================================
-- RAG-Eval — Index
-- =============================================================
-- Les index vectoriels sont l'objet de l'expérience E2 : ils sont
-- donc créés séparément du schéma, pour pouvoir être supprimés et
-- recréés avec d'autres paramètres sans reconstruire la base.
-- =============================================================

-- -------------------------------------------------------------
-- Index lexical (GIN sur la colonne générée)
-- -------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_chunks_tsv
    ON chunks USING GIN (content_tsv);

-- -------------------------------------------------------------
-- Index vectoriel — HNSW
-- -------------------------------------------------------------
-- m                : nombre de liens par noeud. Plus élevé = meilleur
--                    rappel, index plus volumineux.
-- ef_construction  : largeur de la file lors de la construction.
--                    Plus élevé = meilleure qualité, build plus lent.
--
-- IMPORTANT : construire l'index APRES l'insertion des embeddings.
-- Construire avant rend l'ingestion beaucoup plus lente.
-- -------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_chunks_embedding_hnsw
    ON chunks USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);

-- Paramètre de recherche, à régler par session :
--   SET hnsw.ef_search = 40;

-- -------------------------------------------------------------
-- Index vectoriel — IVFFlat (variante comparée en E2)
-- -------------------------------------------------------------
-- lists : règle empirique = nb_lignes / 1000 jusqu'à 1M de lignes.
-- A ne pas activer en meme temps que HNSW : le planificateur n'en
-- utiliserait qu'un seul, et la comparaison serait faussee.
-- -------------------------------------------------------------
-- CREATE INDEX idx_chunks_embedding_ivfflat
--     ON chunks USING ivfflat (embedding vector_cosine_ops)
--     WITH (lists = 100);
--
--   SET ivfflat.probes = 10;

-- -------------------------------------------------------------
-- Index de support
-- -------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_chunks_run_doc
    ON chunks (run_id, document_id);

CREATE INDEX IF NOT EXISTS idx_documents_type
    ON documents (doc_type);

CREATE INDEX IF NOT EXISTS idx_documents_metadata
    ON documents USING GIN (metadata jsonb_path_ops);

CREATE INDEX IF NOT EXISTS idx_query_results_run
    ON query_results (run_id, question_id);
