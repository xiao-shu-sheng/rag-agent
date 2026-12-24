BEGIN;

CREATE TABLE user_model_preferences (
    user_id uuid PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    provider varchar(20) NOT NULL,
    model varchar(100) NOT NULL,
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE user_model_credentials (
    user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    provider varchar(20) NOT NULL,
    encrypted_api_key text NOT NULL,
    key_hint varchar(24) NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, provider)
);

ALTER TABLE model_usage ADD COLUMN provider varchar(20) NOT NULL DEFAULT 'deepseek';
ALTER TABLE model_usage ADD COLUMN model varchar(100) NOT NULL DEFAULT 'deepseek-chat';

COMMIT;
