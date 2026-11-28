"""Copy a Lessa SQLite snapshot to the configured PostgreSQL database."""
import argparse
from contextlib import closing
import json
import sqlite3
from pathlib import Path

from dotenv import load_dotenv

from .postgres import ORDERED_TABLES
from .workspace import db, initialize, postgres_url

TABLES = (
    'students', 'subjects', 'student_profiles', 'credentials', 'enrollments',
    'topics', 'academic_classes', 'curriculum_subjects', 'chapters', 'concepts',
    'prerequisites', 'chapter_concepts', 'threads', 'lesson_runs', 'messages',
    'board_events', 'check_attempts', 'assessment_sessions', 'targeted_questions',
    'learner_attempts', 'concept_mastery', 'review_schedule', 'review_history',
)
REFERENCE_TABLES = {
    'subjects', 'topics', 'academic_classes', 'curriculum_subjects', 'chapters',
    'concepts', 'prerequisites', 'chapter_concepts',
}


def backup_sqlite(source, backup):
    with closing(sqlite3.connect(source.resolve().as_uri() + '?mode=ro', uri=True)) as live:
        # Exclusive creation protects an existing backup from accidental overwrite.
        with backup.open('xb'):
            pass
        with closing(sqlite3.connect(backup)) as snapshot:
            live.backup(snapshot)


def import_snapshot(path):
    if not postgres_url():
        raise RuntimeError('Configure DATABASE_URL and unset LESSA_DB_PATH for import.')
    initialize(seed_accounts=False)
    source = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
    try:
        if source.execute('PRAGMA foreign_key_check').fetchone() is not None:
            raise RuntimeError('SQLite contains invalid foreign key references.')
        tables = {row[0] for row in source.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )}
        if tables != set(TABLES):
            raise RuntimeError(f'Unexpected SQLite table inventory: {sorted(tables.symmetric_difference(TABLES))}')
        counts = {}
        with db() as target:
            target.lock_writes()
            target.execute("""CREATE TABLE IF NOT EXISTS migration_history (
                id TEXT PRIMARY KEY, source_counts TEXT NOT NULL
            )""")
            if target.execute("SELECT 1 FROM migration_history WHERE id='sqlite-v1'").fetchone():
                raise RuntimeError('This PostgreSQL schema already has a completed SQLite import.')
            for table in TABLES:
                if table not in REFERENCE_TABLES and target.execute(f'SELECT 1 FROM {table} LIMIT 1').fetchone():
                    raise RuntimeError(f'Destination already contains application data in {table}.')
            for table in TABLES:
                metadata = source.execute(f'PRAGMA table_info({table})').fetchall()
                columns = [row[1] for row in metadata]
                selected = ', '.join(columns)
                rows = source.execute(f'SELECT {selected} FROM {table} ORDER BY rowid').fetchall()
                counts[table] = len(rows)
                insert_rows = rows
                if table == 'learner_attempts':
                    resolved = columns.index('resolved_by')
                    insert_rows = [row[:resolved] + (None,) + row[resolved + 1:] for row in rows]
                if insert_rows:
                    placeholders = ','.join('?' for _ in columns)
                    conflict = 'ON CONFLICT DO NOTHING'
                    if table in REFERENCE_TABLES:
                        # These rows were provisioned by initialize() in the empty destination.
                        keys = [row[1] for row in sorted(metadata, key=lambda row: row[5]) if row[5]]
                        updates = [f'{field}=excluded.{field}' for field in columns if field not in keys]
                        if updates:
                            conflict = f"ON CONFLICT ({', '.join(keys)}) DO UPDATE SET {', '.join(updates)}"
                    target.executemany(
                        f'INSERT INTO {table} ({selected}) VALUES ({placeholders}) {conflict}',
                        insert_rows,
                    )
                if table == 'learner_attempts':
                    for row in rows:
                        if row[resolved] is not None:
                            target.execute('UPDATE learner_attempts SET resolved_by=? WHERE id=? AND resolved_by IS NULL',
                                           (row[resolved], row[0]))
                destination = {tuple(row.values()) for row in target.execute(f'SELECT {selected} FROM {table}')}
                if not set(rows).issubset(destination) or (table not in REFERENCE_TABLES and len(destination) != len(rows)):
                    raise RuntimeError(f'Import verification failed for {table}; changes rolled back.')
            for table, column in [(name, 'rowid') for name in ORDERED_TABLES] + [
                ('messages', 'id'), ('learner_attempts', 'id'),
            ]:
                next_id = target.execute(f'SELECT COALESCE(MAX({column}), 0) + 1 FROM {table}').fetchone()[0]
                target.execute(f'ALTER TABLE {table} ALTER COLUMN {column} RESTART WITH {next_id}')
            target.execute("INSERT INTO migration_history VALUES ('sqlite-v1', ?)", (json.dumps(counts),))
        return counts
    finally:
        source.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--backup', type=Path, required=True)
    args = parser.parse_args()
    backend = Path(__file__).resolve().parents[1]
    env = backend / '.env'
    load_dotenv(env if env.is_file() else backend.parent / '.env')
    backup_sqlite(args.source, args.backup)
    counts = import_snapshot(args.backup)
    print('Verified migrated rows: ' + ', '.join(f'{table}={count}' for table, count in counts.items()))


if __name__ == '__main__':
    main()
