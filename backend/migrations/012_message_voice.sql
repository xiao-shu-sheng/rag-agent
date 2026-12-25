ALTER TABLE chat_messages ADD COLUMN IF NOT EXISTS voice_recording_id UUID REFERENCES voice_recordings(id);
