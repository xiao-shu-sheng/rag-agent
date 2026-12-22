BEGIN;
ALTER TABLE activity_events ADD COLUMN duration_ms integer;
CREATE TABLE model_usage (
    id uuid PRIMARY KEY,
    user_id uuid NOT NULL REFERENCES users(id),
    input_tokens integer NOT NULL DEFAULT 0,
    output_tokens integer NOT NULL DEFAULT 0,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ix_model_usage_user_id ON model_usage(user_id);
COMMIT;
