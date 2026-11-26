import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lessa/board_drawing.dart';
import 'package:lessa/whiteboard.dart';

void main() {
  test('linear plots are clipped at the exact graph coordinates', () {
    expect(clipLinearPlot(2, 1), (const Offset(-3, -5), const Offset(2, 5)));
    expect(clipLinearPlot(-2, 1), (const Offset(-2, 5), const Offset(3, -5)));
    expect(clipLinearPlot(0, 1), (const Offset(-8, 1), const Offset(8, 1)));
    expect(clipLinearPlot(0, 6), isNull);
  });

  test('viewport maintains equal scales and positive y points up', () {
    for (final size in [const Size(700, 400), const Size(300, 410)]) {
      final viewport = DrawingViewport(size);
      final origin = viewport.project(Offset.zero);
      expect(
        viewport.project(const Offset(1, 0)).dx - origin.dx,
        closeTo(viewport.scale, 1e-10),
      );
      expect(
        origin.dy - viewport.project(const Offset(0, 1)).dy,
        closeTo(viewport.scale, 1e-10),
      );
    }
  });

  test(
    'draw updates preserve order and emphasis, ignoring malformed and stale messages',
    () {
      final items = <BoardItem>[];
      final revision = BoardRevision();
      void apply(int rev, Map<String, dynamic> event) => applyBoardEvent(
        items,
        {'version': 1, 'revision': rev, ...event},
        revision: revision,
      );
      void plot(int rev, Object slope) => apply(rev, {
        'action': 'draw',
        'id': 'rule',
        'element': {'kind': 'linear_plot', 'slope': slope, 'intercept': 1},
      });
      apply(1, {
        'action': 'draw',
        'id': 'axes',
        'element': {'kind': 'axes'},
      });
      plot(2, 2);
      apply(3, {'action': 'emphasis', 'id': 'rule', 'enabled': true});
      plot(4, -2);
      plot(3, 4);
      plot(4, 4);
      plot(5, 'invalid');
      apply(6, {
        'action': 'draw',
        'id': 'rule',
        'element': {'kind': 'axes'},
      });
      expect(items.map((item) => item.id), ['axes', 'rule']);
      expect(items.last.drawing!.number('slope'), -2);
      expect(items.last.emphasized, isTrue);
      apply(7, {'action': 'remove', 'id': 'rule'});
      plot(6, 2);
      expect(items.single.id, 'axes');
      apply(8, {'action': 'clear'});
      expect(items, isEmpty);
    },
  );

  test('restored board rejects stale events and accepts new revisions', () {
    final items = <BoardItem>[];
    final revision = BoardRevision();
    restoreBoardDocument(items, revision, {
      'revision': 42,
      'events': [
        {'version': 1, 'revision': 41, 'action': 'clear'},
        {
          'version': 1,
          'revision': 42,
          'action': 'draw',
          'id': 'axes',
          'element': {'kind': 'axes'},
        },
      ],
    });
    applyBoardEvent(items, {
      'version': 1,
      'revision': 42,
      'action': 'clear',
    }, revision: revision);
    expect(items.single.id, 'axes');
    applyBoardEvent(items, {
      'version': 1,
      'revision': 43,
      'action': 'emphasis',
      'id': 'axes',
      'enabled': true,
    }, revision: revision);
    expect(items.single.emphasized, isTrue);
  });

  testWidgets('a resized board keeps the same figure and stable IDs', (
    tester,
  ) async {
    final items = <BoardItem>[];
    applyBoardEvent(items, {
      'version': 1,
      'action': 'draw',
      'id': 'path',
      'element': {'kind': 'arrow', 'x': 0, 'y': 0, 'x2': 4, 'y2': 0},
    });
    Future<void> render(double width) => tester.pumpWidget(
      MaterialApp(
        home: Scaffold(
          body: Align(
            alignment: Alignment.topLeft,
            child: SizedBox(
              width: width,
              child: Whiteboard(items: items),
            ),
          ),
        ),
      ),
    );
    await render(720);
    expect(find.byType(CustomPaint), findsWidgets);
    await render(285);
    final scene = find.byWidgetPredicate(
      (widget) =>
          widget is CustomPaint && widget.painter is BoardDrawingPainter,
    );
    expect(scene, findsOneWidget);
    expect(items.single.id, 'path');
    expect(tester.takeException(), isNull);
  });
}
