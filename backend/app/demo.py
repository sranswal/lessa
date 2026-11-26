"""Offline, deterministic UI integration test. No simulated Gemini voice."""
from .board import BoardEvent, HighlightEvent
from .board_operations import apply_operations

SCENARIOS = {'Linear functions': 'algebra', 'Forces on a box': 'physics'}


def demo_drawing(scenario: str, items: dict[str, str]):
    def draw(element_id, kind, **properties):
        return {'op': 'create', 'id': element_id, 'kind': kind, **properties}

    if scenario == 'algebra':
        if not items:
            operations = [
                draw('axes', 'axes'),
                draw('positive', 'linear_plot', slope=2, intercept=1, color='teal'),
                draw('intercept', 'circle', x=0, y=1, radius=0.14, color='orange'),
                draw('intercept-label', 'label', x=0.3, y=1.2, text='(0, 1)'),
                draw('point', 'circle', x=1, y=3, radius=0.14, color='teal'),
                draw('point-label', 'label', x=1.3, y=3.2, text='(1, 3)'),
                draw('rule', 'math', x=-7.5, y=4.4, text='y = 2x + 1', color='teal'),
            ]
            reply = 'At x = 0, the line crosses the y-axis at 1. Moving from (0, 1) to (1, 3) goes one unit right and two units up, so the slope is 2.'
        else:
            operations = (
                [
                    draw('negative', 'linear_plot', slope=-2, intercept=1, color='purple'),
                    draw('comparison', 'math', x=-7.5, y=3.6, text='y = −2x + 1', color='purple'),
                ]
                if 'negative' not in items else []
            )
            operations.append({'op': 'highlight', 'id': 'intercept'})
            reply = 'The new line falls two units for each step right. Both lines cross the y-axis at 1 because their intercept is the same.'
    elif not items:
        operations = [
            draw('table', 'line', x=-5.5, y=-1.5, x2=5.5, y2=-1.5, color='slate'),
            draw('box', 'rectangle', x=-1.5, y=-1.5, width=3, height=2.5),
            draw('normal', 'arrow', x=0, y=-0.25, x2=0, y2=3.2, color='teal'),
            draw('normal-label', 'label', x=0.45, y=3.05, text='Normal force', color='teal'),
            draw('weight', 'arrow', x=0, y=-0.25, x2=0, y2=-3.7, color='orange'),
            draw('weight-label', 'label', x=0.45, y=-3.5, text='Gravity (weight)', color='orange'),
            draw('table-label', 'label', x=-5.3, y=-2, text='Table', color='slate'),
        ]
        reply = 'Gravity pulls down. The table pushes up with an equal normal force, so the net vertical force is zero.'
    else:
        operations = (
            [
                draw('push', 'arrow', x=0, y=-0.25, x2=4.7, y2=-0.25, color='purple'),
                draw('push-label', 'label', x=2.05, y=0.35, text='Applied force', color='purple'),
            ]
            if 'push' not in items else []
        )
        operations.append({'op': 'highlight', 'id': 'push'})
        reply = 'A push adds a rightward force. Static friction can balance a small push, so the box may stay at rest. The box accelerates only if the net force is nonzero.'
    updated, events = apply_operations(items, {'operations': operations})
    return updated, [event.model_dump() for event in events] + [
        {'type': 'assistant_transcript', 'text': reply}, {'type': 'turn_complete'},
    ]


def clears_board(question: str) -> bool:
    return question.lower().rstrip(' .!?') in (
        'clear', 'reset', 'clear board', 'reset board', 'clear the board', 'reset the board',
    )


def scripted_demo(topic: str, question: str, *, has_triangle: bool) -> list[dict]:
    q = question.lower().rstrip(' .!?')
    if clears_board(question):
        return [BoardEvent(action='clear').model_dump(), {
            'type': 'assistant_transcript', 'text': 'Whiteboard cleared. What shall we explore next?'
        }, {'type': 'turn_complete'}]
    if has_triangle and any(word in q for word in ('why', 'again', 'confused', 'hypotenuse')):
        return [
            HighlightEvent(side='c', id='right-triangle').model_dump(),
            BoardEvent(action='note', text='The hypotenuse lies opposite the right angle, the largest angle.').model_dump(),
            {'type': 'assistant_transcript', 'text': 'Look at the highlighted side. It faces the right angle, which is larger than either of the other angles. The side opposite the largest angle is always the longest.'},
            {'type': 'turn_complete'},
        ]
    return [
        BoardEvent(action='clear').model_dump(),
        BoardEvent(action='heading', text=topic).model_dump(),
        BoardEvent(action='triangle', id='right-triangle', a='a = 3', b='b = 4', c='c = 5').model_dump(),
        BoardEvent(action='equation', id='theorem', text='a² + b² = c²').model_dump(),
        HighlightEvent(side='c', id='right-triangle').model_dump(),
        BoardEvent(action='equation', text='3² + 4² = 5²').model_dump(),
        {'type': 'assistant_transcript', 'text': 'Welcome to Lessa! In a right triangle, the squares of the two shorter sides add up to the square of the longest side. Here, 3 squared plus 4 squared equals 25, so the hypotenuse is 5.'},
        {'type': 'turn_complete'},
    ]
