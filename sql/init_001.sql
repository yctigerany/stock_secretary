CREATE EXTENSION IF NOT EXISTS vector;

-- 公司基本資料：由 TWSE OpenAPI 上市公司基本資料同步
CREATE TABLE IF NOT EXISTS companies (
    code        TEXT PRIMARY KEY,                    -- 2330
    name        TEXT NOT NULL,                       -- 台灣積體電路製造股份有限公司
    short_name  TEXT NOT NULL,                       -- 台積電
    market      TEXT,                                -- 上市 / 上櫃
    industry    TEXT,                                -- 產業別代碼
    website     TEXT,
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 文件：一份年報一筆（之後可放永續報告書、法說會簡報，用 doc_type 區分）
CREATE TABLE IF NOT EXISTS documents (
    id           BIGSERIAL   PRIMARY KEY,
    company_code TEXT        NOT NULL REFERENCES companies(code),
    doc_type     TEXT        NOT NULL DEFAULT 'annual_report',
    fiscal_year  INT         NOT NULL,               -- 年報所屬會計年度（西元），2025 年度年報 = 2025
    file_name    TEXT        NOT NULL,
    file_hash    TEXT        NOT NULL,               -- PDF 的 SHA-256，換新版檔案時重新收錄
    page_count   INT         NOT NULL,
    ingested_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (company_code, doc_type, fiscal_year)
);

-- 切片：每段帶章節與頁碼，回答時可以標出「第幾頁」
CREATE TABLE IF NOT EXISTS document_chunks (
    id              BIGSERIAL    PRIMARY KEY,
    document_id     BIGINT       NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index     INT          NOT NULL,
    section         TEXT,                            -- 伍、營運概況
    page_start      INT          NOT NULL,
    page_end        INT          NOT NULL,
    content         TEXT         NOT NULL,
    embedding       vector(1024) NOT NULL,           -- bge-m3 為 1024 維；換模型要改這裡並重建
    embedding_model TEXT         NOT NULL,
    UNIQUE (document_id, chunk_index)
);
CREATE INDEX IF NOT EXISTS idx_doc_chunks_embedding
    ON document_chunks USING hnsw (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS idx_doc_chunks_document ON document_chunks (document_id);

-- 問答紀錄
CREATE TABLE IF NOT EXISTS qa_logs (
    id          BIGSERIAL   PRIMARY KEY,
    question    TEXT        NOT NULL,
    answer      TEXT,
    chunk_ids   BIGINT[]    NOT NULL DEFAULT '{}',
    llm_model   TEXT,
    latency_ms  INT,
    feedback    SMALLINT,                            -- 1 有幫助 / -1 沒幫助
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_qa_logs_created_at ON qa_logs (created_at DESC);