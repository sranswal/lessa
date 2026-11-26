enum LearningLevel {
  beginner('Beginner'),
  intermediate('Intermediate'),
  advanced('Advanced');

  const LearningLevel(this.label);
  final String label;
}

enum CheckReaction { correct, incorrect }

class TeachingState {
  const TeachingState(
    this.topic,
    this.level,
    this.objective,
    this.question, {
    this.reaction,
    this.strategy,
  });

  final String topic;
  final LearningLevel level;
  final String? objective;
  final String? question;
  final CheckReaction? reaction;
  final String? strategy;

  static TeachingState? read(Map<String, dynamic> event) {
    if (event['type'] != 'teaching_state' || event['version'] != 1) return null;
    final topic = event['topic'];
    final objective = event['objective'];
    final question = event['question'];
    final level = LearningLevel.values
        .where((value) => value.name == event['level'])
        .firstOrNull;
    bool valid(Object? value) =>
        value is String && value.trim().isNotEmpty && value.runes.length <= 240;

    if (!valid(topic) ||
        level == null ||
        (objective != null && !valid(objective)) ||
        (question != null && !valid(question))) {
      return null;
    }
    return TeachingState(
      topic as String,
      level,
      objective as String?,
      question as String?,
      strategy: event['strategy'] is String
          ? event['strategy'] as String
          : null,
      reaction: switch (event['outcome']) {
        'correct' => CheckReaction.correct,
        'incorrect' => CheckReaction.incorrect,
        _ => null,
      },
    );
  }
}
