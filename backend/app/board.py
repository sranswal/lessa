"""Restricted, versioned server -> Flutter whiteboard event vocabulary."""
from typing import Annotated, Literal
from pydantic import BaseModel, Field, model_validator

Action = Literal['clear', 'heading', 'note', 'equation', 'triangle', 'highlight', 'emphasis', 'draw', 'remove']
Side = Literal['a', 'b', 'c']
ElementId = Annotated[str, Field(pattern=r'^[a-zA-Z0-9_-]{1,48}$')]

class BoardEvent(BaseModel):
    type: Literal['whiteboard'] = 'whiteboard'
    version: Literal[1] = 1
    action: Action
    text: str = Field(default='', max_length=250)
    a: str = Field(default='a', max_length=24)
    b: str = Field(default='b', max_length=24)
    c: str = Field(default='c', max_length=24)
    id: ElementId | None = None

    @model_validator(mode='after')
    def validate_item(self):
        if self.action in ('heading', 'note', 'equation') and not self.text.strip():
            raise ValueError('Expected board text')
        return self


class HighlightEvent(BoardEvent):
    action: Literal['highlight'] = 'highlight'
    side: Side


class EmphasisEvent(BoardEvent):
    action: Literal['emphasis'] = 'emphasis'
    id: ElementId
    enabled: bool = Field(default=True, strict=True)


def tool_to_board_event(name: str, args: dict) -> BoardEvent:
    allowed = TOOL_ARGUMENTS.get(name)
    if allowed is None or not args.keys() <= allowed:
        raise ValueError('Unsupported whiteboard tool or argument')
    element_id = args.get('id')
    if name == 'clear_board':
        return BoardEvent(action='clear')
    if name == 'draw_right_triangle':
        return BoardEvent(
            action='triangle',
            a=args.get('a', 'a'),
            b=args.get('b', 'b'),
            c=args.get('c', 'c'),
            id=element_id,
        )
    if name == 'highlight_triangle_side':
        return HighlightEvent(side=args.get('side'), id=element_id)
    if name == 'highlight_board_item':
        return EmphasisEvent(id=element_id, enabled=args.get('enabled', True))
    if name == 'write_on_board':
        kind = args.get('kind', 'note')
        if kind not in ('heading', 'note', 'equation'):
            raise ValueError('Unsupported board kind')
        return BoardEvent(action=kind, text=args.get('text', ''), id=element_id)
    raise ValueError('Unknown whiteboard tool')


def tool_to_board_events(name: str, args: dict) -> list[BoardEvent]:
    events = [tool_to_board_event(name, args)]
    if name == 'draw_right_triangle':
        events.extend(
            BoardEvent(
                action='equation',
                text=args[field],
                id=f'{events[0].id}-{suffix}' if events[0].id else None,
            )
            for field, suffix in (('equation', 'eq'), ('worked_equation', 'example')) if field in args
        )
    return events


def validate_targets(items: dict[str, str], events: list[BoardEvent]) -> dict[str, str]:
    updated = items.copy()
    for event in events:
        if event.action == 'clear':
            updated.clear()
        elif event.id is not None:
            current = updated.get(event.id)
            if event.action == 'highlight':
                if current != 'triangle':
                    raise ValueError('Expected a visible triangle id')
            elif event.action == 'emphasis':
                if current is None:
                    raise ValueError('Expected a visible board item id')
            elif current is not None and current != event.action:
                raise ValueError('Cannot change an item kind in place')
            else:
                updated[event.id] = event.action
    return updated


BOARD_TOOLS = [{
    'function_declarations': [
        {
            'name': 'highlight_triangle_side',
            'description': 'Highlight a side on the triangle identified by id, or the most recent triangle. Use c for the hypotenuse.',
            'parameters': {
                'type': 'OBJECT',
                'properties': {'side': {'type': 'STRING', 'enum': ['a', 'b', 'c']}, 'id': {'type': 'STRING'}},
                'required': ['side'],
            },
        },
        {
            'name': 'highlight_board_item',
            'description': 'Set or remove emphasis around an already visible board item by its exact id.',
            'parameters': {
                'type': 'OBJECT',
                'properties': {'id': {'type': 'STRING'}, 'enabled': {'type': 'BOOLEAN'}},
                'required': ['id'],
            },
        },
        {
            'name': 'clear_board',
            'description': 'Remove all existing whiteboard items when starting a new topic.',
            'parameters': {'type': 'OBJECT', 'properties': {'reason': {'type': 'STRING'}}},
        },
        {
            'name': 'write_on_board',
            'description': 'Add a short heading, note, or equation. Reuse the same id and kind to replace it in place. Use plain Unicode math.',
            'parameters': {
                'type': 'OBJECT',
                'properties': {
                    'kind': {'type': 'STRING', 'enum': ['heading', 'note', 'equation']},
                    'text': {'type': 'STRING'},
                    'id': {'type': 'STRING'},
                },
                'required': ['kind', 'text'],
            },
        },
        {
            'name': 'draw_right_triangle',
            'description': 'Draw or update a labeled right triangle. Reuse the id to update it. Optional equations appear as separate board items.',
            'parameters': {
                'type': 'OBJECT',
                'properties': {
                    'a': {'type': 'STRING', 'description': 'Horizontal leg label, e.g. a = 3'},
                    'b': {'type': 'STRING', 'description': 'Vertical leg label, e.g. b = 4'},
                    'c': {'type': 'STRING', 'description': 'Hypotenuse label, e.g. c = ?'},
                    'equation': {'type': 'STRING', 'description': 'General equation, e.g. a² + b² = c²'},
                    'worked_equation': {'type': 'STRING', 'description': 'Worked example, e.g. 3² + 4² = 5²'},
                    'id': {'type': 'STRING', 'description': 'Stable item id, at most 40 characters when adding equations'},
                },
                'required': ['a', 'b', 'c'],
            },
        },
    ]
}]

TOOL_ARGUMENTS = {
    declaration['name']: declaration['parameters']['properties'].keys()
    for declaration in BOARD_TOOLS[0]['function_declarations']
}
