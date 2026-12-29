-- 004: a random id for this database, part of every cache key and ETag, so a
-- recreated database (whose data version starts again at 1) never matches old caches.
INSERT OR IGNORE INTO app_state (key, value) VALUES ('db_id', lower(hex(randomblob(8))));
