BEGIN;
ALTER TABLE chat_messages ADD COLUMN sources jsonb;
COMMIT;
