BEGIN;
ALTER TABLE activity_events ADD COLUMN browser_fingerprint varchar(64);
COMMIT;
