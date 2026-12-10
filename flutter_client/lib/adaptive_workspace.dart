import 'package:flutter/material.dart';
import 'lessa_theme.dart';
import 'workspace_api.dart';

List<Json> rows(Object? value) => (value as List? ?? []).cast<Json>();

String categoryLabel(Object? category) => switch (category) {
  'visual_length' => 'Judged by appearance',
  'perpendicular_side' => 'Confused a leg with the hypotenuse',
  'formula_application' => 'Used the wrong side relationship',
  'arithmetic' => 'Arithmetic slip after a sound setup',
  'rise_run' => 'Mixed up rise and run',
  _ => '',
};

String masteryLabel(Json concept) => switch (concept['status']) {
  'mastered' => 'Demonstrated understanding',
  'developing' => 'Developing understanding',
  'weak' => 'Needs practice',
  _ =>
    (concept['attempts'] as int? ?? 0) > 0
        ? 'Attempted · more evidence needed'
        : 'Not yet assessed',
};

Color _stateColor(Json concept) => switch (concept['status']) {
  'mastered' => brandSuccess,
  'developing' => brandPurple,
  'weak' => brandWarning,
  _ => brandMuted,
};

String recommendationButtonLabel(Json recommendation) =>
    switch (recommendation['activity']) {
      'targeted' => 'Practice this concept',
      'review' => 'Start revision',
      _ => 'Open recommended lesson',
    };

class AdaptiveOverview extends StatelessWidget {
  const AdaptiveOverview({
    super.key,
    required this.data,
    required this.onDiagnostic,
    required this.onRecommendation,
    required this.onAssessment,
    this.showGraph = false,
    this.progressKey,
    this.practiceKey,
  });
  final Json data;
  final VoidCallback? onDiagnostic;
  final ValueChanged<Json>? onRecommendation;
  final void Function(String, String)? onAssessment;
  final bool showGraph;
  final Key? progressKey;
  final Key? practiceKey;

