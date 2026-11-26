import pytest
from pydantic import ValidationError
from app.board import BoardEvent, tool_to_board_event, tool_to_board_events, validate_targets


def test_triangle_event_from_tool():
    event = tool_to_board_event('draw_right_triangle', {'a': '3', 'b': '4', 'c': '5'})
    assert event.action == 'triangle'
    assert event.c == '5'
    assert event.version == 1


def test_invalid_tool_is_rejected():
    with pytest.raises(ValueError):
        tool_to_board_event('execute_code', {'code': 'print(1)'})


def test_oversized_board_text_is_rejected():
    with pytest.raises(ValidationError):
        BoardEvent(action='note', text='x' * 251)


def test_highlight_tool_validates_side():
    event = tool_to_board_event('highlight_triangle_side', {'side': 'c'})
    assert event.model_dump()['side'] == 'c'
    with pytest.raises(ValidationError):
        tool_to_board_event('highlight_triangle_side', {'side': 'd'})


def test_board_rejects_objects_as_labels():
    with pytest.raises(ValidationError):
        tool_to_board_event('draw_right_triangle', {'a': {'value': '3'}})


def test_triangle_tool_can_reveal_equations_in_order():
    events = tool_to_board_events('draw_right_triangle', {
        'equation': 'a² + b² = c²', 'worked_equation': '3² + 4² = 5²',
    })
    assert [event.action for event in events] == ['triangle', 'equation', 'equation']
    assert events[-1].text == '3² + 4² = 5²'


def test_stable_ids_for_triangle_and_equations_and_validated_targets():
    batch = tool_to_board_events('draw_right_triangle', {
        'id': 'triangle', 'equation': 'a² + b² = c²', 'worked_equation': '3² + 4² = 5²',
    })
    assert [item.id for item in batch] == ['triangle', 'triangle-eq', 'triangle-example']
    items = validate_targets({}, batch)
    update = tool_to_board_event('draw_right_triangle', {'id': 'triangle', 'c': 'hypotenuse'})
    assert validate_targets(items, [update]) == items
    highlight = tool_to_board_event('highlight_board_item', {'id': 'triangle-eq'})
    assert validate_targets(items, [highlight]) == items
    with pytest.raises(ValueError):
        validate_targets(items, [BoardEvent(action='clear'), highlight])
    assert len(items) == 3
    with pytest.raises(ValueError):
        validate_targets(items, [BoardEvent(action='note', id='triangle', text='Wrong kind')])


@pytest.mark.parametrize('name,args', [
    ('draw_right_triangle', {'id': 'invalid/id'}),
    ('draw_right_triangle', {'rotation': 90}),
    ('write_on_board', {'kind': 'note', 'text': '  '}),
    ('highlight_board_item', {'id': 'item', 'enabled': 'false'}),
])
def test_malformed_board_arguments_are_rejected(name, args):
    with pytest.raises(ValueError):
        tool_to_board_events(name, args)
