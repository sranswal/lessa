"""Class 10 concept graph, assessment evidence and deterministic teaching decisions."""
import json
import re
from datetime import datetime, timedelta, timezone
from math import isclose

from . import curriculum
from .teaching import single_number

CONCEPTS = (
    ('squares', 'pythagoras', 'Square numbers and roots', 'Connect a square to its positive root.', 1, ()),
    ('right-triangle', 'pythagoras', 'Right-angled triangles', 'Identify the 90° corner and its legs.', 1, ()),
    ('hypotenuse', 'pythagoras', 'Identifying the hypotenuse', 'Locate the side opposite the right angle.', 1, ('right-triangle',)),
    ('pythagoras', 'pythagoras', 'Pythagorean theorem', 'Relate the squares of the three sides.', 2, ('squares', 'hypotenuse')),
    ('missing-side', 'pythagoras', 'Calculating missing sides', 'Choose addition or subtraction before taking a square root.', 3, ('pythagoras',)),
    ('coordinates', 'linear', 'Cartesian coordinates', 'Read horizontal x and vertical y coordinates.', 1, ()),
    ('slope', 'linear', 'Understanding slope', 'Calculate rise divided by run.', 2, ('coordinates',)),
    ('linear', 'linear', 'Linear functions', 'Connect slope and intercept to a line and its equation.', 3, ('slope',)),
)
# ID, concept, difficulty, prompt, expected answer, explanation
BANK_ROWS = (
    ('root-1','squares',1,'What is the positive square root of 49?',7,'7 × 7 = 49.'),
    ('root-2','squares',2,'What is the positive square root of 121?',11,'11 × 11 = 121.'),
    ('angle-1','right-triangle',1,'How many degrees are in a right angle?',90,'A right angle measures 90°.'),
    ('angle-2','right-triangle',2,'Two angles are 30° and 60°. How many degrees is the third angle?',90,'Triangle angles total 180°, leaving 90°.'),
    ('hyp-1','hypotenuse',1,'Triangle ABC has a right angle at B. Which side is the hypotenuse?', 'ac','AC is opposite B. AB and BC meet at the right angle.'),
    ('hyp-2','hypotenuse',2,'Triangle PQR has a right angle at P. Which side is the hypotenuse?', 'qr','QR is opposite P. PQ and PR touch the right angle.'),
    ('adaptive-hyp-angle','hypotenuse',2,'In triangle XYZ, angle X is 35° and angle Z is 55°. Which side is the hypotenuse?', 'xz','The two given angles total 90°, so Y is the right angle. XZ is opposite Y.'),
    ('pyth-1','pythagoras',2,'The legs of a right triangle are 3 and 4. How long is its hypotenuse?',5,'Add 3² and 4², then take the square root of 25.'),
    ('pyth-2','pythagoras',3,'The legs of a right triangle are 5 and 12. How long is its hypotenuse?',13,'5² + 12² = 169; its square root is 13.'),
    ('side-1','missing-side',2,'A right triangle has hypotenuse 13 and one leg 5. How long is the other leg?',12,'Subtract 5² from 13², then take the square root of 144.'),
    ('side-2','missing-side',3,'A right triangle has hypotenuse 10 and one leg 6. How long is the other leg?',8,'The missing leg is the square root of 100 − 36.'),
    ('coord-1','coordinates',1,'In the point (2, 5), what is the x-coordinate?',2,'The first coordinate is x, the horizontal position.'),
    ('coord-2','coordinates',2,'In the point (−4, 3), what is the y-coordinate?',3,'The second coordinate is y, the vertical position.'),
    ('adaptive-slope-basics','slope',1,'A line rises 3 units while x increases by 1. What is the slope?',3,'Divide rise 3 by run 1.'),
    ('slope-1','slope',2,'A line rises 6 units over a run of 3 units. What is its slope?',2,'Divide the rise, 6, by the run, 3.'),
    ('slope-2','slope',3,'A line falls 8 units over a run of 2 units. What is its slope?',-4,'The signed rise is −8, so −8 ÷ 2 = −4.'),
    ('line-1','linear',2,'For y = 2x + 1, what is y when x = 3?',7,'Substitute 3 for x: 2 × 3 + 1 = 7.'),
    ('line-2','linear',3,'For y = −3x + 5, what is y when x = 4?',-7,'Substitute 4 for x: −3 × 4 + 5 = −7.'),
    ('demo-slope','slope',1,'If x increases by one, how much does y increase?',2,'The rise is two units when the run is one.'),
    ('demo-rise','slope',1,'Moving from x = 0 to x = 1, what is the change in y?',2,'The y-value changes from one to three.'),
    ('demo-hyp','hypotenuse',1,'Which side is opposite the right angle?','c','Side c lies across from the right angle.'),
)
BANK = {row[0]: dict(zip(('id','concept_id','difficulty','prompt','expected','explanation'), row))
        for row in BANK_ROWS}
