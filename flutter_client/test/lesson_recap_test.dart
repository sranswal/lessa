import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lessa/lesson_recap.dart';

void main() {
  for (final scale in [1.0, 2.0, 4.0]) {
    testWidgets('recap keyboard dialog and text scaling $scale', (tester) async {
      await tester.binding.setSurfaceSize(const Size(320, 900));
      addTearDown(() => tester.binding.setSurfaceSize(null));
      await tester.pumpWidget(MaterialApp(home: MediaQuery(
        data: MediaQueryData(textScaler: TextScaler.linear(scale)),
        child: Scaffold(body: SingleChildScrollView(child: LessonRecap(
          recap: const {'excerpts': [{'label': 'You last asked', 'text': 'Why is this a right triangle?'}],
            'checks': [], 'pending_reply': true},
          onContinue: () {},
        ))),
      )));
      expect(tester.takeException(), isNull);
      await tester.ensureVisible(find.text('Quick Recap'));
      await tester.tap(find.text('Quick Recap'));
      await tester.pumpAndSettle();
      expect(find.textContaining('No teacher reply was saved'), findsOneWidget);
      expect(tester.takeException(), isNull);
      await tester.sendKeyEvent(LogicalKeyboardKey.escape);
      await tester.pumpAndSettle();
      expect(find.byType(AlertDialog), findsNothing);
    });
  }
}
