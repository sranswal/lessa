# User profiles and storage

An additive identity migration runs only when managed identity is explicitly enabled. It creates `identity_migrations`, `external_identities`, `identity_sessions`, and `learning_preferences`. The migration uses the existing SQLite/PostgreSQL adapter and a version marker. No existing production database was changed.

| Record | Purpose |
| --- | --- |
| External identity | Unique issuer and subject map to an immutable internal UUID, with server role, status and UTC epoch timestamps. No email-based linking. |
| Student and profile | Existing student ID and foreign keys for name, academic level, goal, initials and creation time. The legacy unique email slot is filled with a synthetic internal value. The displayed email comes from verified account credentials encrypted on the server. |
| Preferences | Language, mode, optional Class 10 Math curriculum, saved step, completion, current policy version, consent time and update time. |
| Enrollments | Existing constrained subject memberships set from the approved profile input. |
| Sessions | Digest, sealed provider credentials, provider and app expirations, and login and Google reauthentication timestamps. |

Existing whiteboards, messages, assessments and evidence continue to use the internal student ID or a validated owning parent. First login inserts the minimum records transactionally. Flow retries map the same verified identity to the same UUID. No classes, streaks or scores are seeded for personal accounts.

The existing SQLite-to-PostgreSQL snapshot importer is for legacy inventory and does not import managed identity sessions or tables. Use a clean PostgreSQL environment for the approved identity pilot. Rehearse upgrades and backup restore with disposable data before changing any existing data.