  @override
  Widget build(BuildContext context) {
    final concepts = rows(data['concepts']);
    final assessed = concepts.where((c) => c['estimate'] != null).toList();
    final weak = concepts.where((c) => c['status'] == 'weak').toList();
    final mastery = assessed.where((c) => c['status'] == 'mastered').length;
    final due = concepts.where((c) => c['due_on'] is String).toList()
      ..sort(
        (a, b) => (a['due_on'] as String).compareTo(b['due_on'] as String),
      );
    final today = data['today'] as String;
    final recommendation = data['recommendation'] as Json?;
    final learningProgress = concepts.isEmpty
        ? 0.0
        : assessed.length / concepts.length;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: 14,
      children: [
        _SectionCard(
          key: progressKey,
          title: 'Mathematics learning progress',
          children: [
            Text(
              [
                assessed.length,
                'of',
                concepts.length,
                'concepts assessed ·',
                mastery,
                'with demonstrated understanding',
              ].join(' '),
            ),
            const Text('Coverage of tracked Class 10 Mathematics concepts'),
            LinearProgressIndicator(value: learningProgress),
            if (assessed.isEmpty)
              const Text(
                'Complete a diagnostic or concept quiz to see progress here.',
              )
            else
              const Text(
                'Concept status is a learning estimate based on saved '
                'answers and checks. It can change as you practice.',
              ),
            if (mastery > 0)
              Text(
                'Demonstrated strengths · ${assessed.where((c) => c['status'] == 'mastered').map((c) => c['title']).join(', ')}',
              ),
            if (weak.isNotEmpty)
              Text(
                [
                  'Needs reinforcement:',
                  weak.map((c) => c['title']).join(', '),
                ].join(' '),
              ),
            if (data['diagnostic'] != 'completed')
              Align(
                alignment: Alignment.centerLeft,
                child: FilledButton.tonalIcon(
                  onPressed: onDiagnostic,
                  icon: const Icon(Icons.assignment_outlined),
                  label: Text(
                    data['diagnostic'] == 'open'
                        ? 'Continue diagnostic'
                        : 'Start diagnostic',
                  ),
                ),
              ),
          ],
        ),
        _SectionCard(
          title: 'Recommended next activity',
          children: [
            if (recommendation == null)
              const Text(
                'Open a Mathematics concept or complete a diagnostic '
                'to get a suggested next step.',
              )
            else ...[
              Text(
                [recommendation['title'], recommendation['action']].join(' · '),
              ),
              Text(recommendation['reason'] as String),
              Align(
                alignment: Alignment.centerLeft,
                child: FilledButton.tonalIcon(
                  key: practiceKey,
                  onPressed: onRecommendation == null
                      ? null
                      : () => onRecommendation!(recommendation),
                  icon: const Icon(Icons.arrow_forward),
                  label: Text(recommendationButtonLabel(recommendation)),
                ),
              ),
            ],
          ],
        ),
        if (showGraph)
          _SectionCard(
            title: 'Concept graph',
            children: [
              const Text(
                'Build from the foundations below. Each card lists its prerequisites.',
              ),
              ConceptGraph(concepts: concepts, onAssessment: onAssessment),
            ],
          ),
        _SectionCard(
          title: 'Spaced reviews',
          children: [
            Text(
              [
                due
                    .where((c) => (c['due_on'] as String).compareTo(today) <= 0)
                    .length,
                'due today',
                '·',
                due
                    .where((c) => (c['due_on'] as String).compareTo(today) > 0)
                    .length,
                'upcoming',
              ].join(' '),
            ),
            if (due.isEmpty)
              const Text('Reviews appear after you answer a scored question.'),
            for (final concept in due.take(8))
              ListTile(
                contentPadding: EdgeInsets.zero,
                leading: Icon(
                  (concept['due_on'] as String).compareTo(today) <= 0
                      ? Icons.event_available
                      : Icons.schedule,
                ),
                title: Text(concept['title'] as String),
                subtitle: Text(
                  MaterialLocalizations.of(context).formatMediumDate(
                    DateTime.parse(concept['due_on'] as String),
                  ),
                ),
                trailing: TextButton(
                  onPressed: onAssessment == null
                      ? null
                      : () => onAssessment!('review', concept['id'] as String),
                  child: const Text('Review'),
                ),
              ),
          ],
        ),
      ],
    );
  }
}

class ConceptGraph extends StatelessWidget {
  const ConceptGraph({
    super.key,
    required this.concepts,
    required this.onAssessment,
    this.prerequisiteConcepts,
  });
  final List<Json> concepts;
  final List<Json>? prerequisiteConcepts;
  final void Function(String, String)? onAssessment;

  @override
  Widget build(BuildContext context) {
    if (concepts.isEmpty) return const Text('No concepts available yet.');
    final byId = {for (final c in prerequisiteConcepts ?? concepts) c['id']: c};
    final ids = {for (final c in byId.values) c['id']: c['title']};
    final layers = <String, int>{};
    int depth(Json concept) => layers.putIfAbsent(concept['id'] as String, () {
      final parents = concept['prerequisites'] as List;
      var layer = 0;
      for (final parent in parents) {
        final next = switch (byId[parent]) {
          final Json item => 1 + depth(item),
          _ => 0,
        };
        if (next > layer) layer = next;
      }
      return layer;
    });
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: 10,
      children: [
        for (
          var layer = 0;
          layer <= concepts.map(depth).reduce((a, b) => a > b ? a : b);
          layer++
        ) ...[
          if (layer > 0)
            const Align(
              alignment: Alignment.center,
              child: Icon(Icons.arrow_downward, size: 20, color: brandPurple),
            ),
          Wrap(
            alignment: WrapAlignment.center,
            spacing: 10,
            runSpacing: 10,
            children: [
              for (final concept in concepts.where((c) => depth(c) == layer))
                SizedBox(
                  width: 220,
                  child: Card(
                    margin: EdgeInsets.zero,
                    child: Padding(
                      padding: const EdgeInsets.all(12),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        spacing: 4,
                        children: [
                          Text(
                            concept['title'] as String,
                            style: Theme.of(context).textTheme.titleSmall,
                          ),
                          Text(
                            [
                              masteryLabel(concept),
                              if (concept['estimate'] != null)
                                [concept['estimate'], '%'].join(),
                            ].join(' · '),
                            style: TextStyle(
                              color: _stateColor(concept),
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                          if (concept['estimate'] case final int estimate)
                            LinearProgressIndicator(
                              value: estimate / 100,
                              color: _stateColor(concept),
                              semanticsLabel: 'Mastery estimate',
                            ),
                          Text(concept['description'] as String),
                          if ((concept['prerequisites'] as List).isNotEmpty)
                            Text(
                              [
                                'After',
                                (concept['prerequisites'] as List)
                                    .map((id) => ids[id])
                                    .join(', '),
                              ].join(' '),
                            ),
                          if (onAssessment != null)
                            TextButton(
                              onPressed: () => onAssessment!(
                                'practice',
                                concept['id'] as String,
                              ),
                              child: const Text('Practice'),
                            ),
                        ],
                      ),
                    ),
                  ),
                ),
            ],
          ),
        ],
      ],
    );
  }
}

