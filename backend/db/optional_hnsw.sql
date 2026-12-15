-- 仅由 A 在评估近似检索召回率后启用。默认使用精确检索。
CREATE INDEX IF NOT EXISTS ix_chunks_cosine ON document_chunks
USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64);
