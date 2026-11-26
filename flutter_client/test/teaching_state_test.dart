import 'package:flutter_test/flutter_test.dart';
import 'package:lessa/teaching_state.dart';

void main() {
  const baseline = {
    'type': 'teaching_state',
    'version': 1,
    'topic': 'Slope',
    'level': 'advanced',
    'objective': 'Interpret rise over run.',
    'question': 'How much does y change?',
  };

  test('reads the level, objective and active question', () {
    final teaching = TeachingState.read(baseline)!;
    expect(teaching.topic, 'Slope');
    expect(teaching.level, LearningLevel.advanced);
    expect(teaching.objective, 'Interpret rise over run.');
    expect(teaching.question, 'How much does y change?');
    expect(
      TeachingState.read({...baseline, 'question': null})!.question,
      isNull,
    );
  });

  test('ignores unsupported or malformed snapshots', () {
    for (final invalid in [
      {'version': 2},
      {'level': 'expert'},
      {'topic': ' '},
      {'objective': 42},
      {
        'question': ['a question'],
      },
      {'question': 'x' * 241},
    ]) {
      expect(TeachingState.read({...baseline, ...invalid}), isNull);
    }
  });
}
