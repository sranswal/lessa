import 'package:flutter/material.dart';

/// Saved evidence stays outside the conversation and never requests generation.
class LessonRecap extends StatelessWidget {
  const LessonRecap({super.key, required this.recap, this.onContinue, this.onPractice});
  final Map<String, dynamic> recap;
  final VoidCallback? onContinue;
  final VoidCallback? onPractice;

  List<String> get _details => [
    for (final excerpt in recap['excerpts'] as List)
      '${excerpt['label']}: ${excerpt['text']}',
    if (recap['pending_reply'] == true)
      'No teacher reply was saved for the latest question. You can ask it again.',
    for (final check in recap['checks'] as List)
      'Last lesson check: ${check['question']} — ${check['outcome']}.',
    if (recap['assessment'] case final Map evidence)
      'Related scored evidence: ${evidence['prompt']} — ${evidence['outcome']}.',
    if (recap['recommendation'] case final Map decision)
      'Suggested next step: ${decision['title']}. ${decision['reason']}',
  ];

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      Semantics(container: true, headingLevel: 2, child: const Text('Saved lesson recap')),
      Text(_details.first),
      Wrap(spacing: 8, runSpacing: 8, children: [
        FilledButton(onPressed: onContinue, child: const Text('Continue')),
        OutlinedButton(
          onPressed: () => showDialog<void>(
            context: context,
            builder: (context) => AlertDialog(
              title: const Text('Quick Recap'),
              scrollable: true,
              content: SizedBox(width: 480, child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                spacing: 12,
                children: [for (final detail in _details) Text(detail)],
              )),
              actions: [TextButton(
                onPressed: () => Navigator.pop(context),
                child: const Text('Close recap'),
              )],
            ),
          ),
          child: const Text('Quick Recap'),
        ),
        if (onPractice != null)
          OutlinedButton(onPressed: onPractice, child: const Text('Practice')),
      ]),
      const SizedBox(height: 12),
    ],
  );
}
