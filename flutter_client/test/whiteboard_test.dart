import 'package:flutter_test/flutter_test.dart';
import 'package:flutter/material.dart';
import 'package:lessa/whiteboard.dart';

void main() {
  test('stable item IDs preserve order and allow targeted emphasis', () {
    final items = <BoardItem>[];
    void apply(Map<String, dynamic> event) =>
        applyBoardEvent(items, {'version': 1, ...event});
    apply({'action': 'equation', 'id': 'rule', 'text': 'A = 4'});
    apply({'action': 'note', 'id': 'note', 'text': 'A note'});
    apply({'action': 'emphasis', 'id': 'rule', 'enabled': true});
    apply({'action': 'equation', 'id': 'rule', 'text': 'A = 5'});
    apply({'action': 'note', 'id': 'rule', 'text': 'Wrong kind'});
    apply({'action': 'emphasis', 'id': 'missing', 'enabled': false});
    apply({'action': 'equation', 'id': 'invalid/id', 'text': 'Invalid ID'});
    expect(items.map((item) => item.id), ['rule', 'note']);
    expect(items.first.text, 'A = 5');
    expect(items.first.emphasized, isTrue);
    apply({'action': 'clear'});
    expect(items, isEmpty);
  });

  test('board item reads protocol values', () {
    final item = BoardItem.fromJson({
      'action': 'triangle',
      'a': 'a=3',
      'b': 'b=4',
      'c': 'c=5',
    });
    expect(item.action, 'triangle');
    expect(item.c, 'c=5');
  });

  testWidgets(
    'whiteboard paints the highlighted triangle beside the equation',
    (tester) async {
      final items = <BoardItem>[];
      applyBoardEvent(items, {
        'version': 1,
        'action': 'triangle',
        'a': '3',
        'b': '4',
        'c': '5',
      });
      applyBoardEvent(items, {
        'version': 1,
        'action': 'highlight',
        'side': 'c',
      });
      applyBoardEvent(items, {
        'version': 1,
        'action': 'equation',
        'text': 'a² + b² = c²',
      });
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(body: Whiteboard(items: items)),
        ),
      );
      final triangle = find.byWidgetPredicate(
        (widget) =>
            widget is CustomPaint &&
            widget.painter is TrianglePainter &&
            (widget.painter as TrianglePainter).highlightedSide == 'c',
      );
      expect(triangle, findsOneWidget);
      expect(find.text('a² + b² = c²'), findsOneWidget);
    },
  );

  test('highlight updates the last triangle in place and clear removes it', () {
    final items = <BoardItem>[];
    applyBoardEvent(items, {
      'version': 1,
      'action': 'triangle',
      'a': '3',
      'b': '4',
      'c': '5',
    });
    applyBoardEvent(items, {
      'version': 1,
      'action': 'equation',
      'text': 'a² + b² = c²',
    });
    applyBoardEvent(items, {'version': 1, 'action': 'highlight', 'side': 'c'});
    expect(items.first.highlightedSide, 'c');
    expect(items.first.c, '5');
    expect(items.last.text, 'a² + b² = c²');
    applyBoardEvent(items, {
      'version': 1,
      'action': 'highlight',
      'side': 'invalid',
    });
    applyBoardEvent(items, {'version': 2, 'action': 'clear'});
    expect(items.length, 2);
    expect(items.first.highlightedSide, 'c');
    applyBoardEvent(items, {'version': 1, 'action': 'clear'});
    expect(items, isEmpty);
  });
}