class TeacherInsights extends StatelessWidget {
  const TeacherInsights({super.key, required this.data});
  final Json data;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    spacing: 14,
    children: [
      Text(
        'Teacher insights',
        style: Theme.of(context).textTheme.headlineMedium,
      ),
      Text(
        [
          data['learners'],
          'learner represented in this local workspace',
        ].join(' '),
      ),
      _SectionCard(
        title: 'Chapter gaps',
        children: [
          for (final chapter in rows(data['chapters']))
            ListTile(
              title: Text(chapter['title'] as String),
              subtitle: Text(
                "${chapter['assessed']} of ${chapter['concepts']} assessed",
              ),
              trailing: Text("${chapter['weak']} weak"),
            ),
        ],
      ),
      _SectionCard(
        title: 'Assessment performance',
        children: [
          if (rows(data['performance']).isEmpty)
            const Text('No assessment evidence yet.'),
          for (final row in rows(data['performance']))
            ListTile(
              contentPadding: EdgeInsets.zero,
              leading: LessaBadge(
                row['outcome'] == 'correct'
                    ? Icons.check_rounded
                    : Icons.fact_check_outlined,
              ),
              title: Text(row['outcome'] as String),
              trailing: Text(
                '${row['count']}',
                style: Theme.of(context).textTheme.headlineSmall,
              ),
            ),
        ],
      ),
      _SectionCard(
        title: 'Unresolved misconceptions',
        children: [
          if (rows(data['misconceptions']).isEmpty)
            const Text('No unresolved misconception has been identified.'),
          for (final row in rows(data['misconceptions']))
            Text([row['label'], '·', row['count']].join(' ')),
        ],
      ),
      _SectionCard(
        title: 'Concept understanding and gaps',
        children: [
          for (final row in rows(data['concepts']))
            ListTile(
              contentPadding: EdgeInsets.zero,
              title: Text(row['title'] as String),
              subtitle: Text(
                row['weak'] == 1
                    ? 'Needs intervention'
                    : row['assessed'] == 0
                    ? 'Evidence gap · not yet assessed'
                    : 'Assessed',
              ),
              trailing: row['estimate'] == null
                  ? null
                  : Text([row['estimate'], '%'].join()),
            ),
        ],
      ),
    ],
  );
}

class _SectionCard extends StatelessWidget {
  const _SectionCard({super.key, required this.title, required this.children});
  final String title;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) => Card(
    margin: EdgeInsets.zero,
    child: Padding(
      padding: const EdgeInsets.all(spaceLarge),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        spacing: 9,
        children: [
          Semantics(
            header: true,
            child: Text(title, style: Theme.of(context).textTheme.titleLarge),
          ),
          ...children,
        ],
      ),
    ),
  );
}

