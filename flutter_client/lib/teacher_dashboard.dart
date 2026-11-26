import 'package:flutter/material.dart';

import 'adaptive_workspace.dart' show rows;
import 'lessa_theme.dart';
import 'workspace_api.dart';

String _percent(Object? value) => value == null ? 'Unassessed' : '$value%';

class TeacherDashboard extends StatelessWidget {
  const TeacherDashboard({super.key, required this.data});
  final Json data;

  @override
  Widget build(BuildContext context) {
    final students = rows(data['roster']);
    final average = data['class_average'];
    final assessed = students
        .where((student) => student['mastery'] != null)
        .length;
    final gaps = <Json>[
      for (final concept in rows(data['concepts']))
        {
          'title': concept['title'],
          'weak': students
              .expand((student) => rows(student['concepts']))
              .where((row) => row['id'] == concept['id'] && row['weak'] == 1)
              .length,
        },
    ]..sort((a, b) => (b['weak'] as int).compareTo(a['weak'] as int));
    final attention = gaps.where((gap) => gap['weak'] != 0).toList();
    final theme = Theme.of(context).textTheme;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: 24,
      children: [
        Container(
          padding: const EdgeInsets.all(26),
          decoration: BoxDecoration(
            gradient: brandGradient,
            borderRadius: BorderRadius.circular(24),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            spacing: 10,
            children: [
              const Text(
                'Teacher workspace',
                style: TextStyle(color: brandPurple),
              ),
              Text('Class 10 Mathematics', style: theme.headlineMedium),
              const Text(
                'Class overview · Demo classroom',
                style: TextStyle(color: brandMuted),
              ),
            ],
          ),
        ),
        _CardGrid(
          children: [
            _Metric(
              icon: Icons.groups_outlined,
              label: 'Students',
              value: '${students.length}',
            ),
            _Metric(
              icon: Icons.insights_outlined,
              label: 'Average mastery',
              value: _percent(average),
            ),
            _Metric(
              icon: Icons.fact_check_outlined,
              label: 'Students assessed',
              value: '$assessed of ${students.length}',
            ),
          ],
        ),
        _Panel(
          title: 'Concepts needing attention',
          child: attention.isEmpty
              ? const Text('No weak concepts in the assessed work.')
              : _PagedRows(
                  key: const ValueKey('class-gaps'),
                  count: attention.length,
                  pageSize: 3,
                  item: (index) {
                    final gap = attention[index];
                    final weak = gap['weak'];
                    return ListTile(
                      contentPadding: EdgeInsets.zero,
                      leading: const Icon(
                        Icons.flag_outlined,
                        color: brandWarning,
                      ),
                      title: Text('${gap['title']}'),
                      trailing: Text(
                        '$weak ${weak == 1 ? 'student' : 'students'}',
                      ),
                    );
                  },
                ),
        ),
        Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          spacing: 10,
          children: [
            Text('Students', style: theme.titleLarge),
            _PagedRows(
              count: students.length,
              pageSize: 6,
              grid: true,
              item: (index) {
                final student = students[index];
                final name = student['name'] as String;
                final initials = name
                    .split(' ')
                    .where((part) => part.isNotEmpty)
                    .take(2)
                    .map((part) => part[0])
                    .join();
                return Card(
                  margin: EdgeInsets.zero,
                  clipBehavior: Clip.antiAlias,
                  child: InkWell(
                    onTap: () => Navigator.of(context).push<void>(
                      MaterialPageRoute(
                        builder: (context) => _StudentProgress(
                          student: student,
                          average: average,
                          assessmentAverage: assessed == 0
                              ? null
                              : (students.fold<int>(
                                          0,
                                          (sum, row) =>
                                              sum + (row['assessed'] as int),
                                        ) /
                                        assessed)
                                    .toStringAsFixed(1),
                        ),
                      ),
                    ),
                    child: Padding(
                      padding: const EdgeInsets.all(16),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        spacing: 12,
                        children: [
                          Row(
                            spacing: 10,
                            children: [
                              CircleAvatar(
                                backgroundColor: brandMist,
                                foregroundColor: brandPurple,
                                child: Text(initials),
                              ),
                              Expanded(
                                child: Text(name, style: theme.titleMedium),
                              ),
                              const Icon(
                                Icons.chevron_right,
                                color: brandMuted,
                              ),
                            ],
                          ),
                          _MasteryBar(value: student['mastery']),
                          Text(
                            '${student['assessed']} concepts assessed',
                            style: theme.bodySmall,
                          ),
                        ],
                      ),
                    ),
                  ),
                );
              },
            ),
          ],
        ),
      ],
    );
  }
}

