"""Additive identity migration, independent of the existing learner relations."""
SCHEMA = """
CREATE TABLE IF NOT EXISTS identity_migrations (version INTEGER PRIMARY KEY);
CREATE TABLE IF NOT EXISTS external_identities (
 issuer TEXT NOT NULL, subject TEXT NOT NULL,
 student_id TEXT UNIQUE REFERENCES students(id),
 status TEXT NOT NULL CHECK(status IN ('active','disabled','deleting','deleted')),
 role TEXT NOT NULL DEFAULT 'student' CHECK(role IN ('student','teacher','admin')),
 created_at BIGINT NOT NULL, updated_at BIGINT NOT NULL,
 PRIMARY KEY (issuer, subject)
);
CREATE TABLE IF NOT EXISTS identity_sessions (
 digest TEXT PRIMARY KEY, student_id TEXT NOT NULL REFERENCES students(id),
 credentials TEXT NOT NULL, provider_expires BIGINT NOT NULL,
 expires_at BIGINT NOT NULL, authenticated_at BIGINT NOT NULL,
 google_reauthenticated BIGINT,
 purpose TEXT NOT NULL CHECK(purpose IN ('app','recovery'))
);
CREATE INDEX IF NOT EXISTS identity_sessions_owner ON identity_sessions(student_id);
CREATE TABLE IF NOT EXISTS learning_preferences (
 student_id TEXT PRIMARY KEY REFERENCES students(id),
 language TEXT NOT NULL CHECK(language IN ('en','hi','hinglish')),
 mode TEXT NOT NULL CHECK(mode IN ('chat','voice','video')),
 curriculum TEXT CHECK(curriculum IS NULL OR curriculum='class10-math'),
 step INTEGER NOT NULL CHECK(step BETWEEN 1 AND 5),
 complete INTEGER NOT NULL CHECK(complete IN (0,1)),
 policy_version TEXT, consent_at BIGINT, updated_at BIGINT NOT NULL
);
INSERT OR IGNORE INTO identity_migrations VALUES (1);
"""


def migrate(connection):
    connection.executescript(SCHEMA)
