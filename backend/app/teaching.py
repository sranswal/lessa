"""Bounded lesson state owned by one WebSocket."""
import re
from collections import deque
from dataclasses import dataclass, field
from math import isclose
from typing import Annotated, Literal, get_args
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from .board import ElementId

Level = Literal['beginner', 'intermediate', 'advanced']
Strategy = Literal['explain', 'demonstrate', 'simplify', 'deepen', 'check_understanding',
                   'correct_misconception', 'apply', 'recap']
Outcome = Literal['correct', 'partial', 'incorrect', 'unclear', 'clarification']
ReasoningCategory = Literal['visual_length', 'perpendicular_side', 'formula_application', 'arithmetic', 'rise_run']
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=240)]


class TeachingUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    strategy: Strategy
    topic: ShortText | None = None
    objective: ShortText | None = None
    concept: ShortText | None = None
    confusion: ShortText | None = None
    question: ShortText | None = None
    expected_number: float | None = Field(default=None, ge=-1e9, le=1e9, allow_inf_nan=False)
    outcome: Outcome | None = None
    reasoning_category: ReasoningCategory | None = None
    reasoning_evidence: ShortText | None = None
    board_ids: list[ElementId] | None = Field(default=None, max_length=12)


@dataclass(frozen=True)
class CheckResult:
    question: str
    response: str
    outcome: Outcome
    reasoning_category: ReasoningCategory | None = None


_NUMBER_WORDS = {word: number for number, word in enumerate(
    ('zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten')
)}
_NUMERIC_ANSWER = re.compile(
    r'(?:by\s+)?(?P<minus>minus\s+|negative\s+)?'
    r'(?P<value>[+-]?(?:\d+(?:\.\d+)?|\.\d+)|[a-z]+)(?:\s+units?)?'
)


def single_number(text: str) -> float | None:
    answer = _NUMERIC_ANSWER.fullmatch(text.casefold().strip().rstrip('.?!'))
    if not answer:
        return None
    value = answer['value']
    if answer['minus'] and value.startswith(('+', '-')):
        return None
    if value.isalpha():
        number = _NUMBER_WORDS.get(value)
        if number is None:
            return None
    else:
        number = float(value)
    return -number if answer['minus'] else number


