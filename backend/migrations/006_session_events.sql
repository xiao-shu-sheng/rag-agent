BEGIN;
ALTER TABLE chat_sessions ADD COLUMN deleted_at timestamptz;
CREATE TABLE session_events (
    id uuid PRIMARY KEY,
    user_id uuid NOT NULL REFERENCES users(id),
    session_id uuid NOT NULL,
    title varchar(200) NOT NULL,
    action varchar(20) NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_session_events_user_id ON session_events(user_id);
INSERT INTO session_events (id, user_id, session_id, title, action, created_at)
SELECT gen_random_uuid(), user_id, id, title, 'create', created_at FROM chat_sessions;
COMMIT;
