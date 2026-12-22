BEGIN;
CREATE TABLE documents (
    id uuid PRIMARY KEY,
    source varchar(20) NOT NULL,
    owner_id uuid REFERENCES users(id),
    name varchar(255) NOT NULL,
    source_address text,
    media_type varchar(100) NOT NULL,
    content bytea NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_documents_owner_id ON documents(owner_id);
CREATE TABLE document_reads (
    id uuid PRIMARY KEY,
    user_id uuid NOT NULL REFERENCES users(id),
    document_id uuid NOT NULL REFERENCES documents(id),
    read_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_document_reads_user_id ON document_reads(user_id);
CREATE INDEX ix_document_reads_document_id ON document_reads(document_id);
COMMIT;
