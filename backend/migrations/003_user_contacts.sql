-- Apply once after 001_initial.sql. Adds unique email and phone for registration.
BEGIN;
ALTER TABLE users ALTER COLUMN username TYPE varchar(254);
ALTER TABLE users ADD COLUMN email varchar(254);
ALTER TABLE users ADD COLUMN phone varchar(20);
WITH numbered AS (
    SELECT id,
           row_number() OVER (ORDER BY created_at, id) AS seq
    FROM users
    WHERE email IS NULL OR phone IS NULL
)
UPDATE users
SET email = CASE
        WHEN position('@' in users.username) > 0 THEN lower(users.username)
        ELSE lower(users.username) || '@migrated.local'
    END,
    phone = '13' || lpad(numbered.seq::text, 9, '0')
FROM numbered
WHERE users.id = numbered.id;
ALTER TABLE users ALTER COLUMN email SET NOT NULL;
ALTER TABLE users ALTER COLUMN phone SET NOT NULL;
CREATE UNIQUE INDEX ux_users_email ON users (email);
CREATE UNIQUE INDEX ux_users_phone ON users (phone);
COMMIT;
