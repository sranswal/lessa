"""2026–27 Class 10 Mathematics curriculum and original scored questions."""
import json
from pathlib import Path

CHAPTERS = json.loads(Path(__file__).with_name('class10_math.json').read_text(encoding='utf-8'))
SOURCE = 'https://ncert.nic.in/textbook.php?jemh1=0-14'
FOUNDATIONS = {
    'triangles': ('squares', 'right-triangle', 'hypotenuse', 'pythagoras', 'missing-side'),
    'coordinate-geometry': ('coordinates', 'slope', 'linear'),
}
CHAPTER_BY_ID = {chapter['id']: chapter for chapter in CHAPTERS}
CONCEPT_BY_ID = {
    concept['id']: (chapter['id'], concept)
    for chapter in CHAPTERS for concept in chapter['concepts']
}
SCHEMA = """
CREATE TABLE IF NOT EXISTS academic_classes (id TEXT PRIMARY KEY, title TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS curriculum_subjects (
    subject_id TEXT PRIMARY KEY REFERENCES subjects(id),
    class_id TEXT NOT NULL REFERENCES academic_classes(id)
);
CREATE TABLE IF NOT EXISTS chapters (
    id TEXT PRIMARY KEY, subject_id TEXT NOT NULL REFERENCES curriculum_subjects(subject_id),
    title TEXT NOT NULL, display_order INTEGER NOT NULL, source TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chapter_concepts (
    concept_id TEXT PRIMARY KEY REFERENCES concepts(id),
    chapter_id TEXT NOT NULL REFERENCES chapters(id), display_order INTEGER NOT NULL,
    foundational INTEGER NOT NULL, objectives TEXT NOT NULL, board_capabilities TEXT NOT NULL
);
"""


def add_column(conn, table, column, definition):
    columns = conn.columns(table) if hasattr(conn, 'columns') else {
        row['name'] for row in conn.execute(f'PRAGMA table_info({table})')
    }
    if column not in columns:
        conn.execute(f'ALTER TABLE {table} ADD COLUMN {column} {definition}')


def initialize(conn):
    conn.executescript(SCHEMA)
    conn.execute('BEGIN IMMEDIATE')
    conn.execute("INSERT OR IGNORE INTO academic_classes VALUES ('class-10', 'Class 10')")
    conn.execute("INSERT OR IGNORE INTO curriculum_subjects VALUES ('math', 'class-10')")
    conn.execute("INSERT OR IGNORE INTO topics VALUES ('general-math', 'math', 'General Mathematics')")
    chapter_rows, topic_rows, concept_rows, memberships = [], [], [], []
    foundation_descriptions = {row['id']: row['description'] for row in conn.execute(
        'SELECT id, description FROM concepts',
    )}
    for order, chapter in enumerate(CHAPTERS, 1):
        chapter_id = chapter['id']
        chapter_rows.append((chapter_id, 'math', chapter['title'], order, SOURCE))
        topic_rows.append((chapter_id, 'math', chapter['title']))
        capabilities = ['note', 'equation']
        if chapter_id in ('linear-equations', 'coordinate-geometry', 'polynomials'):
            capabilities.extend(('axes', 'line'))
        if chapter_id in ('triangles', 'trigonometry', 'trig-applications'):
            capabilities.append('triangle')
        if chapter_id in ('circles', 'circle-areas'):
            capabilities.extend(('circle', 'line'))
        for index, concept in enumerate(chapter['concepts'], 1):
            key = concept['id']
            topic_rows.append((key, 'math', concept['title']))
            concept_rows.append((key, key, concept['title'], concept['objective'] + '.', min(index, 3)))
            memberships.append((key, chapter_id, index, 0, json.dumps([concept['objective']]), json.dumps(capabilities)))
        for index, key in enumerate(FOUNDATIONS.get(chapter_id, ()), 100):
            memberships.append((key, chapter_id, index, 1,
                                json.dumps([foundation_descriptions[key]]), json.dumps(capabilities)))
    conn.executemany('INSERT OR IGNORE INTO chapters VALUES (?, ?, ?, ?, ?)', chapter_rows)
    conn.executemany('INSERT OR IGNORE INTO topics VALUES (?, ?, ?)', topic_rows)
    conn.executemany('INSERT OR IGNORE INTO concepts VALUES (?, ?, ?, ?, ?)', concept_rows)
    conn.executemany('INSERT OR IGNORE INTO chapter_concepts VALUES (?, ?, ?, ?, ?, ?)', memberships)
    conn.executemany('INSERT OR IGNORE INTO prerequisites VALUES (?, ?)', [
        (concept['id'], parent) for _, concept in CONCEPT_BY_ID.values() for parent in concept['prerequisites']
    ])
    add_column(conn, 'threads', 'chapter_id', 'TEXT REFERENCES chapters(id)')
    add_column(conn, 'threads', 'concept_id', 'TEXT REFERENCES concepts(id)')
    add_column(conn, 'threads', 'title', 'TEXT')
    add_column(conn, 'threads', 'archived_at', 'TEXT')
    add_column(conn, 'assessment_sessions', 'purpose', 'TEXT')
    for legacy, chapter in [('pythagoras', 'triangles'), ('linear', 'coordinate-geometry')]:
        conn.execute('UPDATE threads SET chapter_id=?, concept_id=? WHERE topic_id=? AND chapter_id IS NULL',
                     (chapter, legacy, legacy))


def questions():
    variants = {}
    for line in Path(__file__).with_name('class10_variants.txt').read_text(encoding='utf-8').splitlines():
        concept_id, prompt, answer, explanation = line.split('|')
        variants[concept_id] = (prompt, answer, explanation)
    for chapter in CHAPTERS:
        for index, concept in enumerate(chapter['concepts'], 1):
            expected = concept['expected']
            options = {
                'yes': ['Yes', 'No'], 'no': ['Yes', 'No'],
                'rational': ['Rational', 'Irrational'], 'irrational': ['Rational', 'Irrational'],
                'elevation': ['Elevation', 'Depression'], 'depression': ['Elevation', 'Depression'],
                'sas': ['AA', 'SSS', 'SAS'],
            }.get(str(expected))
            yield {
                'id': 'class10-' + concept['id'], 'concept_id': concept['id'],
                'difficulty': min(index, 3), 'prompt': concept['prompt'],
                'expected': expected, 'explanation': concept['explanation'],
                'objective': concept['objective'],
                'evaluation_method': 'numeric' if isinstance(expected, (int, float)) else 'exact',
                **({'options': options} if options else {}),
            }
            prompt, answer, explanation = variants[concept['id']]
            try:
                expected = float(answer)
                numeric = True
            except ValueError:
                expected = answer
                numeric = False
            yield {
                'id': 'class10-variant-' + concept['id'], 'concept_id': concept['id'],
                'difficulty': min(index + 1, 3), 'prompt': prompt, 'expected': expected,
                'explanation': explanation, 'objective': concept['objective'],
                'evaluation_method': 'numeric' if numeric else 'exact',
            }
