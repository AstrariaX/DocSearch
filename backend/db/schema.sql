-- 由 backend.db.init 在事务内运行，仅做增量创建，不重置数据。
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS categories (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name varchar(80) NOT NULL UNIQUE CHECK (btrim(name) <> '' AND name = btrim(name))
);
CREATE TABLE IF NOT EXISTS tags (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name varchar(40) NOT NULL UNIQUE CHECK (btrim(name) <> '' AND name = btrim(name))
);
CREATE TABLE IF NOT EXISTS documents (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    filename varchar(255) NOT NULL CHECK (filename ~* '^.+[.](pdf|txt)$' AND filename !~ '[/\\\\]'),
    title varchar(200) NOT NULL CHECK (btrim(title) <> ''),
    category_id bigint REFERENCES categories(id) ON DELETE SET NULL,
    file_bytes bytea NOT NULL CHECK (octet_length(file_bytes) BETWEEN 1 AND 20971520),
    sha256 bytea GENERATED ALWAYS AS (sha256(file_bytes)) STORED UNIQUE,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS document_tags (
    document_id bigint REFERENCES documents(id) ON DELETE CASCADE,
    tag_id bigint REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (document_id, tag_id)
);
CREATE TABLE IF NOT EXISTS document_chunks (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    document_id bigint NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index integer NOT NULL CHECK (chunk_index >= 0),
    page_no integer CHECK (page_no >= 1),
    content text NOT NULL CHECK (btrim(content) <> ''),
    embedding vector(512) NOT NULL CHECK (vector_norm(embedding) > 0),
    UNIQUE (document_id, chunk_index)
);
CREATE TABLE IF NOT EXISTS search_history (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    query varchar(500) NOT NULL CHECK (btrim(query) <> ''),
    mode varchar(8) NOT NULL CHECK (mode IN ('keyword', 'semantic')),
    category_id bigint REFERENCES categories(id) ON DELETE SET NULL,
    result_count integer NOT NULL CHECK (result_count >= 0),
    searched_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS ix_documents_category ON documents(category_id);
CREATE INDEX IF NOT EXISTS ix_documents_time ON documents(created_at DESC);
CREATE INDEX IF NOT EXISTS ix_tag_documents ON document_tags(tag_id, document_id);
CREATE INDEX IF NOT EXISTS ix_history_time ON search_history(searched_at DESC);
CREATE INDEX IF NOT EXISTS ix_history_category ON search_history(category_id);
