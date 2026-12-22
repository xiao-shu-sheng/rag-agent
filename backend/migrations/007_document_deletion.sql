BEGIN;
ALTER TABLE documents ADD COLUMN deleted_at timestamptz;
COMMIT;
