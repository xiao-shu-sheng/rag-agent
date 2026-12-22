BEGIN;
CREATE TABLE activity_events (
    id uuid PRIMARY KEY,
    user_id uuid NOT NULL REFERENCES users(id),
    page varchar(100) NOT NULL,
    action varchar(40) NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_activity_events_user_id ON activity_events(user_id);
COMMIT;