class AssessmentPage extends StatefulWidget {
  const AssessmentPage({
    super.key,
    required this.api,
    required this.assessment,
  });
  final WorkspaceApi api;
  final Json assessment;
  @override
  State<AssessmentPage> createState() => _AssessmentPageState();
}

class _AssessmentPageState extends State<AssessmentPage> {
  late final _questions = rows(widget.assessment['questions']);
  late final _answers = [for (final _ in _questions) TextEditingController()];
  late final _reasons = [for (final _ in _questions) TextEditingController()];
  int _index = 0;
  bool _busy = false;
  String? _error;
  late Json? _result = widget.assessment['state'] == 'completed'
      ? widget.assessment
      : null;

  String get _id => widget.assessment['id'] as String;
  bool get _diagnostic => widget.assessment['kind'] == 'diagnostic';
  String get _title => switch (widget.assessment['kind']) {
    'diagnostic' || 'subject_diagnostic' => 'Mathematics diagnostic',
    'chapter_diagnostic' => 'Chapter diagnostic',
    'chapter_quiz' => 'Chapter quiz',
    'concept_quiz' => 'Concept quiz',
    'review' => 'Concept review',
    _ => 'Concept practice',
  };

  @override
  void dispose() {
    for (final controller in [..._answers, ..._reasons]) {
      controller.dispose();
    }
    super.dispose();
  }

  Future<void> _next() async {
    if (_answers[_index].text.trim().isEmpty) {
      setState(() => _error = 'Enter an answer to continue.');
      return;
    }
    if (_index < _questions.length - 1) {
      setState(() {
        _index++;
        _error = null;
      });
      return;
    }
    await _run(() async {
      final value = await widget.api.submitAssessment(_id, [
        for (var i = 0; i < _questions.length; i++)
          {
            'id': _questions[i]['id'],
            'answer': _answers[i].text,
            'reasoning': _reasons[i].text,
          },
      ]);
      if (mounted) setState(() => _result = value);
    });
  }