class _StudentProgress extends StatefulWidget {
  const _StudentProgress({
    required this.student,
    required this.average,
    required this.assessmentAverage,
  });
  final Json student;
  final Object? average;
  final String? assessmentAverage;

  @override
  State<_StudentProgress> createState() => _StudentProgressState();
}

class _StudentProgressState extends State<_StudentProgress> {
  String? _chapter;

  @override
  Widget build(BuildContext context) {
    final student = widget.student;
    final chapters = rows(student['chapters']);
    final concepts = rows(student['concepts']);
    final performance = rows(student['performance']);
    final misconceptions = rows(student['misconceptions']);
    final visible =
        concepts
            .where(
              (concept) =>
                  _chapter == null || concept['chapter_id'] == _chapter,
            )
            .toList()
          ..sort((a, b) => (b['weak'] as int).compareTo(a['weak'] as int));
    final focus = concepts.where((concept) => concept['weak'] == 1).firstOrNull;
    return Scaffold(
      appBar: AppBar(title: Text('${student['name']}')),
      body: Align(
        alignment: Alignment.topCenter,
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 1080),
          child: ListView(
            padding: const EdgeInsets.all(24),
            children: [
              Text(
                'Mathematics progress',
                style: Theme.of(context).textTheme.headlineMedium,
              ),
              const SizedBox(height: 18),
              _CardGrid(
                children: [
                  _Metric(
                    icon: Icons.insights_outlined,
                    label: 'Student mastery',
                    value: _percent(student['mastery']),
                  ),
                  _Metric(
                    icon: Icons.groups_outlined,
                    label: 'Class average mastery',
                    value: _percent(widget.average),
                  ),
                  _Metric(
                    icon: Icons.fact_check_outlined,
                    label: 'Concepts assessed',
                    value: '${student['assessed']}',
                    detail: widget.assessmentAverage == null
                        ? null
                        : 'Class average: ${widget.assessmentAverage}',
                  ),
                ],
              ),
              const SizedBox(height: 20),
              _Panel(
                title: 'Suggested next step',
                child: Text(
                  focus == null
                      ? student['mastery'] == null
                            ? 'Start with a diagnostic to establish a baseline.'
                            : 'Assess another concept to broaden the evidence.'
                      : 'Review ${focus['title']} and check understanding with a follow-up question.',
                ),
              ),
              const SizedBox(height: 16),
              _Panel(
                title: 'Assessment outcomes',
                child: performance.isEmpty
                    ? const Text('No assessment attempts recorded.')
                    : Wrap(
                        spacing: 8,
                        runSpacing: 8,
                        children: [
                          for (final row in performance)
                            Chip(
                              label: Text("${row['count']} ${row['outcome']}"),
                            ),
                        ],
                      ),
              ),
              if (misconceptions.isNotEmpty) ...[
                const SizedBox(height: 16),
                _Panel(
                  title: 'Unresolved misconceptions',
                  child: _PagedRows(
                    count: misconceptions.length,
                    pageSize: 4,
                    item: (index) => ListTile(
                      title: Text("${misconceptions[index]['label']}"),
                      trailing: Text("${misconceptions[index]['count']}"),
                    ),
                  ),
                ),
              ],
              const SizedBox(height: 16),
              _Panel(
                title: 'Chapter progress',
                child: _PagedRows(
                  count: chapters.length,
                  pageSize: 4,
                  item: (index) {
                    final chapter = chapters[index];
                    final id = chapter['id'] as String;
                    return ListTile(
                      contentPadding: EdgeInsets.zero,
                      selected: _chapter == id,
                      title: Text('${chapter['title']}'),
                      subtitle: Text(
                        "${chapter['assessed']} of ${chapter['concepts']} assessed · ${chapter['weak']} weak",
                      ),
                      trailing: const Icon(Icons.filter_alt_outlined),
                      onTap: () =>
                          setState(() => _chapter = _chapter == id ? null : id),
                    );
                  },
                ),
              ),
              const SizedBox(height: 16),
              _Panel(
                title: 'Concept progress',
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  spacing: 8,
                  children: [
                    DropdownButtonFormField<String>(
                      initialValue: _chapter ?? '',
                      key: ValueKey(_chapter),
                      isExpanded: true,
                      decoration: const InputDecoration(labelText: 'Chapter'),
                      items: [
                        const DropdownMenuItem(
                          value: '',
                          child: Text('All chapters'),
                        ),
                        for (final chapter in chapters)
                          DropdownMenuItem(
                            value: chapter['id'] as String,
                            child: Text(
                              '${chapter['title']}',
                              overflow: TextOverflow.ellipsis,
                            ),
                          ),
                      ],
                      onChanged: (value) =>
                          setState(() => _chapter = value == '' ? null : value),
                    ),
                    _PagedRows(
                      key: ValueKey('concepts-$_chapter'),
                      count: visible.length,
                      pageSize: 5,
                      item: (index) {
                        final concept = visible[index];
                        return ListTile(
                          contentPadding: EdgeInsets.zero,
                          title: Text('${concept['title']}'),
                          subtitle: concept['weak'] == 1
                              ? const Text('Needs practice')
                              : null,
                          trailing: Text(_percent(concept['estimate'])),
                        );
                      },
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _CardGrid extends StatelessWidget {
  const _CardGrid({required this.children});
  final List<Widget> children;

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, constraints) {
      final columns = constraints.maxWidth >= 780
          ? 3
          : constraints.maxWidth >= 520
          ? 2
          : 1;
      final width = (constraints.maxWidth - (columns - 1) * 12) / columns;
      return Wrap(
        spacing: 12,
        runSpacing: 12,
        children: [
          for (final child in children) SizedBox(width: width, child: child),
        ],
      );
    },
  );
}

class _PagedRows extends StatefulWidget {
  const _PagedRows({
    super.key,
    required this.count,
    required this.pageSize,
    required this.item,
    this.grid = false,
  });
  final int count;
  final int pageSize;
  final Widget Function(int index) item;
  final bool grid;

  @override
  State<_PagedRows> createState() => _PagedRowsState();
}

class _PagedRowsState extends State<_PagedRows> {
  int _page = 0;

  @override
  Widget build(BuildContext context) {
    if (widget.count == 0) return const Text('No records to show.');
    final pages = (widget.count + widget.pageSize - 1) ~/ widget.pageSize;
    final page = _page.clamp(0, pages - 1);
    final start = page * widget.pageSize;
    final end = (start + widget.pageSize).clamp(0, widget.count);
    final items = [
      for (var index = start; index < end; index++) widget.item(index),
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (widget.grid) _CardGrid(children: items) else ...items,
        if (pages > 1)
          Row(
            mainAxisAlignment: MainAxisAlignment.end,
            children: [
              Text('${start + 1}–$end of ${widget.count}'),
              IconButton(
                tooltip: 'Previous page',
                onPressed: page == 0
                    ? null
                    : () => setState(() => _page = page - 1),
                icon: const Icon(Icons.chevron_left),
              ),
              IconButton(
                tooltip: 'Next page',
                onPressed: page + 1 == pages
                    ? null
                    : () => setState(() => _page = page + 1),
                icon: const Icon(Icons.chevron_right),
              ),
            ],
          ),
      ],
    );
  }
}

class _Metric extends StatelessWidget {
  const _Metric({
    required this.icon,
    required this.label,
    required this.value,
    this.detail,
  });
  final IconData icon;
  final String label;
  final String value;
  final String? detail;

  @override
  Widget build(BuildContext context) => _Panel(
    title: label,
    icon: icon,
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(value, style: Theme.of(context).textTheme.headlineSmall),
        if (detail != null)
          Text(detail!, style: Theme.of(context).textTheme.bodySmall),
      ],
    ),
  );
}

class _Panel extends StatelessWidget {
  const _Panel({required this.title, required this.child, this.icon});
  final String title;
  final Widget child;
  final IconData? icon;

  @override
  Widget build(BuildContext context) => Card(
    margin: EdgeInsets.zero,
    child: Padding(
      padding: const EdgeInsets.all(18),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        spacing: 8,
        children: [
          Row(
            spacing: 8,
            children: [
              if (icon != null) Icon(icon, size: 20, color: brandPurple),
              Expanded(
                child: Text(
                  title,
                  style: Theme.of(context).textTheme.titleMedium,
                ),
              ),
            ],
          ),
          child,
        ],
      ),
    ),
  );
}

class _MasteryBar extends StatelessWidget {
  const _MasteryBar({required this.value});
  final Object? value;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    spacing: 5,
    children: [
      Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          const Text('Mastery'),
          Text(
            _percent(value),
            style: const TextStyle(fontWeight: FontWeight.w700),
          ),
        ],
      ),
      if (value case final num mastery)
        LinearProgressIndicator(
          value: mastery / 100,
          minHeight: 6,
          borderRadius: BorderRadius.circular(6),
          semanticsLabel: 'Mastery',
        ),
    ],
  );
}
