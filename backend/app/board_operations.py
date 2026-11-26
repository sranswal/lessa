"""Validate and compile ordered operations on the shared Cartesian drawing area."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .board import BoardEvent, ElementId, EmphasisEvent

Kind = Literal['line', 'arrow', 'rectangle', 'circle', 'polygon', 'label', 'math', 'axes', 'linear_plot']
Color = Literal['blue', 'teal', 'orange', 'slate', 'purple']
FIELDS = {
    'line': {'x', 'y', 'x2', 'y2'},
    'arrow': {'x', 'y', 'x2', 'y2'},
    'rectangle': {'x', 'y', 'width', 'height'},
    'circle': {'x', 'y', 'radius'},
    'polygon': {'points'},
    'label': {'x', 'y', 'text'},
    'math': {'x', 'y', 'text'},
    'axes': set(),
    'linear_plot': {'slope', 'intercept'},
}


def in_board(x: float, y: float) -> bool:
    return -8 <= x <= 8 and -5 <= y <= 5


class Operation(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, allow_inf_nan=False)

    op: Literal['create', 'update', 'remove', 'highlight', 'clear']
    id: ElementId | None = None
    kind: Kind | None = None
    color: Color | None = None
    enabled: bool | None = None
    x: float | None = None
    y: float | None = None
    x2: float | None = None
    y2: float | None = None
    width: float | None = None
    height: float | None = None
    radius: float | None = None
    points: list[float] | None = Field(default=None, max_length=24)
    text: str | None = Field(default=None, max_length=80)
    slope: float | None = None
    intercept: float | None = None

    @model_validator(mode='after')
    def validate_properties(self):
        given = self.model_fields_set - {'op'}
        if self.op == 'clear':
            if given:
                raise ValueError('clear takes no properties')
            return self
        if self.id is None:
            raise ValueError('id is required')
        if self.op in ('remove', 'highlight'):
            allowed = {'id', 'enabled'} if self.op == 'highlight' else {'id'}
            if given - allowed or ('enabled' in given and self.enabled is None):
                raise ValueError('Unexpected operation property')
            return self
        if self.kind is None:
            raise ValueError('kind is required')
        required = FIELDS[self.kind]
        if given - required - {'id', 'kind', 'color'} or any(getattr(self, field) is None for field in required):
            raise ValueError('Missing or unexpected primitive properties')
        if self.text is not None and not self.text.strip():
            raise ValueError('Expected nonempty label text')
        if self.x is not None and not in_board(self.x, self.y):
            raise ValueError('Position is outside the board')
        if self.x2 is not None and (
            not in_board(self.x2, self.y2) or (self.x, self.y) == (self.x2, self.y2)
        ):
            raise ValueError('Expected distinct endpoints inside the board')
        if self.width is not None and (
            self.width <= 0 or self.height <= 0 or not in_board(self.x + self.width, self.y + self.height)
        ):
            raise ValueError('Rectangle must fit on the board')
        if self.radius is not None and (
            self.radius <= 0 or not in_board(self.x - self.radius, self.y - self.radius)
            or not in_board(self.x + self.radius, self.y + self.radius)
        ):
            raise ValueError('Circle must fit on the board')
        if self.points is not None:
            vertices = list(zip(self.points[::2], self.points[1::2]))
            if (len(self.points) % 2 or len(vertices) < 3 or len(set(vertices)) != len(vertices)
                or not all(in_board(x, y) for x, y in vertices)):
                raise ValueError('Expected three to twelve distinct polygon vertices inside the board')
            area = sum(x * ny - y * nx for (x, y), (nx, ny) in zip(vertices, vertices[1:] + vertices[:1]))
            if abs(area) < 1e-8:
                raise ValueError('Polygon must enclose an area')
        if self.slope is not None and (abs(self.slope) > 20 or abs(self.intercept) > 20):
            raise ValueError('Plot coefficients must be between -20 and 20')
        return self


class OperationBatch(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    operations: list[Operation] = Field(min_length=1, max_length=16)


class DrawingEvent(BoardEvent):
    action: Literal['draw'] = 'draw'
    id: ElementId
    element: dict


def apply_operations(items: dict[str, str], args: dict) -> tuple[dict[str, str], list[BoardEvent]]:
    updated = items.copy()
    events = []
    for command in OperationBatch.model_validate(args).operations:
        element_id = command.id
        if command.op == 'clear':
            updated.clear()
            events.append(BoardEvent(action='clear'))
        elif command.op == 'remove':
            if element_id not in updated:
                raise ValueError('Unknown element ID')
            del updated[element_id]
            events.append(BoardEvent(action='remove', id=element_id))
        elif command.op == 'highlight':
            if element_id not in updated:
                raise ValueError('Unknown element ID')
            events.append(EmphasisEvent(id=element_id, enabled=command.enabled is not False))
        else:
            kind = f'draw:{command.kind}'
            if command.op == 'create' and element_id in updated:
                raise ValueError('Element ID already exists')
            if command.op == 'update' and updated.get(element_id) != kind:
                raise ValueError('Update requires an existing ID of the same primitive kind')
            updated[element_id] = kind
            if len(updated) > 64:
                raise ValueError('Board element limit reached')
            element = command.model_dump(exclude={'op', 'id', 'enabled'}, exclude_none=True)
            events.append(DrawingEvent(id=element_id, element=element))
    return updated, events


OPERATION_TOOL = {
    'name': 'apply_board_operations',
    'description': (
        'Draw or edit a diagram in one ordered batch (1–16 operations). Coordinates use '
        'x=-8..8, y=-5..5, positive y up, equal units. Every operation except clear MUST '
        'include id. Create uses a fresh id; update '
        'replaces all properties of the same kind and id. Remove/highlight use an existing id. '
        'Clear takes only op. Optional color is blue, teal, orange, slate or purple.'
    ),
    'parameters': {
        'type': 'OBJECT',
        'required': ['operations'],
        'properties': {'operations': {
            'type': 'ARRAY',
            'items': {
                'type': 'OBJECT',
                'required': ['op'],
                'properties': {
                    'op': {'type': 'STRING', 'enum': ['create', 'update', 'remove', 'highlight', 'clear']},
                    'id': {'type': 'STRING', 'description': 'Stable short ID (letters, digits, underscores, hyphens)'},
                    'kind': {
                        'type': 'STRING', 'enum': list(FIELDS),
                        'description': 'line/arrow: x,y,x2,y2; rectangle: x,y,width,height (lower-left); circle: x,y,radius (center); polygon: points; label/math: x,y,text; axes: no geometry fields; linear_plot: slope,intercept',
                    },
                    'color': {'type': 'STRING', 'enum': ['blue', 'teal', 'orange', 'slate', 'purple']},
                    'enabled': {'type': 'BOOLEAN', 'description': 'Highlight toggle, defaults to true'},
                    'points': {'type': 'ARRAY', 'items': {'type': 'NUMBER'}, 'description': 'Flat polygon x,y pairs in order'},
                    'text': {'type': 'STRING', 'description': 'Short Unicode text or math'},
                    **{field: {'type': 'NUMBER'} for field in (
                        'x', 'y', 'x2', 'y2', 'width', 'height', 'radius', 'slope', 'intercept'
                    )},
                },
            },
        }},
    },
}