@dataclass
class TeachingSession:
    topic: str
    level: Level = 'beginner'
    id: str = field(default_factory=lambda: str(uuid4()))
    objective: str | None = None
    strategy: Strategy = 'explain'
    concepts: deque[str] = field(default_factory=lambda: deque(maxlen=8))
    student_turns: deque[str] = field(default_factory=lambda: deque(maxlen=8))
    confusion: deque[tuple[str, str]] = field(default_factory=lambda: deque(maxlen=8))
    questions: deque[str] = field(default_factory=lambda: deque(maxlen=8))
    results: deque[CheckResult] = field(default_factory=lambda: deque(maxlen=8))
    check_count: int = 0
    question: str | None = None
    expected_number: float | None = None
    question_turn: int = 0
    turn: int = 0
    outcome: Outcome | None = None
    board_ids: list[str] = field(default_factory=list)
    speech: str = ''
    visible: bool = True
    preserve_board: bool = False
    _adaptive_request: bool = False

    def observe(self, text: str):
        if text.strip():
            self.turn += 1
            self.student_turns.append(text.strip()[:500])
            self.outcome = None
            query = text.casefold().replace('’', "'")
            redirect = any(phrase in query for phrase in (
                'clear the board', 'reset the board', 'switch topics', 'change the topic',
            ))
            adaptive = any(phrase in query for phrase in (
                "didn't understand", 'did not understand', "don't understand",
                'confused', 'simpler', 'go deeper', 'mathematically', 'more detail',
                'test my understanding',
            ))
            self._adaptive_request = not redirect and adaptive
            self.preserve_board = not redirect and (adaptive or self.question is not None)

    def finish_speech(self):
        if self.speech:
            self.observe(self.speech)
            self.speech = ''

    def apply(self, args: dict, visible_ids):
        update = TeachingUpdate.model_validate(args)
        topic_changed = update.topic is not None and update.topic.casefold() != self.topic.casefold()
        if update.expected_number is not None and update.question is None:
            raise ValueError('An expected number must accompany its exact comprehension question')
        if update.outcome and (topic_changed or not self.question or self.turn <= self.question_turn):
            raise ValueError('Evaluation requires an active question and a subsequent student response')
        if update.reasoning_category or update.reasoning_evidence:
            if (update.outcome != 'incorrect' or not update.reasoning_category
                    or not update.reasoning_evidence
                    or len(update.reasoning_evidence) < 8
                    or update.reasoning_evidence.casefold() not in self.student_turns[-1].casefold()):
                raise ValueError('A misconception requires an incorrect answer and a verbatim supporting excerpt')
        if self.expected_number is not None and update.outcome in ('correct', 'incorrect'):
            answer = single_number(self.student_turns[-1])
            if answer is not None:
                expected = 'correct' if isclose(answer, self.expected_number, abs_tol=1e-9) else 'incorrect'
                if update.outcome != expected:
                    raise ValueError(
                        f'The observed numeric answer must be marked {expected} for expected value {self.expected_number:g}'
                    )
        if update.confusion and not self.student_turns:
            raise ValueError('Confusion requires an observed student turn')
        if update.board_ids is not None and (
            len(set(update.board_ids)) != len(update.board_ids) or any(item not in visible_ids for item in update.board_ids)
        ):
            raise ValueError('Each board reference must be a distinct visible element ID')
        if topic_changed:
            self.topic = update.topic
            self.preserve_board = self._adaptive_request
            self.objective = self.question = None
            self.expected_number = None
            self.concepts.clear()
            self.confusion.clear()
            self.board_ids.clear()
        self.strategy = update.strategy
        if update.objective:
            self.objective = update.objective
        if update.concept and update.concept not in self.concepts:
            self.concepts.append(update.concept)
        if update.confusion:
            self.confusion.append((update.confusion, self.student_turns[-1]))
        if update.outcome:
            self.outcome = update.outcome
            self.results.append(CheckResult(self.question, self.student_turns[-1], update.outcome,
                                            update.reasoning_category))
            self.check_count += 1
            if update.outcome == 'clarification':
                self.question_turn = self.turn
            else:
                self.question = None
                self.expected_number = None
        if update.question and update.question != self.question:
            self.questions.append(update.question)
            self.question = update.question
            self.question_turn = self.turn
            self.expected_number = update.expected_number
        elif update.question and update.expected_number is not None:
            self.expected_number = update.expected_number
        if update.board_ids is not None:
            self.board_ids = update.board_ids

    def snapshot(self):
        return {'type': 'teaching_state', 'version': 1, 'topic': self.topic, 'level': self.level,
                'strategy': self.strategy, 'objective': self.objective, 'question': self.question,
                'outcome': self.outcome}


TEACHING_TOOL = {
    'name': 'update_teaching_state',
    'description': 'Record teaching strategy and lesson changes. Before asking a comprehension question aloud, set question to its exact wording. After the student responds, set outcome.',
    'parameters': {'type': 'OBJECT', 'required': ['strategy'], 'properties': {
        'strategy': {'type': 'STRING', 'enum': list(get_args(Strategy))},
        'topic': {'type': 'STRING', 'description': 'Short current lesson topic; omit when unchanged'},
        'objective': {'type': 'STRING', 'description': 'One concrete learner objective'},
        'concept': {'type': 'STRING', 'description': 'Concept just explained'},
        'confusion': {'type': 'STRING', 'description': 'Concept implicated by explicit confusion or a specific incorrect answer'},
        'question': {'type': 'STRING', 'description': 'New exact comprehension question you will ask aloud'},
        'expected_number': {'type': 'NUMBER', 'description': 'Correct numeric value for a single-number question, in the requested units'},
        'outcome': {'type': 'STRING', 'enum': list(get_args(Outcome))},
        'reasoning_category': {'type': 'STRING', 'enum': list(get_args(ReasoningCategory))},
        'reasoning_evidence': {'type': 'STRING', 'description': 'Verbatim supporting excerpt from an incorrect student answer. Omit when uncertain.'},
        'board_ids': {'type': 'ARRAY', 'items': {'type': 'STRING'}, 'description': 'IDs already present on the board'},
    }},
}