BANK.update({question['id']: question for question in curriculum.questions()})
BY_PROMPT = {row['prompt']: row for row in BANK.values()}
DIAGNOSTIC = ('root-1','angle-1','hyp-1','pyth-1','coord-1','slope-1')
LABELS = {
    'visual_length': 'Judged by appearance',
    'perpendicular_side': 'Confused a leg with the hypotenuse',
    'formula_application': 'Used the wrong side relationship',
    'arithmetic': 'Arithmetic slip after a sound setup',
    'rise_run': 'Mixed up rise and run',
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS concepts (
 id TEXT PRIMARY KEY, topic_id TEXT NOT NULL REFERENCES topics(id),
 title TEXT NOT NULL, description TEXT NOT NULL, difficulty INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS prerequisites (
 concept_id TEXT REFERENCES concepts(id), requires_id TEXT REFERENCES concepts(id),
 PRIMARY KEY(concept_id,requires_id)
);
CREATE TABLE IF NOT EXISTS assessment_sessions (
 id TEXT PRIMARY KEY, student_id TEXT NOT NULL REFERENCES students(id),
 kind TEXT NOT NULL CHECK(kind IN ('diagnostic','practice','review')),
 question_ids TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'open', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS targeted_questions (
 assessment_id TEXT PRIMARY KEY REFERENCES assessment_sessions(id),
 question TEXT NOT NULL, concept_title TEXT NOT NULL, reason TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS learner_attempts (
 id INTEGER PRIMARY KEY, student_id TEXT NOT NULL REFERENCES students(id),
 concept_id TEXT NOT NULL REFERENCES concepts(id), source_key TEXT NOT NULL,
 kind TEXT NOT NULL, question_id TEXT NOT NULL, prompt TEXT NOT NULL, difficulty INTEGER NOT NULL,
 answer TEXT NOT NULL, reasoning TEXT NOT NULL, outcome TEXT NOT NULL, quality TEXT NOT NULL,
 category TEXT, explanation TEXT NOT NULL, created_at TEXT NOT NULL,
 resolved_by INTEGER REFERENCES learner_attempts(id), UNIQUE(student_id,source_key)
);
CREATE INDEX IF NOT EXISTS learner_attempts_concept ON learner_attempts(student_id,concept_id,id);
CREATE TABLE IF NOT EXISTS concept_mastery (
 student_id TEXT REFERENCES students(id), concept_id TEXT REFERENCES concepts(id),
 estimate INTEGER, attempts INTEGER NOT NULL, correct INTEGER NOT NULL, incorrect INTEGER NOT NULL,
 difficulty_history TEXT NOT NULL, assessed_at TEXT NOT NULL, confidence TEXT NOT NULL,
 last_misconception TEXT, PRIMARY KEY(student_id, concept_id)
);
CREATE TABLE IF NOT EXISTS review_schedule (
 student_id TEXT REFERENCES students(id), concept_id TEXT REFERENCES concepts(id),
 due_on TEXT NOT NULL, interval_days INTEGER NOT NULL, outcome TEXT NOT NULL,
 PRIMARY KEY(student_id,concept_id)
);
CREATE TABLE IF NOT EXISTS review_history (
 attempt_id INTEGER PRIMARY KEY REFERENCES learner_attempts(id),
 due_on TEXT NOT NULL, interval_days INTEGER NOT NULL, outcome TEXT NOT NULL
);
"""


def initialize_graph(conn):
    conn.executescript(SCHEMA)
    conn.executemany('INSERT OR IGNORE INTO concepts VALUES (?,?,?,?,?)', [row[:5] for row in CONCEPTS])
    conn.executemany('INSERT OR IGNORE INTO prerequisites VALUES (?,?)',
                     [(row[0], parent) for row in CONCEPTS for parent in row[5]])


def now():
    return datetime.now(timezone.utc)


def today():
    return now().astimezone(timezone(timedelta(hours=5, minutes=30))).date()


def public_question(question):
    return {k: question[k] for k in ('id','concept_id','difficulty','prompt','objective','source','evaluation_method','options')
            if k in question}


def normalized(text):
    return re.sub(r'\s+', ' ', text.lower().replace('−','-').strip())


def split_response(response):
    return tuple((re.split(r'\s+because\s+|[;\n]', response, maxsplit=1, flags=re.I) + [''])[:2])


def evaluate(question, answer, reasoning, interpretation=None):
    expected = question['expected']
    text = normalized(answer)
    reason = normalized(reasoning)
    concept = question['concept_id']
    if question.get('evaluation_method') == 'exact':
        supplied = text.rstrip('.')
        known = bool(re.fullmatch(r'[a-z]{1,30}', supplied))
        correct = supplied == expected
    elif isinstance(expected, str):
        side = re.sub(r'^(?:side|line segment)\s+', '', text).rstrip('.').replace(' ', '')
        if side == 'thehypotenuse':
            side = 'hypotenuse'
        if question['id'] == 'demo-hyp' and side in ('hypotenuse','the hypotenuse'):
            side = 'c'
        known_sides = question.get('valid_answers') or {
            'hyp-1': ('ab','bc','ac'), 'hyp-2': ('pq','pr','qr'), 'demo-hyp': ('a','b','c'),
            'adaptive-hyp-angle': ('xy','yz','xz'),
        }[question['id']]
        known = side in known_sides or side[::-1] in known_sides
        correct = side == expected or side[::-1] == expected
    else:
        value = single_number(re.sub(r'\s*(?:degrees?|°)$', '', text))
        known = value is not None
        correct = known and isclose(value, expected, abs_tol=1e-9)
    category = None
    supported = False
    if concept == 'hypotenuse':
        if re.search(r'(looks?|appears?|seems?)\s+(?:the\s+)?(longest|longer)|longest[- ]looking', reason):
            category = 'visual_length'
        elif not correct and re.search(r'perpendicular|touch(?:es)?|meet(?:s)?|forms? the right angle', reason):
            category = 'perpendicular_side'
        supported = bool(re.search(r'opposite|across from', reason) and re.search(r'right angle|90', reason))
    elif concept in ('pythagoras','missing-side'):
        wrong_operator = r'\bsubtract|\bminus' if concept == 'pythagoras' else r'\badd|\bplus'
        supported = bool(re.search(r'square|²', reason) and re.search(r'root|√', reason))
        if re.search(wrong_operator, reason):
            category = 'formula_application'
        elif not correct and supported and re.search(r'\badd|\bplus|\bsubtract|\bminus|\+|−', reason):
            category = 'arithmetic'
    elif concept == 'slope':
        supported = bool(re.search(r'rise|change in y', reason) and re.search(r'run|change in x', reason))
        if re.search(r'(?:run|change in x) (?:divided by|over) (?:rise|change in y)', reason):
            category = 'rise_run'
    elif concept == 'coordinates':
        supported = bool(re.search(r'first|second|horizontal|vertical', reason))
    elif concept == 'squares':
        supported = bool(re.search(r'multipl|times|×|\*', reason))
    elif concept == 'right-triangle':
        supported = bool(re.search(r'180|perpendicular|90', reason))
    allowed_interpretations = {
        'hypotenuse': {'visual_length','perpendicular_side'},
        'pythagoras': {'arithmetic','formula_application'},
        'missing-side': {'arithmetic','formula_application'},
        'slope': {'rise_run','arithmetic'},
    }
    if (interpretation in allowed_interpretations.get(concept, set())
            and category is None and not correct and known):
        category = interpretation
    outcome = 'unclear' if not known else ('correct' if correct else 'incorrect')
    quality = 'supported' if supported and not category else ('conflicted' if category else 'unverified')
    return outcome, quality, category, question['explanation']


def mastery_status(estimate, correct):
    if estimate is None:
        return 'unassessed'
    if estimate >= 80 and correct >= 3:
        return 'mastered'
    return 'weak' if estimate < 50 else 'developing'


def record(conn, student, source, kind, question, answer, reasoning='', interpretation=None, observed_at=None):
    if hasattr(conn, 'lock_writes'):
        conn.lock_writes()
    outcome, quality, category, explanation = evaluate(question, answer, reasoning, interpretation)
    observed = datetime.fromisoformat(observed_at) if observed_at else now()
    stamp = observed.isoformat()
    result = conn.execute("""
        INSERT INTO learner_attempts(student_id,concept_id,source_key,kind,question_id,prompt,difficulty,
            answer,reasoning,outcome,quality,category,explanation,created_at)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(student_id,source_key) DO NOTHING
        RETURNING id
    """, (student,question['concept_id'],source,kind,question['id'],question['prompt'],question['difficulty'],
          answer,reasoning,outcome,quality,category,explanation,stamp)).fetchone()
    if result is None:
        return dict(conn.execute('SELECT * FROM learner_attempts WHERE student_id=? AND source_key=?',
                                 (student,source)).fetchone())
    attempt_id = result['id']
    if outcome == 'unclear':
        return dict(conn.execute('SELECT * FROM learner_attempts WHERE id=?', (attempt_id,)).fetchone())
    concept = question['concept_id']
    if outcome == 'correct' and quality == 'supported':
        conn.execute("""
            UPDATE learner_attempts SET resolved_by=?
            WHERE student_id=? AND concept_id=? AND category IS NOT NULL AND resolved_by IS NULL AND id<?
        """, (attempt_id,student,concept,attempt_id))
    rows = conn.execute("""
        SELECT * FROM learner_attempts WHERE student_id=? AND concept_id=? ORDER BY id DESC
    """, (student,concept)).fetchall()
    correct = sum(row['outcome'] == 'correct' for row in rows)
    incorrect = sum(row['outcome'] == 'incorrect' for row in rows)
    weighted, weight = 110.0, 2.0
    for index, row in enumerate(row for row in rows if row['outcome'] != 'unclear'):
        factor = (0.9 ** min(index,30)) * (0.8 + .2 * row['difficulty'])
        if row['outcome'] == 'correct':
            target = {'supported':100,'unverified':85,'conflicted':60}[row['quality']]
        else:
            target = 35 if row['category'] == 'arithmetic' else 5
        weighted += factor * target
        weight += factor
    estimate = round(weighted / weight) if correct + incorrect else None
    distinct_correct = {row['question_id'] for row in rows if row['outcome']=='correct'}
    if (correct < 3 or len(distinct_correct) < 2) and estimate is not None:
        estimate = min(estimate,79)
    evidence = correct + incorrect
    confidence = 'none' if evidence == 0 else 'limited' if evidence < 3 else 'moderate' if evidence < 6 else 'strong'
    misconception = next((row['category'] for row in rows if row['category']), None)
    conn.execute("""
        INSERT INTO concept_mastery VALUES (?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(student_id,concept_id) DO UPDATE SET
          estimate=excluded.estimate,attempts=excluded.attempts,correct=excluded.correct,
          incorrect=excluded.incorrect,difficulty_history=excluded.difficulty_history,
          assessed_at=excluded.assessed_at,confidence=excluded.confidence,last_misconception=excluded.last_misconception
    """, (student,concept,estimate,len(rows),correct,incorrect,json.dumps([r['difficulty'] for r in rows[:5]][::-1]),
          stamp,confidence,misconception))
    if outcome != 'unclear':
        old = conn.execute('SELECT * FROM review_schedule WHERE student_id=? AND concept_id=?',
                           (student,concept)).fetchone()
        interval = 1
        if outcome == 'correct' and estimate >= 50:
            interval = min(30, max(2, old['interval_days'] * 2)) if kind == 'review' and old else 2
        day = observed.astimezone(timezone(timedelta(hours=5, minutes=30))).date()
        due = (day + timedelta(days=interval)).isoformat()
        if old and kind != 'review' and outcome == 'correct' and old['due_on'] <= due:
            due, interval = old['due_on'], old['interval_days']
        conn.execute("""INSERT INTO review_schedule VALUES (?,?,?,?,?)
                        ON CONFLICT(student_id,concept_id) DO UPDATE SET
                        due_on=excluded.due_on, interval_days=excluded.interval_days, outcome=excluded.outcome""",
                     (student,concept,due,interval,outcome))
        conn.execute('INSERT INTO review_history VALUES (?,?,?,?)', (attempt_id,due,interval,outcome))
    return dict(conn.execute('SELECT * FROM learner_attempts WHERE id=?',(attempt_id,)).fetchone())


def record_check(conn, student, topic_id, source, prompt, response, outcome, category=None, observed_at=None):
    bank = BY_PROMPT.get(prompt)
    if bank is None:
        return
    concept = bank['concept_id']
    chapter = curriculum.CONCEPT_BY_ID.get(concept, (None, None))[0]
    legacy = any(c[0] == concept and c[1] == topic_id for c in CONCEPTS)
    if not (legacy or concept == topic_id or (chapter and topic_id in (chapter, 'general-math'))):
        return
    answer, reasoning = split_response(response)
    # Live transcription often includes conversational prefixes and punctuation.
    answer = re.sub(r"^(?:I think|the answer is|it is|it['’]s)\s+", '', answer.strip(), flags=re.I)
    answer = answer.rstrip(' ,.?!')
    graded = evaluate(bank,answer,reasoning)[0]
    if graded == outcome and graded in ('correct','incorrect','unclear'):
        record(conn,student,source,'practice',bank,answer,reasoning,category,observed_at)


def import_existing_checks(conn):
    for row in conn.execute("""
        SELECT a.*,t.student_id,t.topic_id,COALESCE(r.ended_at,r.started_at) AS observed_at
        FROM check_attempts a JOIN lesson_runs r ON r.id=a.run_id JOIN threads t ON t.id=r.thread_id
        WHERE a.outcome IN ('correct','incorrect')
          AND NOT EXISTS (
            SELECT 1 FROM learner_attempts l WHERE l.student_id=t.student_id
            AND l.source_key='lesson:' || a.run_id || ':' || a.ordinal
          )
        ORDER BY r.rowid,a.ordinal
    """).fetchall():
        record_check(conn,row['student_id'],row['topic_id'],f"lesson:{row['run_id']}:{row['ordinal']}",
                     row['question'],row['answer'],row['outcome'],observed_at=row['observed_at'])


def prerequisite_map(conn):
    result = {}
    for row in conn.execute('SELECT concept_id, requires_id FROM prerequisites ORDER BY rowid'):
        result.setdefault(row['concept_id'], []).append(row['requires_id'])
    return result


def graph(conn, student):
    prerequisites = prerequisite_map(conn)
    result = []
    for row in conn.execute("""
        SELECT c.id,c.topic_id,c.title,c.description,c.difficulty,
            t.subject_id, cc.chapter_id, cc.foundational, cc.display_order,
            m.estimate, m.attempts, m.correct, m.incorrect, m.confidence,
            m.difficulty_history, m.assessed_at, m.last_misconception, r.due_on, r.interval_days,
            (SELECT a.category FROM learner_attempts a WHERE a.student_id=? AND a.concept_id=c.id
             AND a.category IS NOT NULL AND a.resolved_by IS NULL ORDER BY a.id DESC LIMIT 1) AS unresolved
        FROM concepts c JOIN topics t ON t.id=c.topic_id
        LEFT JOIN chapter_concepts cc ON cc.concept_id=c.id
        LEFT JOIN concept_mastery m ON m.student_id=? AND m.concept_id=c.id
        LEFT JOIN review_schedule r ON r.student_id=? AND r.concept_id=c.id ORDER BY c.rowid
    """,(student,student,student)):
        entry = dict(row)
        entry['status'] = mastery_status(row['estimate'], row['correct'] or 0)
        entry['difficulty_history'] = json.loads(row['difficulty_history'] or '[]')
        entry['prerequisites'] = prerequisites.get(row['id'], [])
        result.append(entry)
    return result


def decide(concepts, current=None):
    by_id = {concept['id']: concept for concept in concepts}
    target = by_id.get(current)
    if target is None:
        target = next((c for c in concepts if c['unresolved']), None)
        target = target or next((c for c in concepts if c['status']=='weak'), None)
        target = target or next((c for c in concepts if c['due_on'] and c['due_on'] <= today().isoformat()), None)
        target = target or next((c for c in concepts if c['status']!='mastered'), concepts[-1])
    prerequisite = next((by_id[p] for p in target['prerequisites'] if by_id[p]['status']=='weak'), None)
    if prerequisite:
        action, reason = 'Explain a prerequisite', f"{prerequisite['title']} needs reinforcement before {target['title'].lower()}."
        target = prerequisite
    elif target['unresolved']:
        action, reason = 'Revisit a misconception', LABELS[target['unresolved']] + ' appeared in a saved answer.'
    elif target['due_on'] and target['due_on'] <= today().isoformat():
        action, reason = 'Review a concept', 'A review is due based on your previous practice.'
    elif target['status']=='weak':
        action, reason = 'Ask a simpler question', 'Recent scored answers show this concept needs reinforcement.'
    elif target['status']=='mastered' and (next_concept := next(
        (c for c in concepts if target['id'] in c['prerequisites'] and c['status']!='mastered'), None
    )):
        target = next_concept
        action, reason = 'Continue to the next concept', 'The previous concept has repeated strong evidence.'
    elif len(target['difficulty_history']) >= 2 and (target['estimate'] or 0) >= 70:
        action, reason = 'Increase difficulty', 'Several scored attempts support trying a harder problem.'
    elif target['estimate'] is not None:
        action, reason = 'Offer similar practice', 'Another attempt will strengthen the evidence for this concept.'
    else:
        action, reason = 'Show a visual example', 'This concept has not been assessed yet.'
    activity = {
        'Revisit a misconception': 'targeted',
        'Review a concept': 'review',
        'Ask a simpler question': 'targeted',
        'Increase difficulty': 'targeted',
        'Offer similar practice': 'targeted',
    }.get(action, 'lesson')
    return {'action':action,'activity':activity,'reason':reason,'concept_id':target['id'],'topic_id':target['topic_id'],
            'title':target['title'],'mastery':target['estimate']}


def choose_question(conn, student, concept, action):
    questions = [q for q in BANK.values() if q['concept_id']==concept
                 and not q['id'].startswith(('demo-', 'adaptive-'))]
    seen = {row['question_id']: row['latest'] for row in conn.execute("""
        SELECT question_id, MAX(id) AS latest FROM learner_attempts
        WHERE student_id=? AND concept_id=? GROUP BY question_id
    """,(student,concept))}
    if action == 'Increase difficulty':
        return max(questions,key=lambda q:q['difficulty'])
    if action == 'Ask a simpler question':
        return min(questions,key=lambda q:q['difficulty'])
    return min(questions,key=lambda q:(seen.get(q['id'],0), q['difficulty']))


def calibrated_question(conn, student, concept):
    questions = [q for q in BANK.values() if q['concept_id']==concept['id']
                 and not q['id'].startswith('demo-')]
    levels = sorted({q['difficulty'] for q in questions})
    estimate = concept['estimate']
    if concept['unresolved'] or estimate is None or estimate < 50:
        level = levels[0]
    elif estimate >= 65 and (concept['correct'] or 0) >= 2:
        level = levels[-1]
    else:
        level = min(levels, key=lambda value: abs(value - concept['difficulty']))
    options = [q for q in questions if q['difficulty']==level]
    if concept['id']=='hypotenuse' and level==2:
        return BANK['adaptive-hyp-angle']
    seen = {row['question_id']: row['latest'] for row in conn.execute("""
        SELECT question_id,MAX(id) AS latest FROM learner_attempts
        WHERE student_id=? AND concept_id=? GROUP BY question_id
    """,(student,concept['id']))}
    return min(options,key=lambda q:seen.get(q['id'],0))


def thread_context(conn, student, topic_id, chapter_id=None, concept_id=None):
    concepts = graph(conn,student)
    if concept_id:
        choices = [c for c in concepts if c['id'] == concept_id]
    elif chapter_id:
        choices = [c for c in concepts if c['chapter_id'] == chapter_id and not c['foundational']]
    elif topic_id == 'general-math':
        choices = [c for c in concepts if not c['foundational']]
    else:
        choices = [c for c in concepts if c['topic_id'] == topic_id]
    if not choices:
        return None
    ranking = {'weak': 0, 'developing':1, 'unassessed':2, 'mastered':3}
    current = min(choices,key=lambda c:(not bool(c['unresolved']), ranking[c['status']], c['estimate'] or 0))
    decision = decide(concepts,current['id'])
    target = next(c for c in concepts if c['id']==decision['concept_id'])
    latest = [dict(row) for row in conn.execute("""
        SELECT prompt,answer,outcome,quality,category,difficulty FROM learner_attempts
        WHERE student_id=? AND concept_id=? ORDER BY id DESC LIMIT 3
    """,(student,target['id']))]
    goal = conn.execute('SELECT goal FROM student_profiles WHERE student_id=?',(student,)).fetchone()
    return {'goal': goal[0] if goal else None, 'decision':decision,
            'confidence':target['confidence'], 'evidence':latest,
            'unresolved_misconception':target['unresolved'],
            'prerequisites': [{k:c[k] for k in ('title','status')} for c in concepts
                              if c['id'] in target['prerequisites']],
            'question': public_question(choose_question(conn,student,target['id'],decision['action']))}


GUIDED_REQUEST = 'Teach me the recommended next step.'
VOICE_CHECK_REQUEST = 'Start a short knowledge check about this topic.'
VISUAL_CUES = {
    'squares': 'Use the equation on the board: 3 squared is 9, and the positive square root of 9 is 3.',
    'right-triangle': 'Find the little square at the corner. It marks 90 degrees, where the two legs meet.',
    'hypotenuse': 'Find the square at the right-angle corner. Look across from that corner, without following either leg. The highlighted diagonal is the hypotenuse, even when the triangle is rotated.',
    'pythagoras': 'On the triangle, square each leg, add those squares, then take the square root to find the hypotenuse.',
    'missing-side': 'When the diagonal is already known, subtract the square of the known leg from the square of the diagonal, then take the square root.',
    'coordinates': 'Read a marked point horizontally first and vertically second. The point (1, 3) is one step across and three steps up.',
    'slope': 'Compare the marked points (0, 1) and (1, 3): rise two and run one. Divide rise by run.',
    'linear': 'Find where the line crosses the y-axis first. The slope gives the change in y for each step in x.',
}