  Future<void> _run(Future<void> Function() action) async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await action();
    } catch (error) {
      if (mounted) setState(() => _error = error.toString());
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final result = _result;
    return Scaffold(
      appBar: AppBar(title: Text(_title)),
      body: Center(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 680),
            child: result == null ? _question() : _summary(result),
          ),
        ),
      ),
    );
  }

  Widget _question() => _SectionCard(
    title:
        (widget.assessment['target'] as Json?)?['title'] as String? ??
        [_index + 1, 'of', _questions.length].join(' '),
    children: [
      Text('Question ${_index + 1} of ${_questions.length}',
        style: Theme.of(context).textTheme.labelLarge),
      const Text('Take your time. Add your reasoning if you can; it helps explain your answer.'),
      if (widget.assessment['target'] case final Json target) ...[
        Wrap(
          spacing: 8,
          children: [
            Chip(
              label: Text(switch (_questions[_index]['difficulty']) {
                1 => 'Foundations',
                2 => 'Intermediate',
                _ => 'Challenge',
              }),
            ),
            Chip(
              label: Text(
                _questions[_index]['source'] == 'gemini'
                    ? 'Personalized question'
                    : 'Curriculum question',
              ),
            ),
          ],
        ),
        Text(_questions[_index]['objective'] as String),
        Text(target['reason'] as String),
      ] else if (_questions.length > 1)
        LinearProgressIndicator(value: (_index + 1) / _questions.length),
      const SizedBox(height: 8),
      Text(
        _questions[_index]['prompt'] as String,
        style: Theme.of(context).textTheme.headlineSmall,
      ),
      if (_questions[_index]['options'] case final List options)
        Wrap(
          spacing: 8,
          children: [
            for (final option in options.cast<String>())
              ChoiceChip(
                label: Text(option),
                selected: _answers[_index].text == option,
                onSelected: _busy
                    ? null
                    : (_) => setState(() => _answers[_index].text = option),
              ),
          ],
        )
      else
        TextField(
          key: ValueKey('answer-$_index'),
          controller: _answers[_index],
          maxLength: 300,
          enabled: !_busy,
          decoration: const InputDecoration(labelText: 'Your answer'),
        ),
      TextField(
        key: ValueKey('reason-$_index'),
        controller: _reasons[_index],
        maxLength: 600,
        maxLines: 3,
        enabled: !_busy,
        decoration: const InputDecoration(
          labelText: 'How did you decide? (Optional)',
        ),
      ),
      if (_error != null)
        Semantics(liveRegion: true, child: Text(
          _error!,
          style: TextStyle(color: Theme.of(context).colorScheme.error),
        )),
      if (_busy) const LinearProgressIndicator(semanticsLabel: 'Saving your answer'),
      Wrap(
        spacing: 10,
        runSpacing: 8,
        children: [
          FilledButton(
            onPressed: _busy ? null : _next,
            child: Text(
              _index + 1 == _questions.length ? 'See results' : 'Next question',
            ),
          ),
          if (_index > 0)
            TextButton(
              onPressed: _busy
                  ? null
                  : () => setState(() {
                      _index--;
                      _error = null;
                    }),
              child: const Text('Previous question'),
            ),
          if (_diagnostic)
            TextButton(
              onPressed: _busy
                  ? null
                  : () => _run(() async {
                      await widget.api.skipAssessment(_id);
                      if (mounted) Navigator.pop(context);
                    }),
              child: const Text('Skip diagnostic'),
            ),
        ],
      ),
    ],
  );

  Widget _summary(Json result) {
    final recommendation = result['recommendation'] as Json;
    final concepts = {
      for (final concept in rows(result['concepts'])) concept['id']: concept,
    };
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: 14,
      children: [
        _SectionCard(
          title: _diagnostic ? 'Your starting point' : 'Practice results',
          children: [
            Text(
              recommendation['title'] as String,
              style: Theme.of(context).textTheme.titleMedium,
            ),
            Text(recommendation['reason'] as String),
            Wrap(
              spacing: 10,
              children: [
                FilledButton(
                  onPressed: () => Navigator.pop(context, recommendation),
                  child: Text(recommendationButtonLabel(recommendation)),
                ),
                TextButton(
                  onPressed: () => Navigator.pop(context),
                  child: const Text('Back to workspace'),
                ),
              ],
            ),
          ],
        ),
        for (final attempt in rows(result['attempts']))
          _SectionCard(
            title: attempt['prompt'] as String,
            children: [
              Row(
                children: [
                  Icon(
                    attempt['outcome'] == 'correct'
                        ? Icons.check_circle_outline
                        : Icons.info_outline,
                    color: attempt['outcome'] == 'correct'
                        ? brandSuccess
                        : brandWarning,
                  ),
                  const SizedBox(width: spaceSmall),
                  Expanded(
                    child: Text(
                      'Your answer: ${attempt['answer']} · ${attempt['outcome']}',
                    ),
                  ),
                ],
              ),
              if (attempt['category'] != null)
                Text(categoryLabel(attempt['category'])),
              Text(attempt['explanation'] as String),
              if (attempt['outcome'] == 'incorrect')
                TextButton.icon(
                  onPressed: () => Navigator.pop(context, {
                    'concept_id': attempt['concept_id'],
                    'activity': 'lesson',
                    'draft':
                        "Please explain this mistake visually. Question: ${attempt['prompt']} My answer: ${attempt['answer']}",
                  }),
                  icon: const Icon(Icons.draw_outlined),
                  label: const Text('Explain with Lessa'),
                ),
              if (concepts[attempt['concept_id']] case final concept?)
                Text(
                  concept['estimate'] == null
                      ? 'Mastery still unknown'
                      : [
                          'Mastery estimate:',
                          concept['estimate'],
                          '%',
                        ].join(' '),
                ),
            ],
          ),
      ],
    );
  }
}
