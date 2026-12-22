-- Apply once after 007_document_deletion.sql. Adds editable user profile fields and private avatars.
BEGIN;
ALTER TABLE users
    ADD COLUMN nickname varchar(50),
    ADD COLUMN hobbies varchar(500),
    ADD COLUMN birth_date date,
    ADD COLUMN bio text,
    ADD COLUMN avatar_content bytea,
    ADD COLUMN avatar_media_type varchar(50);
COMMIT;
