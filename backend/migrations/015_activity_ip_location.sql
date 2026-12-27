BEGIN;
ALTER TABLE activity_events ADD COLUMN client_ip varchar(45);
ALTER TABLE activity_events ADD COLUMN latitude double precision;
ALTER TABLE activity_events ADD COLUMN longitude double precision;
COMMIT;