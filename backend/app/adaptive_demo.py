"""Scripted learning turns for the credential-free lesson scenarios."""
import re

from .board import BoardEvent, HighlightEvent
from .board_operations import apply_operations
from .demo import clears_board, demo_drawing
from .teaching import TeachingSession

OBJECTIVES = {
    'algebra': 'Explain slope as the change in y per unit of x.',
    'physics': 'Use net force to decide whether the box accelerates.',
    None: 'Identify the hypotenuse and relate the three side lengths.',
}


def adaptive_demo(state: TeachingSession, scenario: str | None, items: dict, text: str):
    """Return an adaptive turn, or let the existing demo handle the question."""
    query = text.lower().strip().rstrip('.?!')
    if clears_board(text) or not items:
        return None

    simpler = any(phrase in query for phrase in (
        "didn't understand", 'did not understand', "don't understand", 'confused', 'simpler',
    ))
    deeper = any(phrase in query for phrase in ('mathematically', 'go deeper', 'more detail', 'deeper'))
    check = 'test my understanding' in query
    update = {'strategy': 'explain'}
    boards = []

    if scenario == 'algebra':
        ids = ['intercept', 'point']
        question = 'If x increases by one, how much does y increase?'
        answer = re.fullmatch(r'(?:by\s+)?(one|two|1|2)(?:\s+units?)?', query)
        if state.question and answer:
            correct = answer[1] in ('two', '2')
            update.update(strategy='recap' if correct else 'correct_misconception',
                          outcome='correct' if correct else 'incorrect', board_ids=ids)
            reply = 'Exactly. A run of one and a rise of two gives slope two.' if correct else (
                'One is the run, the change in x. Compare (0, 1) and (1, 3). '
                'The y value goes from one to three, a rise of two. Moving from x = 0 to x = 1, what is the change in y?'
            )
            if not correct:
                update.update(confusion='Mixed up rise and run', question='Moving from x = 0 to x = 1, what is the change in y?',
                              expected_number=2)
        elif simpler:
            update.update(strategy='simplify', confusion='Slope as a rate of change', board_ids=ids)
            reply = 'Picture stairs. One step to the right climbs two steps upward. The two marked points show the same pattern.'
        elif deeper:
            update.update(strategy='deepen', board_ids=ids)
            reply = 'The difference quotient is (3 − 1) divided by (1 − 0), which equals 2. The intercept cancels in the difference.'
        elif check:
            update.update(strategy='check_understanding', question=question, expected_number=2, board_ids=ids)
            reply = question
        else:
            return None
        ops = [{'op': 'highlight', 'id': item} for item in ids]
        if not check and update.get('outcome') != 'correct':
            for key, start, end in [('run', (0, 1), (1, 1)), ('rise', (1, 1), (1, 3))]:
                ops.append({'op': 'update' if key in items else 'create', 'id': key, 'kind': 'line',
                            'x': start[0], 'y': start[1], 'x2': end[0], 'y2': end[1], 'color': 'orange'})
        items, boards = apply_operations(items, {'operations': ops})
    elif scenario == 'physics':
        question = 'Can a small push leave the box at rest?'
        misconception = (
            ('push' in query and any(word in query for word in ('always', 'must', 'any push')))
            or (state.question == question and query in ('no', 'no it cannot', "no it can't"))
        )
        if misconception:
            if 'push' not in items:
                items, payloads = demo_drawing(scenario, items)
            else:
                payloads = []
            items, boards = apply_operations(items, {'operations': [
                {'op': 'update' if 'friction' in items else 'create', 'id': 'friction', 'kind': 'arrow',
                 'x': 0, 'y': -0.25, 'x2': -4.7, 'y2': -0.25, 'color': 'teal'},
                {'op': 'update' if 'friction-label' in items else 'create', 'id': 'friction-label',
                 'kind': 'label', 'x': -4.4, 'y': 0.35, 'text': 'Static friction', 'color': 'teal'},
                {'op': 'highlight', 'id': 'friction'},
            ]})
            update.update(strategy='correct_misconception', confusion='Assuming a push always causes acceleration',
                          board_ids=['push', 'friction'])
            if state.question:
                update['outcome'] = 'incorrect'
            reply = 'A small push can be balanced by static friction pointing left. These equal arrows represent that case. With zero net force, the box does not accelerate.'
            state.apply(update, items)
            return items, [p for p in payloads if p['type'] == 'whiteboard'] + [
                b.model_dump() for b in boards
            ] + reply_events(reply)
        if state.question == question and query in ('yes', 'yes it can'):
            update.update(strategy='recap', outcome='correct', board_ids=['normal', 'weight'])
            reply = 'Yes. Static friction can balance a small horizontal push, so the net force can stay zero.'
        elif simpler or deeper or check:
            update.update(strategy='simplify' if simpler else 'deepen' if deeper else 'check_understanding',
                          board_ids=['normal', 'weight'])
            if simpler:
                update['confusion'] = 'Balanced forces'
            if check:
                update['question'] = question
            reply = (question if check else 'The vertical force sum is N − mg = 0.' if deeper else
                     'Think of a book on your palm. You push up while gravity pulls down. Those forces balance.')
        else:
            return None
        items, boards = apply_operations(items, {'operations': [
            {'op': 'highlight', 'id': item} for item in update['board_ids']
        ]})
    else:
        question = 'Which side is opposite the right angle?'
        if state.question == question and query in ('c', 'side c', 'hypotenuse', 'the hypotenuse', 'a', 'b', 'side a', 'side b'):
            correct = query in ('c', 'side c', 'hypotenuse', 'the hypotenuse')
            update.update(strategy='recap' if correct else 'correct_misconception',
                          outcome='correct' if correct else 'incorrect', board_ids=['right-triangle'])
            reply = ('Yes, side c faces the right angle.' if correct else
                     'Sides a and b touch the right-angle corner. Side c is the diagonal across from that corner.')
        elif simpler or deeper or check:
            update.update(strategy='simplify' if simpler else 'deepen' if deeper else 'check_understanding',
                          board_ids=['right-triangle'])
            if simpler:
                update['confusion'] = 'Finding the hypotenuse'
            if simpler or check:
                update['question'] = question
            reply = (question if check else 'Since c² = a² + b² exceeds each positive term, c is longer than either leg.'
                     if deeper else 'Picture a ladder leaning against a wall. The wall and ground meet at the square corner. The slanted ladder sits across from it. ' + question)
        else:
            return None
        boards = [HighlightEvent(id='right-triangle', side='c')]
        if simpler:
            boards.append(BoardEvent(action='note', id='ladder', text='Wall + ground make the square corner. The ladder is side c.'))
            items['ladder'] = 'note'

    state.apply(update, items)
    return items, [b.model_dump() for b in boards] + reply_events(reply)


def reply_events(text: str):
    return [{'type': 'assistant_transcript', 'text': text}, {'type': 'turn_complete'}]
