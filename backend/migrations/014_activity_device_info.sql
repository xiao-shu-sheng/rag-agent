BEGIN;
ALTER TABLE activity_events ADD COLUMN os varchar(20);
ALTER TABLE activity_events ADD COLUMN device varchar(20);
COMMIT;
