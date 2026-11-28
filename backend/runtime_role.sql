-- Run as the lessa schema owner with psql --single-transaction -v ON_ERROR_STOP=1.
-- One-time creation. An existing role requires a separate privilege review.
-- This script does not issue a password, enable login, or touch Supabase schemas.
CREATE ROLE lessa_runtime NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
    NOINHERIT NOBYPASSRLS NOREPLICATION;

GRANT USAGE ON SCHEMA lessa TO lessa_runtime;
GRANT SELECT ON lessa.private_schema_migrations, lessa.identity_migrations,
    lessa.subjects, lessa.topics, lessa.academic_classes, lessa.curriculum_subjects,
    lessa.chapters, lessa.chapter_concepts, lessa.concepts, lessa.prerequisites,
    lessa.teacher_profiles TO lessa_runtime;
GRANT SELECT, INSERT, UPDATE, DELETE ON lessa.students, lessa.student_profiles,
    lessa.identity_sessions, lessa.learning_preferences, lessa.threads, lessa.lesson_runs,
    lessa.assessment_sessions, lessa.learner_attempts, lessa.concept_mastery,
    lessa.review_schedule TO lessa_runtime;
GRANT SELECT, INSERT, UPDATE ON lessa.external_identities TO lessa_runtime;
GRANT SELECT, INSERT, DELETE ON lessa.enrollments, lessa.messages, lessa.board_events,
    lessa.check_attempts, lessa.targeted_questions, lessa.review_history TO lessa_runtime;
-- Managed account purge also removes a legacy credential if one exists.
GRANT SELECT (student_id, digest), DELETE ON lessa.credentials TO lessa_runtime;

DO $policies$
DECLARE
    name text;
    entry record;
    sequence_name regclass;
BEGIN
    FOREACH name IN ARRAY ARRAY[
        'private_schema_migrations', 'identity_migrations', 'subjects', 'topics',
        'academic_classes', 'curriculum_subjects', 'chapters', 'chapter_concepts',
        'concepts', 'prerequisites', 'teacher_profiles'
    ] LOOP
        EXECUTE format(
            'CREATE POLICY lessa_runtime_read ON lessa.%I FOR SELECT TO lessa_runtime USING (true)', name);
    END LOOP;
    FOREACH name IN ARRAY ARRAY[
        'students', 'student_profiles', 'external_identities', 'identity_sessions',
        'learning_preferences', 'enrollments', 'threads', 'lesson_runs', 'messages',
        'board_events', 'check_attempts', 'assessment_sessions', 'targeted_questions',
        'learner_attempts', 'concept_mastery', 'review_schedule', 'review_history'
    ] LOOP
        EXECUTE format(
            'CREATE POLICY lessa_runtime_dml ON lessa.%I TO lessa_runtime USING (true) WITH CHECK (true)', name);
    END LOOP;
    CREATE POLICY lessa_runtime_credential_lookup ON lessa.credentials
        FOR SELECT TO lessa_runtime USING (true);
    CREATE POLICY lessa_runtime_credential_cleanup ON lessa.credentials
        FOR DELETE TO lessa_runtime USING (true);
    FOR entry IN SELECT * FROM (VALUES ('messages', 'id'), ('learner_attempts', 'id'),
        ('threads', 'rowid'), ('lesson_runs', 'rowid'), ('assessment_sessions', 'rowid'))
        AS targets(table_name, column_name)
    LOOP
        sequence_name := pg_get_serial_sequence(
            format('lessa.%I', entry.table_name), entry.column_name)::regclass;
        IF sequence_name IS NULL THEN
            RAISE EXCEPTION 'Expected an application-owned identity sequence';
        END IF;
        EXECUTE format('GRANT USAGE ON SEQUENCE %s TO lessa_runtime', sequence_name);
    END LOOP;
END
$policies$;
