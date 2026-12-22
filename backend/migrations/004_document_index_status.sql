BEGIN;
ALTER TABLE documents ADD COLUMN index_status varchar(20) NOT NULL DEFAULT 'pending';
ALTER TABLE documents ADD COLUMN chunk_count integer NOT NULL DEFAULT 0;
COMMIT;
