CREATE TABLE IF NOT EXISTS voice_recordings (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id),
    media_type VARCHAR(80) NOT NULL,
    content BYTEA NOT NULL,
    transcript TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_voice_recordings_user_id ON voice_recordings(user_id);
