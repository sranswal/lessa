import 'package:flutter/material.dart';
import 'workspace_api.dart';
import 'adaptive_workspace.dart';

import 'lessa_theme.dart';
import 'product_tour.dart';
import 'teacher_dashboard.dart';
import 'teacher_studio.dart';

class LessaMark extends StatelessWidget {
  const LessaMark({super.key, this.width = 176});
  final double width;
  @override
  Widget build(BuildContext context) => Image.asset(
    'assets/lessa-logo.png',
    width: width,
    fit: BoxFit.contain,
    semanticLabel: 'Lessa. Where learning comes alive.',
  );
}

typedef LessonBuilder =
    Widget Function(WorkspaceApi api, Json thread, bool voiceCheck);

class WorkspaceHome extends StatefulWidget {
  const WorkspaceHome({
    super.key,
    required this.api,
    required this.lessonBuilder,
  });
  final WorkspaceApi api;
  final LessonBuilder lessonBuilder;
  @override
  State<WorkspaceHome> createState() => _WorkspaceHomeState();
}

class _WorkspaceHomeState extends State<WorkspaceHome> {
  Json? _student;
  Json? _learning;
  Json? _insights;
  List<Json> _catalog = [];
  List<Json> _threads = [];
  String? _error;
  bool _busy = false;
  bool _identityConfigured = false;
  String _page = 'Subjects';
  String? _selectedSubjectId;
  bool _showCurriculum = false;
  bool _tourOpen = false;
  final _subjectsTarget = GlobalKey();
  final _continueTarget = GlobalKey();
  final _intelligenceTarget = GlobalKey();
  final _lessonTarget = GlobalKey();
  final _practiceTarget = GlobalKey();

  Future<void> _takeTour() async {
    if (_tourOpen || _student == null) return;
    _tourOpen = true;
    _navigate('Home');
    final firstName = (_student!['name'] as String).split(' ').first;
    try {
      await showGeneralDialog<void>(
        context: context,
        barrierDismissible: true,
        barrierLabel: 'Close product tour',
        barrierColor: Colors.transparent,
        transitionDuration: MediaQuery.disableAnimationsOf(context)
            ? Duration.zero
            : const Duration(milliseconds: 180),
        pageBuilder: (context, _, _) => ProductTour(
          firstName: firstName,
          hasHistory: _threads.any((thread) => thread['preview'] != null),
          targets: [
            null,
            _subjectsTarget,
            _continueTarget,
            _intelligenceTarget,
            _lessonTarget,
            _practiceTarget,
          ],
        ),
      );
    } finally {
      _tourOpen = false;
    }
  }

  WorkspaceApi get api => widget.api;

  @override
  void initState() {
    super.initState();
    api.restore();
    _run(() async {
      await api.configureIdentity();
      _identityConfigured = true;
      await _load();
    });
  }

  Future<void> _load({bool refreshCatalog = true}) async {
    if (api.token == null && !api.managed) return;
    final student = await api.me();
    if (api.managed && (student['preferences'] as Json)['complete'] != true) {
      api.openAccountPage('/onboarding/');
      return;
    }
    if (student['role'] == 'teacher') {
      final insights = await api.teacherInsights();
      if (!mounted) return;
      setState(() {
        _student = student;
        _insights = insights;
        _page = 'Teacher insights';
      });
      return;
    }
    final data = await Future.wait<Object>([
      if (refreshCatalog) api.catalog() else Future.value(_catalog),
      api.threads(),
      api.learner(),
    ], eagerError: true);
    final catalog = data[0] as List<Json>;
    final threads = data[1] as List<Json>;
    final learning = data[2] as Json;
    if (!mounted) return;
    setState(() {
      if (api.managed && _student == null) _page = 'Home';
      _student = student;
      _catalog = catalog;
      _threads = threads;
      _learning = learning;
    });
  }

  Future<void> _run(Future<void> Function() action) async {
    if (_busy) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await action();
    } catch (error) {
      if (!mounted) return;
      if (error is WorkspaceException &&
          error.status == 401 &&
          (api.token != null || api.managed)) {
        api.forget();
        setState(() => _student = null);
        if (api.managed) api.openAccountPage('/login/');
      } else {
        setState(() => _error = error.toString());
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _open(
    String id, {
    bool voiceCheck = false,
    String? draft,
    bool start = false,
    bool startVideo = false,
  }) async {
    final thread = await api.thread(id);
    if (!mounted) return;
    await Navigator.of(context).push<void>(
      MaterialPageRoute(
        builder: (_) => widget.lessonBuilder(api, {
          ...thread,
          'draft': ?draft,
          'start': start,
          'start_video': startVideo,
        }, voiceCheck),
      ),
    );
    if (mounted) await _load(refreshCatalog: false);
  }

  Future<void> _newLesson([String? subject, bool voiceCheck = false]) async {
    final catalog = voiceCheck
        ? _catalog.where((subject) => subject['id'] == 'math').toList()
        : _catalog;
    if (catalog.isEmpty) return;
    final topic = await showDialog<String>(
      context: context,
      builder: (_) => _TopicPicker(
        catalog: catalog,
        selected: subject,
        voiceCheck: voiceCheck,
      ),
    );
    if (!mounted || topic == null) return;
    await _run(() async {
      final thread = await api.createThread(topic);
      await _open(thread['id'] as String, voiceCheck: voiceCheck);
    });
  }

  Future<void> _recommended(Json decision) async {
    final concept = decision['concept_id'] as String;
    final activity = decision['activity'];
    if (activity == 'targeted' || activity == 'review') {
      await _assessment(activity as String, concept);
      return;
    }
    final existing = _threads
        .where((thread) => thread['concept_id'] == concept)
        .firstOrNull;
    final thread = existing ?? await api.createThread(null, null, concept);
    if (mounted) {
      await _open(thread['id'] as String, draft: decision['draft'] as String?);
    }
  }

  Future<void> _assessment(
    String kind, [
    String? concept,
    String? chapter,
  ]) async {
    final assessment = kind == 'targeted'
        ? await api.targetedPractice(concept)
        : await api.startAssessment(kind, concept, chapter);
    if (!mounted) return;
    final next = await Navigator.of(context).push<Json>(
      MaterialPageRoute(
        builder: (_) => AssessmentPage(api: api, assessment: assessment),
      ),
    );
    if (!mounted) return;
    if (next != null) {
      await _recommended(next);
    } else {
      await _load(refreshCatalog: false);
    }
  }

  Widget _adaptive({bool graph = false}) {
    final learning = _learning;
    if (learning == null) return const SizedBox.shrink();
    return AdaptiveOverview(
      data: learning,
      showGraph: graph,
      progressKey: graph ? null : _intelligenceTarget,
      practiceKey: graph ? null : _practiceTarget,
      onDiagnostic: _busy ? null : () => _run(() => _assessment('diagnostic')),
      onRecommendation: _busy
          ? null
          : (decision) => _run(() => _recommended(decision)),
      onAssessment: _busy
          ? null
          : (kind, concept) => _run(() => _assessment(kind, concept)),
    );
  }

  void _navigate(String page, {String? subjectId}) => setState(() {
    if (page == 'Subjects') {
      _selectedSubjectId = subjectId;
      _chapterId = null;
      _showCurriculum = false;
    }
    _page = page;
  });

  @override
  Widget build(BuildContext context) {
    final student = _student;
    if (student == null &&
        (api.token != null || api.managed || _busy || !_identityConfigured)) {
      return Scaffold(
        body: Center(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const LessaMark(),
              if (_busy) ...[
                const SizedBox(height: 16),
                const CircularProgressIndicator(
                  semanticsLabel: 'Loading your workspace',
                ),
                const SizedBox(height: 12),
                const Text('Connecting to Lessa…'),
              ],
              if (_error != null) _ErrorText(_error!),
              if (!_busy)
                TextButton(
                  onPressed: () => _run(() async {
                    await api.configureIdentity();
                    _identityConfigured = true;
                    await _load();
                  }),
                  child: const Text('Retry'),
                ),
            ],
          ),
        ),
      );
    }
    if (student == null) {
      return _SignIn(
        busy: _busy,
        error: _error,
        submit: (email, password) => _run(() async {
          await api.signIn(email, password);
          await _load();
        }),
      );
    }
    if (student['role'] == 'teacher') {
      return Scaffold(
        appBar: AppBar(
          title: const LessaMark(width: 130),
          actions: [
            TextButton.icon(
              onPressed: _busy
                  ? null
                  : () => Navigator.of(context).push<void>(
                      MaterialPageRoute(
                        builder: (_) => TeacherStudio(api: api),
                      ),
                    ),
              icon: const Icon(Icons.video_camera_front_outlined),
              label: const Text('Teacher Studio'),
            ),
            TextButton.icon(
              onPressed: _busy ? null : _logout,
              icon: const Icon(Icons.logout),
              label: const Text('Sign out'),
            ),
          ],
        ),
        body: Align(
          alignment: Alignment.topCenter,
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 1080),
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(24),
              child: _insights == null
                  ? const CircularProgressIndicator()
                  : TeacherDashboard(data: _insights!),
            ),
          ),
        ),
      );
    }
    return LayoutBuilder(
      builder: (context, constraints) {
        final wide = constraints.maxWidth >= 790;
        return Scaffold(
          appBar: wide ? null : AppBar(title: const LessaMark(width: 136)),
          drawer: wide
              ? null
              : Drawer(
                  child: Builder(
                    builder: (drawerContext) => _sidebar(
                      student,
                      onNavigate: () => Navigator.pop(drawerContext),
                    ),
                  ),
                ),
          body: Row(
            children: [
              if (wide) SizedBox(width: 252, child: _sidebar(student)),
              Expanded(
                child: Column(
                  children: [
                    if (_busy) const LinearProgressIndicator(minHeight: 2),
                    if (_error != null)
                      Padding(
                        padding: const EdgeInsets.all(12),
                        child: Row(
                          children: [
                            Expanded(child: _ErrorText(_error!)),
                            TextButton(
                              onPressed: () => _run(_load),
                              child: const Text('Refresh'),
                            ),
                          ],
                        ),
                      ),
                    Expanded(
                      child: SingleChildScrollView(
                        key: ValueKey((_page, _selectedSubjectId, _chapterId)),
                        padding: EdgeInsets.all(wide ? 32 : 18),
                        child: Center(
                          child: ConstrainedBox(
                            constraints: const BoxConstraints(maxWidth: 1120),
                            child: switch (_page) {
                              'Subjects' => _subjectsPage(),
                              'My Classes' => _classesPage(),
                              'Practice' => _practicePage(),
                              'Progress' => _progressPage(),
                              'Concept graph' => _graphPage(),
                              'Profile' => _profile(student),
                              _ => _overview(student),
                            },
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        );
      },
    );
  }

  Widget _sidebar(Json student, {VoidCallback? onNavigate}) => Container(
    padding: const EdgeInsets.all(14),
    decoration: const BoxDecoration(
      color: Colors.white,
      border: Border(right: BorderSide(color: brandBorder)),
    ),
    child: SafeArea(
      child: ListView(
        children: [
          const Padding(
            padding: EdgeInsets.symmetric(vertical: 20),
            child: LessaMark(width: 168),
          ),
          for (final (name, icon) in const [
            ('Home', Icons.space_dashboard_outlined),
            ('Subjects', Icons.menu_book_outlined),
            ('My Classes', Icons.forum_outlined),
            ('Practice', Icons.edit_note_outlined),
            ('Progress', Icons.insights_outlined),
            ('Profile', Icons.person_outline),
          ])
            ListTile(
              leading: Icon(icon),
              title: Text(name),
              selected: _page == name,
              selectedTileColor: brandMist,
              minTileHeight: 50,
              minLeadingWidth: 24,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(12),
              ),
              onTap: () {
                onNavigate?.call();
                _navigate(name);
              },
            ),
          const Divider(height: 32),
          ListTile(
            contentPadding: EdgeInsets.zero,
            leading: _avatar(student),
            title: Text(student['name'] as String),
            subtitle: Text(student['academic_level'] as String),
            onTap: () {
              onNavigate?.call();
              _navigate('Profile');
            },
          ),
        ],
      ),
    ),
  );

  Widget _newButton([String? subject]) => FilledButton.icon(
    onPressed: _busy || _catalog.isEmpty
        ? null
        : () {
            if (subject == null) {
              _navigate('Subjects');
            } else {
              _newLesson(subject);
            }
          },
    icon: const Icon(Icons.add),
    label: const Text('Start learning'),
  );

  Widget _overview(Json student) {
    final firstName = (student['name'] as String).split(' ').first;
    final recent = _threads.where((thread) => thread['preview'] != null);
    final next = recent.firstOrNull ?? _threads.firstOrNull;
    final activity = student['activity'] as Json;
    final diagnostic = _learning?['diagnostic'];
    final recommendation = _learning?['recommendation'] as Json?;
    final needsDiagnostic =
        recommendation == null ||
        (diagnostic != 'completed' && recommendation['activity'] == 'lesson');
    final mathAvailable = _catalog.any((subject) => subject['id'] == 'math');
    return _stack([
      _heading(
        'Welcome, $firstName',
        KeyedSubtree(key: _lessonTarget, child: _newButton()),
      ),
      const SizedBox(height: spaceSmall),
      DecoratedBox(
        key: _continueTarget,
        decoration: BoxDecoration(
          gradient: brandGradient,
          border: Border.all(color: brandBorder),
          borderRadius: BorderRadius.circular(panelRadius),
        ),
        child: Padding(
          padding: const EdgeInsets.all(spaceLarge),
          child: Row(
            children: [
              Expanded(
                child: _stack([
                  Text(
                    next == null ? 'Start learning' : 'Continue learning',
                    style: const TextStyle(
                      color: brandPurple,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  Text(
                    next?['title'] as String? ??
                        (needsDiagnostic
                            ? (mathAvailable
                                  ? 'Find your Mathematics starting point'
                                  : 'Choose a subject to begin')
                            : recommendation['title'] as String),
                    style: Theme.of(context).textTheme.headlineSmall,
                  ),
                  Text(
                    next == null
                        ? (needsDiagnostic
                              ? (mathAvailable
                                    ? 'Not sure where to begin? Try a diagnostic for a suggested next step, or choose a subject below to explore.'
                                    : 'Open a subject to ask your first question.')
                              : recommendation['reason'] as String)
                        : '${next['subject']} · Your conversation and board are saved.',
                  ),
                  const SizedBox(height: spaceSmall),
                  Align(
                    alignment: Alignment.centerLeft,
                    child: FilledButton.icon(
                      onPressed: _busy
                          ? null
                          : next != null
                          ? () => _run(() => _open(next['id'] as String))
                          : !needsDiagnostic
                          ? () => _run(() => _recommended(recommendation))
                          : mathAvailable
                          ? () => _run(() => _assessment('diagnostic'))
                          : () => _navigate('Subjects'),
                      icon: const Icon(Icons.arrow_forward_rounded),
                      label: Text(
                        next != null
                            ? 'Continue lesson'
                            : !needsDiagnostic
                            ? recommendationButtonLabel(recommendation)
                            : diagnostic == 'open'
                            ? 'Continue diagnostic'
                            : mathAvailable
                            ? 'Start diagnostic'
                            : 'View subjects',
                      ),
                    ),
                  ),
                ]),
              ),
              if (MediaQuery.sizeOf(context).width > 950)
                const ExcludeSemantics(
                  child: SizedBox(
                    width: 180,
                    height: 125,
                    child: SubjectSketch(),
                  ),
                ),
            ],
          ),
        ),
      ),
      const SizedBox(height: spaceMedium),
      _title('Your subjects'),
      const Text('Choose a subject to open its lessons and saved classes.'),
      KeyedSubtree(key: _subjectsTarget, child: _subjectCards()),
      const SizedBox(height: 16),
      if (mathAvailable) _learningActions(),
      if (mathAvailable) _adaptive(),
      const SizedBox(height: 16),
      if (next == null)
        _panel(
          const ListTile(
            leading: Icon(Icons.lightbulb_outline),
            title: Text('How learning works'),
            subtitle: Text(
              'Pick a subject, ask a question and follow the whiteboard. '
              'Your saved classes will appear here as you learn.',
            ),
          ),
        ),
      _title('Recent conversations'),
      Text(
        [
          activity['lessons_with_activity'],
          'lessons with saved activity',
        ].join(' '),
      ),
      _threadList(recent.take(5)),
    ]);
  }

  Widget _subjectsPage() {
    final subject = _catalog
        .where((item) => item['id'] == _selectedSubjectId)
        .firstOrNull;
    if (subject != null) {
      return _showCurriculum ? _mathematics(subject) : _subjectSpace(subject);
    }
    return _stack([
      _heading('Choose a subject'),
      Align(
        alignment: Alignment.centerLeft,
        child: TextButton(
          onPressed: _takeTour,
          child: const Text('Take a tour'),
        ),
      ),
      if (_catalog.isEmpty)
        const Text('No subjects available.')
      else
        _subjectCards(),
    ]);
  }

  Widget _subjectSpace(Json subject) {
    final id = subject['id'] as String;
    final teacher = subject['teacher'] as Json;
    final history = _threads.where((thread) => thread['subject_id'] == id);
    final latest =
        history.where((thread) => thread['preview'] != null).firstOrNull ??
        history.firstOrNull;
    final topics = rows(subject['topics']);
    final approvedVideo = !api.managed && teacher['video_mode'] == 'approved';
    return _stack([
      Align(
        alignment: Alignment.centerLeft,
        child: TextButton.icon(
          onPressed: () => _navigate('Subjects'),
          icon: const Icon(Icons.arrow_back),
          label: const Text('All subjects'),
        ),
      ),
      _heading(subject['name'] as String),
      ListTile(
        contentPadding: EdgeInsets.zero,
        leading: teacher['profile_image'] is String
            ? CircleAvatar(
                backgroundImage: NetworkImage(
                  teacher['profile_image'] as String,
                ),
                onBackgroundImageError: (_, _) {},
              )
            : LessaBadge(_subjectIcon(id), color: brandPurple, fill: brandMist),
        title: Text(teacher['name'] as String),
        subtitle: Text(
          (teacher['introduction'] as String? ?? '').isNotEmpty
              ? teacher['introduction'] as String
              : teacher['teaching_style'] as String,
        ),
      ),
      Wrap(
        spacing: 10,
        runSpacing: 10,
        children: [
          if (latest != null)
            FilledButton.icon(
              onPressed: _busy
                  ? null
                  : () => _run(
                      () => _open(
                        latest['id'] as String,
                        start: true,
                        startVideo: approvedVideo,
                      ),
                    ),
              icon: const Icon(Icons.play_arrow),
              label: Text(
                approvedVideo ? 'Continue with Video' : 'Continue Learning',
              ),
            ),
          FilledButton.tonalIcon(
            onPressed: _busy
                ? null
                : () => _run(() async {
                    final thread = await api.startSubject(id);
                    if (mounted) {
                      await _open(
                        thread['id'] as String,
                        start: true,
                        startVideo: approvedVideo,
                      );
                    }
                  }),
            icon: Icon(
              approvedVideo
                  ? Icons.videocam_outlined
                  : api.managed
                  ? Icons.chat_bubble_outline
                  : Icons.mic_none,
            ),
            label: Text(
              approvedVideo
                  ? (latest == null
                        ? 'Start Learning with Video'
                        : 'New video conversation')
                  : (latest == null ? 'Start Learning' : 'New conversation'),
            ),
          ),
          if (approvedVideo)
            TextButton(
              onPressed: _busy
                  ? null
                  : () => _run(() async {
                      final thread = latest ?? await api.startSubject(id);
                      if (mounted) {
                        await _open(thread['id'] as String, start: true);
                      }
                    }),
              child: const Text('Start with Voice'),
            ),
          if (rows(subject['chapters']).isNotEmpty)
            OutlinedButton.icon(
              onPressed: () => setState(() => _showCurriculum = true),
              icon: const Icon(Icons.menu_book_outlined),
              label: const Text('Class 10 curriculum & progress'),
            ),
        ],
      ),
      if (approvedVideo)
        const Text(
          'Starting with video opens a LiveAvatar session. Provider credits may apply.',
        ),
      _title('Subject progress'),
      if (rows(subject['chapters']).isNotEmpty) ...[
        Text(_mathCoverage),
        TextButton(
          onPressed: () => _navigate('Practice'),
          child: const Text('Mathematics quizzes and practice'),
        ),
        if (_learning?['recommendation'] case final Json recommendation)
          _panel(
            ListTile(
              title: Text(recommendation['title'] as String),
              subtitle: Text(recommendation['reason'] as String),
              onTap: _busy
                  ? null
                  : () => _run(() => _recommended(recommendation)),
            ),
          ),
      ] else
        const Text(
          'Open tutoring is available here. Structured curriculum, '
          'quizzes and concept estimates are available in Class 10 Mathematics.',
        ),
      _title('Saved classes & whiteboards'),
      if (latest != null)
        Text(
          '${history.where((thread) => thread['preview'] != null).length} classes with activity',
        ),
      _threadList(history),
      if (topics.isNotEmpty)
        ExpansionTile(
          title: const Text('Explore a topic'),
          children: [
            for (final topic in topics)
              ListTile(
                title: Text(topic['name'] as String),
                onTap: _busy
                    ? null
                    : () => _run(() async {
                        final thread = await api.createThread(
                          topic['id'] as String,
                        );
                        if (mounted) await _open(thread['id'] as String);
                      }),
              ),
          ],
        ),
    ]);
  }

  String? _chapterId;

  Future<void> _createClass({String? chapter, String? concept}) async {
    final thread = await api.createThread(null, chapter, concept);
    if (mounted) await _open(thread['id'] as String);
  }

  String _chapterProgress(String id) {
    final concepts = rows(
      _learning?['concepts'],
    ).where((c) => c['chapter_id'] == id && c['foundational'] != 1);
    final assessed = concepts.where((c) => c['estimate'] != null).length;
    final weak = concepts.where((c) => c['status'] == 'weak').length;
    return '$assessed of ${concepts.length} assessed · $weak need practice';
  }

  Widget _mathematics(Json subject) {
    final chapters = rows(subject['chapters']);
    final chapter = chapters.where((c) => c['id'] == _chapterId).firstOrNull;
    final threads = _threads.where((t) => t['subject_id'] == 'math');
    if (chapter != null) return _chapterPage(chapter, threads);
    final concepts = rows(
      _learning?['concepts'],
    ).where((c) => c['foundational'] != 1);
    final assessed = concepts.where((c) => c['estimate'] != null).length;
    return _stack([
      Align(
        alignment: Alignment.centerLeft,
        child: TextButton.icon(
          onPressed: () => setState(() => _showCurriculum = false),
          icon: const Icon(Icons.arrow_back),
          label: const Text('Back to Mathematics'),
        ),
      ),
      _heading('Class 10 Mathematics'),
      Text('$assessed of ${concepts.length} curriculum concepts assessed'),
      Wrap(
        spacing: 8,
        runSpacing: 8,
        children: [
          FilledButton.icon(
            onPressed: _busy ? null : () => _run(() => _createClass()),
            icon: const Icon(Icons.mic_none),
            label: const Text('Start Open Class'),
          ),
          OutlinedButton(
            onPressed: _busy
                ? null
                : () => _run(() => _assessment('subject_diagnostic')),
            child: const Text('Start Diagnostic'),
          ),
          OutlinedButton(
            onPressed: () => _navigate('Concept graph'),
            child: const Text('Concept graph'),
          ),
          OutlinedButton(
            onPressed: _busy ? null : () => _run(_showArchive),
            child: const Text('Archived conversations'),
          ),
        ],
      ),
      _title('Continue Learning'),
      _threadList(threads.take(3)),
      _title('Chapters'),
      _Pages(
        children: [
          for (final item in chapters)
            Card(
              child: ListTile(
                leading: LessaBadge(
                  Icons.menu_book_outlined,
                  color: brandPurple,
                  fill: brandSky,
                ),
                title: Text("${item['display_order']}. ${item['title']}"),
                subtitle: Text(_chapterProgress(item['id'] as String)),
                trailing: const Icon(Icons.chevron_right),
                onTap: () => setState(() => _chapterId = item['id'] as String),
              ),
            ),
        ],
      ),
      _adaptive(),
    ]);
  }

  Widget _chapterPage(Json chapter, Iterable<Json> subjectThreads) {
    final id = chapter['id'] as String;
    final threads = subjectThreads.where((t) => t['chapter_id'] == id);
    final progress = {for (final c in rows(_learning?['concepts'])) c['id']: c};
    return _stack([
      Align(
        alignment: Alignment.centerLeft,
        child: TextButton.icon(
          onPressed: () => setState(() => _chapterId = null),
          icon: const Icon(Icons.arrow_back),
          label: const Text('All chapters'),
        ),
      ),
      _heading("Chapter ${chapter['display_order']} · ${chapter['title']}"),
      Text(_chapterProgress(id)),
      Wrap(
        spacing: 8,
        runSpacing: 8,
        children: [
          FilledButton(
            onPressed: _busy
                ? null
                : () => _run(() => _createClass(chapter: id)),
            child: const Text('Start New Class'),
          ),
          if ((threads.where((t) => t['preview'] != null).firstOrNull ??
                  threads.firstOrNull)
              case final latest?)
            OutlinedButton(
              onPressed: _busy
                  ? null
                  : () => _run(() => _open(latest['id'] as String)),
              child: const Text('Continue Class'),
            ),
          OutlinedButton(
            onPressed: _busy
                ? null
                : () => _run(() => _assessment('chapter_diagnostic', null, id)),
            child: const Text('Chapter Diagnostic'),
          ),
          OutlinedButton(
            onPressed: _busy
                ? null
                : () => _run(() => _assessment('chapter_quiz', null, id)),
            child: const Text('Chapter Quiz'),
          ),
        ],
      ),
      _title('Concepts'),
      _Pages(
        key: ValueKey(id),
        children: [
          for (final concept in rows(chapter['concepts']))
            Card(
              child: _Disclosure(
                title: Text(concept['title'] as String),
                subtitle: Text(
                  concept['foundational'] == 1
                      ? 'Foundation'
                      : concept['description'] as String,
                ),
                content: () => [
                  Text(switch (progress[concept['id']]?['estimate']) {
                    final num estimate => 'Mastery estimate $estimate%',
                    _ => 'Not yet assessed',
                  }),
                  const SizedBox(height: 8),
                  Wrap(
                    spacing: 8,
                    runSpacing: 8,
                    children: [
                      FilledButton.tonal(
                        onPressed: _busy
                            ? null
                            : () => _run(
                                () => _createClass(
                                  chapter: id,
                                  concept: concept['id'] as String,
                                ),
                              ),
                        child: const Text('Learn with Lessa'),
                      ),
                      if (concept['assessment_available'] == true) ...[
                        OutlinedButton(
                          onPressed: _busy
                              ? null
                              : () => _run(
                                  () => _assessment(
                                    'practice',
                                    concept['id'] as String,
                                  ),
                                ),
                          child: const Text('Practice Questions'),
                        ),
                        OutlinedButton(
                          onPressed: _busy
                              ? null
                              : () => _run(
                                  () => _assessment(
                                    'concept_quiz',
                                    concept['id'] as String,
                                  ),
                                ),
                          child: const Text('Concept Quiz'),
                        ),
                      ],
                      if (threads
                              .where((t) => t['concept_id'] == concept['id'])
                              .firstOrNull
                          case final prior?)
                        OutlinedButton(
                          onPressed: _busy
                              ? null
                              : () => _run(() => _open(prior['id'] as String)),
                          child: const Text('Continue Previous Session'),
                        ),
                    ],
                  ),
                ],
              ),
            ),
        ],
      ),
      _title('Chapter conversations'),
      _threadList(threads),
    ]);
  }

  Future<void> _showArchive() async {
    final archived = await api.threads(archived: true);
    if (!mounted) return;
    await Navigator.of(context).push<void>(
      MaterialPageRoute(
        builder: (_) => _ConversationArchive(api: api, threads: archived),
      ),
    );
    if (mounted) await _load(refreshCatalog: false);
  }

  Future<void> _manageThread(Json thread, String action) async {
    final id = thread['id'] as String;
    if (action == 'archive') {
      await api.updateThread(id, {'archived': true});
    } else {
      var title = thread['title'] as String;
      final rename = await showDialog<String>(
        context: context,
        builder: (context) => AlertDialog(
          title: const Text('Rename conversation'),
          content: TextFormField(
            initialValue: title,
            maxLength: 100,
            autofocus: true,
            onChanged: (value) => title = value,
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(context, title),
              child: const Text('Save'),
            ),
          ],
        ),
      );
      if (rename == null || rename.trim().isEmpty) return;
      await api.updateThread(id, {'title': rename.trim()});
    }
    if (mounted) await _load(refreshCatalog: false);
  }

  Widget _learningActions() => Wrap(
    spacing: spaceSmall,
    runSpacing: spaceSmall,
    children: [
      if (!api.managed)
        FilledButton.tonalIcon(
          onPressed: _busy ? null : () => _newLesson('math', true),
          icon: const Icon(Icons.mic_rounded),
          label: const Text('Live diagnostic'),
        ),
      OutlinedButton.icon(
        onPressed: () => _navigate('Concept graph'),
        icon: const Icon(Icons.account_tree_outlined),
        label: const Text('View concept graph'),
      ),
    ],
  );

  bool get _hasMathematics => _catalog.any((s) => s['id'] == 'math');

  String get _mathCoverage {
    final concepts = rows(_learning?['concepts']);
    final assessed = concepts.where((c) => c['estimate'] != null).length;
    return assessed == 0
        ? 'No assessed concepts yet. Try the diagnostic to get started.'
        : '$assessed of ${concepts.length} tracked concepts assessed';
  }

  Widget _classesPage() => _stack([
    _heading(
      'My Classes',
      OutlinedButton.icon(
        onPressed: _busy ? null : () => _run(_showArchive),
        icon: const Icon(Icons.archive_outlined),
        label: const Text('Archived classes'),
      ),
    ),
    const Text('Pick a class to restore its conversation and whiteboard. Use the options menu to rename or archive it.'),
    const SizedBox(height: spaceSmall),
    _threadList(_threads),
  ]);

  Widget _practicePage() => _stack([
    _heading('Practice'),
    if (_hasMathematics) ...[
      _panel(
        _stack([
          _title('Class 10 Mathematics'),
          const Text(
            'Not sure what to practice? Start with the diagnostic. Already have a topic in mind? Choose a concept. Your results help shape the next suggestion.',
          ),
          Wrap(
            spacing: spaceSmall,
            runSpacing: spaceSmall,
            children: [
              FilledButton(
                onPressed: _busy
                    ? null
                    : () => _run(() => _assessment('diagnostic')),
                child: Text(switch (_learning?['diagnostic']) {
                  'open' => 'Continue diagnostic',
                  'completed' => 'View diagnostic',
                  _ => 'Start diagnostic',
                }),
              ),
              OutlinedButton(
                onPressed: () => _navigate('Concept graph'),
                child: const Text('Choose a concept'),
              ),
            ],
          ),
        ]),
      ),
      _adaptive(),
    ] else
      const Text(
        'Select Mathematics in your preferences to access the '
        'Class 10 diagnostic and practice.',
      ),
  ]);

  Widget _recentImprovements() {
    final evidence = rows(_learning?['evidence']);
    final latestByConcept = <Object?, Json>{};
    final improved = <Object?>{};
    // The API returns attempts newest first. Only a latest correct answer
    // paired with an earlier incorrect answer is shown as improvement.
    for (final attempt in evidence) {
      final concept = attempt['concept_id'];
      final latest = latestByConcept.putIfAbsent(concept, () => attempt);
      if (latest['outcome'] == 'correct' && attempt['outcome'] == 'incorrect') {
        improved.add(concept);
      }
    }
    return _panel(
      _stack([
        _title('Recent improvements'),
        if (improved.isEmpty)
          const Text(
            'A correct answer after an earlier incorrect attempt '
            'will appear here.',
          ),
        for (final concept in rows(
          _learning?['concepts'],
        ).where((concept) => improved.contains(concept['id'])))
          Text('${concept['title']} · Correct on a recent attempt'),
      ]),
    );
  }

  Widget _progressPage() => _stack([
    _heading('Progress'),
    for (final subject in _catalog)
      _panel(
        ListTile(
          leading: Icon(_subjectIcon(subject['id'])),
          title: Text(subject['name'] as String),
          subtitle: Text(
            subject['id'] == 'math'
                ? _mathCoverage
                : '${_threads.where((t) => t['subject_id'] == subject['id'] && t['preview'] != null).length} active classes with saved activity',
          ),
          onTap: () =>
              _navigate('Subjects', subjectId: subject['id'] as String),
        ),
      ),
    if (_hasMathematics) ...[
      _panel(
        _stack([
          _title('Completed assessments'),
          if (rows(_learning?['completed_assessments']).isEmpty)
            const Text('Your completed assessments will appear here.'),
          for (final assessment in rows(_learning?['completed_assessments']))
            Text(
              '${assessment['count']} · ${switch (assessment['kind']) {
                'diagnostic' => 'Starting diagnostic',
                'subject_diagnostic' => 'Mathematics diagnostic',
                'chapter_diagnostic' => 'Chapter diagnostic',
                'chapter_quiz' => 'Chapter quiz',
                'concept_quiz' => 'Concept quiz',
                'review' => 'Spaced review',
                _ => 'Practice',
              }}',
            ),
        ]),
      ),
      _learningActions(),
      _adaptive(),
      _recentImprovements(),
    ],
  ]);

  Widget _graphPage() {
    final concepts = rows(_learning?['concepts']);
    final math = _catalog.where((s) => s['id'] == 'math').firstOrNull;
    final chapters = rows(math?['chapters']);
    return _stack([
      _heading('Mathematics concept graph'),
      const Text(
        'Class 10 · Explore mastery and prerequisites across chapters.',
      ),
      _Pages(
        children: [
          for (final chapter in chapters)
            Card(
              child: _Disclosure(
                title: Text("${chapter['display_order']}. ${chapter['title']}"),
                subtitle: Text(_chapterProgress(chapter['id'] as String)),
                content: () => [
                  ConceptGraph(
                    concepts: concepts
                        .where((c) => c['chapter_id'] == chapter['id'])
                        .toList(),
                    prerequisiteConcepts: concepts,
                    onAssessment: _busy
                        ? null
                        : (kind, id) => _run(() => _assessment(kind, id)),
                  ),
                ],
              ),
            ),
        ],
      ),
    ]);
  }

  IconData _subjectIcon(Object? id) => switch (id) {
    'math' => Icons.functions,
    'physics' => Icons.bolt_outlined,
    'chemistry' => Icons.science_outlined,
    'programming' => Icons.code,
    _ => Icons.menu_book_outlined,
  };

  Widget _subjectCards() => LayoutBuilder(
    builder: (context, constraints) {
      final width = constraints.maxWidth < 540
          ? constraints.maxWidth
          : (constraints.maxWidth - 14) / 2;
      return Wrap(
        spacing: 14,
        runSpacing: 12,
        children: [
          for (final subject in _catalog)
            SizedBox(
              width: width,
              child: Card(
                margin: EdgeInsets.zero,
                clipBehavior: Clip.antiAlias,
                child: _subjectCard(subject),
              ),
            ),
        ],
      );
    },
  );

  Widget _subjectCard(Json subject) {
    final physics = subject['id'] == 'physics';
    final selected = _page == 'Subjects' && _selectedSubjectId == subject['id'];
    final color = physics ? brandBlue : brandPurple;
    final fill = physics ? brandSky : brandMist;
    final teacher = subject['teacher'] as Json;
    return Material(
      color: selected ? fill : Colors.white,
      child: InkWell(
        onTap: () => _navigate('Subjects', subjectId: subject['id'] as String),
        child: Padding(
          padding: const EdgeInsets.all(spaceMedium),
          child: Row(
            children: [
              LessaBadge(_subjectIcon(subject['id']), color: color, fill: fill),
              const SizedBox(width: spaceMedium),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      subject['name'] as String,
                      style: Theme.of(context).textTheme.titleLarge,
                    ),
                    Text(teacher['name'] as String),
                  ],
                ),
              ),
              if (MediaQuery.sizeOf(context).width >= 1150)
                ExcludeSemantics(
                  child: SizedBox(
                    width: 95,
                    height: 60,
                    child: SubjectSketch(physics: physics),
                  ),
                ),
              Icon(Icons.arrow_forward_rounded, color: color, size: 20),
            ],
          ),
        ),
      ),
    );
  }

  Widget _threadList(Iterable<Json> threads) => threads.isEmpty
      ? _panel(
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [const ListTile(
            leading: Icon(Icons.chat_bubble_outline),
            title: Text('No conversations yet'),
            subtitle: Text('Your saved conversations and whiteboards will appear here after you begin a class.'),
          ),
          OutlinedButton.icon(
            onPressed: _busy ? null : () => _navigate('Subjects'),
            icon: const Icon(Icons.arrow_forward),
            label: const Text('Explore subjects'),
          ),
          ],
          ),
        )
      : _Pages(
          children: [
            for (final thread in threads)
              Card(
                child: ListTile(
                  leading: Icon(
                    _subjectIcon(thread['subject_id']),
                    color: brandPurple,
                  ),
                  title: Text(
                    (thread['title'] ?? thread['last_topic']) as String,
                  ),
                  subtitle: Text(
                    [
                      [
                        thread['chapter'] ?? thread['subject'],
                        if (thread['concept'] != null) thread['concept'],
                        _lastActive(thread['updated_at']),
                      ].join(' · '),
                      thread['preview'] ?? 'Ready to start',
                    ].join('\n'),
                    maxLines: 3,
                    overflow: TextOverflow.ellipsis,
                  ),
                  trailing: PopupMenuButton<String>(
                    tooltip: 'Conversation options',
                    enabled: !_busy,
                    onSelected: (action) =>
                        _run(() => _manageThread(thread, action)),
                    itemBuilder: (_) => const [
                      PopupMenuItem(value: 'rename', child: Text('Rename')),
                      PopupMenuItem(value: 'archive', child: Text('Archive')),
                    ],
                  ),
                  onTap: _busy
                      ? null
                      : () => _run(() => _open(thread['id'] as String)),
                ),
              ),
          ],
        );

  Widget _profile(Json student) {
    final activity = student['activity'] as Json;
    final checks = student['checks'] as Json;
    return _stack([
      _heading(
        'Profile',
        OutlinedButton.icon(
          onPressed: _busy ? null : _logout,
          icon: const Icon(Icons.logout),
          label: const Text('Sign out'),
        ),
      ),
      _panel(
        _stack([
          Row(
            children: [
              _avatar(student, 36),
              const SizedBox(width: 16),
              Expanded(
                child: _stack([
                  Text(
                    student['name'] as String,
                    style: Theme.of(context).textTheme.headlineSmall,
                  ),
                  Text(student['email'] as String),
                ]),
              ),
            ],
          ),
          Text(
            [
              student['academic_level'],
              'Joined',
              _date(student['created_at']),
            ].join(' '),
          ),
          const SizedBox(height: 8),
          const Divider(),
          if (student['preferences'] case final Json preferences) ...[
            _title('Learning preferences'),
            Text(
              rows(
                student['enrolled_subjects'],
              ).map((s) => s['name']).join(', '),
            ),
            Text(switch (preferences['language']) {
              'hi' => 'Teaching language · Hindi',
              'hinglish' => 'Teaching language · Hinglish',
              _ => 'Teaching language · English',
            }),
            Text(
              preferences['curriculum'] == 'class10-math'
                  ? 'Curriculum · Class 10 Mathematics'
                  : 'Curriculum · Open tutoring',
            ),
            Text(switch (preferences['mode']) {
              'voice' => 'Classroom preference · Voice',
              'video' => 'Classroom preference · Video',
              _ => 'Classroom preference · Chat',
            }),
          ],
          _title('Learning goal'),
          Text(
            (student['goal'] as String?)?.trim().isNotEmpty == true
                ? student['goal'] as String
                : 'No learning goal set yet.',
          ),
          if (api.managed)
            OutlinedButton(
              onPressed: () => api.openAccountPage('/settings/'),
              child: const Text('Manage account and preferences'),
            ),
          Wrap(
            spacing: 8,
            children: [
              if (_catalog.isNotEmpty)
                ActionChip(
                  label: const Text('View subjects'),
                  onPressed: () => _navigate('Subjects'),
                ),
            ],
          ),
        ]),
        color: brandMist,
      ),
      const SizedBox(height: 12),
      _title('Learning activity'),
      _panel(
        _stack([
          Text(
            [
              activity['saved_lessons'],
              'saved lessons ·',
              activity['lessons_with_activity'],
              'with activity',
            ].join(' '),
          ),
          Text(['Last activity:', _date(activity['last_activity'])].join(' ')),
          Text(
            checks['answered'] == 0
                ? 'No scored knowledge checks yet.'
                : [
                    checks['correct'],
                    'of',
                    checks['answered'],
                    'scored checks correct',
                  ].join(' '),
          ),
          Text(
            rows(
                  _learning?['concepts'],
                ).any((entry) => entry['estimate'] != null)
                ? 'See Mathematics for mastery and prerequisite progress.'
                : 'No Mathematics mastery evidence yet.',
          ),
        ]),
      ),
      const SizedBox(height: 12),
      _title('Recent lessons'),
      _threadList(
        _threads.where((thread) => thread['preview'] != null).take(4),
      ),
    ]);
  }

  String _date(Object? value) {
    final date = value is String ? DateTime.tryParse(value)?.toLocal() : null;
    return date == null
        ? 'No activity yet'
        : MaterialLocalizations.of(context).formatMediumDate(date);
  }

  Future<void> _logout() => _run(() async {
    await api.signOut();
    if (api.managed) {
      api.openAccountPage('/login/');
      return;
    }
    if (!mounted) return;
    setState(() {
      _student = _learning = _insights = null;
      _threads = [];
      _catalog = [];
      _page = 'Subjects';
      _chapterId = null;
      _selectedSubjectId = null;
    });
  });

  String _lastActive(Object? value) {
    final date = value is String ? DateTime.tryParse(value)?.toLocal() : null;
    if (date == null) return 'No activity yet';
    return '${_date(value)} ${TimeOfDay.fromDateTime(date).format(context)}';
  }

  Widget _heading(String title, [Widget? action]) => SizedBox(
    width: double.infinity,
    child: Wrap(
      alignment: WrapAlignment.spaceBetween,
      crossAxisAlignment: WrapCrossAlignment.center,
      spacing: 16,
      runSpacing: 8,
      children: [
        Semantics(
          header: true,
          child: Text(title, style: Theme.of(context).textTheme.headlineMedium),
        ),
        ?action,
      ],
    ),
  );

  Widget _title(String title) =>
      Text(title, style: Theme.of(context).textTheme.titleLarge);
}

Widget _avatar(Json student, [double radius = 18]) => CircleAvatar(
  radius: radius,
  backgroundColor: brandMist,
  foregroundColor: brandInk,
  child: Text(
    student['initials'] as String,
    style: TextStyle(fontSize: radius * .65, fontWeight: FontWeight.w700),
  ),
);

class _ConversationArchive extends StatefulWidget {
  const _ConversationArchive({required this.api, required this.threads});
  final WorkspaceApi api;
  final List<Json> threads;

  @override
  State<_ConversationArchive> createState() => _ConversationArchiveState();
}

class _ConversationArchiveState extends State<_ConversationArchive> {
  String? _restoring;
  String? _error;

  Future<void> _restore(Json thread) async {
    final id = thread['id'] as String;
    setState(() {
      _restoring = id;
      _error = null;
    });
    try {
      await widget.api.updateThread(id, {'archived': false});
      if (!mounted) return;
      widget.threads.removeWhere((item) => item['id'] == id);
      ScaffoldMessenger.of(
        context,
      ).showSnackBar(SnackBar(content: Text("${thread['title']} restored")));
    } catch (error) {
      if (mounted) _error = error.toString();
    } finally {
      if (mounted) setState(() => _restoring = null);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Archived conversations')),
    body: Align(
      alignment: Alignment.topCenter,
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 850),
        child: ListView(
          padding: const EdgeInsets.all(24),
          children: [
            const Text(
              'Restore a conversation to bring its saved messages and whiteboard back to your class list.',
            ),
            const SizedBox(height: 18),
            if (_error case final error?)
              Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: _ErrorText(error),
              ),
            if (widget.threads.isEmpty)
              _panel(
                const ListTile(
                  leading: Icon(Icons.archive_outlined),
                  title: Text('No archived conversations'),
                  subtitle: Text('Conversations you archive will appear here.'),
                ),
              )
            else
              _Pages(
                children: [
                  for (final thread in widget.threads)
                    _panel(
                      LayoutBuilder(
                        builder: (context, bounds) {
                          final details = _stack([
                            Text(
                              thread['title'] as String,
                              style: Theme.of(context).textTheme.titleMedium,
                            ),
                            Text(
                              [
                                thread['chapter'] ?? thread['subject'],
                                thread['concept'],
                              ].whereType<String>().join(' · '),
                            ),
                            if (thread['preview'] case final String preview)
                              Text(
                                preview,
                                maxLines: 2,
                                overflow: TextOverflow.ellipsis,
                              ),
                          ]);
                          final button = FilledButton.tonalIcon(
                            onPressed: _restoring == null
                                ? () => _restore(thread)
                                : null,
                            icon: const Icon(Icons.unarchive_outlined),
                            label: Text(
                              _restoring == thread['id']
                                  ? 'Restoring…'
                                  : 'Restore',
                            ),
                          );
                          return bounds.maxWidth < 440
                              ? _stack([
                                  details,
                                  Align(
                                    alignment: Alignment.centerRight,
                                    child: button,
                                  ),
                                ])
                              : Row(
                                  children: [
                                    Expanded(child: details),
                                    const SizedBox(width: 16),
                                    button,
                                  ],
                                );
                        },
                      ),
                    ),
                ],
              ),
          ],
        ),
      ),
    ),
  );
}

class _Disclosure extends StatefulWidget {
  const _Disclosure({
    required this.title,
    required this.subtitle,
    required this.content,
  });
  final Widget title;
  final Widget subtitle;
  final List<Widget> Function() content;

  @override
  State<_Disclosure> createState() => _DisclosureState();
}

class _DisclosureState extends State<_Disclosure> {
  bool _open = false;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      ListTile(
        title: widget.title,
        subtitle: widget.subtitle,
        trailing: Icon(_open ? Icons.expand_less : Icons.expand_more),
        onTap: () => setState(() => _open = !_open),
      ),
      if (_open)
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
          child: _stack(widget.content()),
        ),
    ],
  );
}

class _Pages extends StatefulWidget {
  const _Pages({super.key, required this.children});
  final List<Widget> children;

  @override
  State<_Pages> createState() => _PagesState();
}

class _PagesState extends State<_Pages> {
  static const _pageSize = 6;
  int _page = 0;

  @override
  Widget build(BuildContext context) {
    final pages = (widget.children.length + _pageSize - 1) ~/ _pageSize;
    final page = pages == 0 ? 0 : _page.clamp(0, pages - 1);
    return _stack([
      ...widget.children
          .skip(page * _pageSize)
          .take(_pageSize)
          .indexed
          .map(
            (entry) =>
                KeyedSubtree(key: ValueKey((page, entry.$1)), child: entry.$2),
          ),
      if (pages > 1)
        Row(
          mainAxisAlignment: MainAxisAlignment.end,
          children: [
            IconButton(
              tooltip: 'Previous page',
              onPressed: page == 0
                  ? null
                  : () => setState(() => _page = page - 1),
              icon: const Icon(Icons.chevron_left),
            ),
            Text('Page ${page + 1} of $pages'),
            IconButton(
              tooltip: 'Next page',
              onPressed: page + 1 == pages
                  ? null
                  : () => setState(() => _page = page + 1),
              icon: const Icon(Icons.chevron_right),
            ),
          ],
        ),
    ]);
  }
}

Widget _stack(List<Widget> children) => Column(
  crossAxisAlignment: CrossAxisAlignment.stretch,
  mainAxisSize: MainAxisSize.min,
  spacing: 8,
  children: children,
);

Widget _panel(Widget child, {Color? color}) => Card(
  margin: EdgeInsets.zero,
  color: color,
  child: Padding(padding: const EdgeInsets.all(spaceLarge), child: child),
);

class _SignIn extends StatefulWidget {
  const _SignIn({required this.busy, required this.submit, this.error});
  final bool busy;
  final String? error;
  final Future<void> Function(String, String) submit;
  @override
  State<_SignIn> createState() => _SignInState();
}

class _SignInState extends State<_SignIn> {
  final _form = GlobalKey<FormState>();
  final _email = TextEditingController();
  final _password = TextEditingController();

  void _submit() {
    if (!widget.busy && _form.currentState!.validate()) {
      widget.submit(_email.text.trim(), _password.text);
      _password.clear();
    }
  }

  @override
  void dispose() {
    _email.dispose();
    _password.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    body: LayoutBuilder(
      builder: (context, size) {
        final wide = size.maxWidth >= 850;
        return Row(
          children: [
            if (wide)
              Expanded(
                child: Container(
                  alignment: Alignment.center,
                  padding: const EdgeInsets.all(42),
                  decoration: const BoxDecoration(gradient: brandGradient),
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 420),
                    child: _stack([
                      const Align(
                        alignment: Alignment.centerLeft,
                        child: LessaMark(width: 270),
                      ),
                      const SizedBox(height: 12),
                      Text(
                        'Talk it through. See it click.',
                        style: Theme.of(context).textTheme.displaySmall,
                      ),
                      const Text(
                        'Learn with a voice tutor and a whiteboard that draws as you talk.',
                      ),
                      const ExcludeSemantics(
                        child: SizedBox(height: 164, child: SubjectSketch()),
                      ),
                    ]),
                  ),
                ),
              ),
            Expanded(
              child: Center(
                child: SingleChildScrollView(
                  padding: const EdgeInsets.all(24),
                  child: ConstrainedBox(
                    constraints: const BoxConstraints(maxWidth: 420),
                    child: _panel(
                      AutofillGroup(
                        child: Form(
                          key: _form,
                          child: _stack([
                            if (!wide)
                              const Align(
                                alignment: Alignment.centerLeft,
                                child: LessaMark(width: 210),
                              ),
                            Text(
                              'Sign in to Lessa',
                              style: Theme.of(context).textTheme.headlineMedium,
                            ),
                            const Text('Continue to your learning workspace.'),
                            const SizedBox(height: 12),
                            TextFormField(
                              controller: _email,
                              enabled: !widget.busy,
                              keyboardType: TextInputType.emailAddress,
                              textInputAction: TextInputAction.next,
                              autofillHints: const [
                                AutofillHints.username,
                                AutofillHints.email,
                              ],
                              decoration: const InputDecoration(
                                labelText: 'Email address',
                                prefixIcon: Icon(Icons.mail_outline_rounded),
                              ),
                              validator: (value) =>
                                  value == null || !value.contains('@')
                                  ? 'Enter your email address.'
                                  : null,
                            ),
                            TextFormField(
                              controller: _password,
                              enabled: !widget.busy,
                              obscureText: true,
                              autofillHints: const [AutofillHints.password],
                              decoration: const InputDecoration(
                                labelText: 'Password',
                                prefixIcon: Icon(Icons.lock_outline_rounded),
                              ),
                              validator: (value) =>
                                  value == null || value.isEmpty
                                  ? 'Enter your password.'
                                  : null,
                              onFieldSubmitted: (_) => _submit(),
                            ),
                            if (widget.error != null) _ErrorText(widget.error!),
                            const SizedBox(height: 8),
                            FilledButton(
                              onPressed: widget.busy ? null : _submit,
                              child: Row(
                                mainAxisAlignment: MainAxisAlignment.center,
                                spacing: spaceSmall,
                                children: [
                                  if (widget.busy)
                                    const SizedBox.square(
                                      dimension: 16,
                                      child: CircularProgressIndicator(
                                        strokeWidth: 2,
                                      ),
                                    ),
                                  Text(widget.busy ? 'Signing in…' : 'Sign in'),
                                ],
                              ),
                            ),
                          ]),
                        ),
                      ),
                    ),
                  ),
                ),
              ),
            ),
          ],
        );
      },
    ),
  );
}

class _TopicPicker extends StatefulWidget {
  const _TopicPicker({
    required this.catalog,
    this.selected,
    this.voiceCheck = false,
  });
  final bool voiceCheck;
  final List<Json> catalog;
  final String? selected;
  @override
  State<_TopicPicker> createState() => _TopicPickerState();
}

class _TopicPickerState extends State<_TopicPicker> {
  late String _subject =
      widget.selected ?? widget.catalog.first['id'] as String;
  String? _topic;
  @override
  Widget build(BuildContext context) {
    final subject = widget.catalog.firstWhere((s) => s['id'] == _subject);
    return AlertDialog(
      title: Text(
        widget.voiceCheck ? 'Start a live diagnostic' : 'Start a new lesson',
      ),
      content: SizedBox(
        width: 360,
        child: _stack([
          DropdownButtonFormField<String>(
            initialValue: _subject,
            isExpanded: true,
            decoration: const InputDecoration(labelText: 'Subject'),
            items: [
              for (final s in widget.catalog)
                DropdownMenuItem(
                  value: s['id'] as String,
                  child: Text(s['name'] as String),
                ),
            ],
            onChanged: (value) {
              if (value != null) {
                setState(() {
                  _subject = value;
                  _topic = null;
                });
              }
            },
          ),
          DropdownButtonFormField<String>(
            key: ValueKey(_subject),
            isExpanded: true,
            decoration: const InputDecoration(labelText: 'Topic'),
            items: [
              for (final t in (subject['topics'] as List).cast<Json>())
                DropdownMenuItem(
                  value: t['id'] as String,
                  child: Text(t['name'] as String),
                ),
            ],
            onChanged: (value) => setState(() => _topic = value),
          ),
        ]),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Cancel'),
        ),
        FilledButton(
          onPressed: _topic == null
              ? null
              : () => Navigator.pop(context, _topic),
          child: Text(widget.voiceCheck ? 'Open diagnostic' : 'Open lesson'),
        ),
      ],
    );
  }
}

class _ErrorText extends StatelessWidget {
  const _ErrorText(this.message);
  final String message;
  @override
  Widget build(BuildContext context) => Semantics(
    liveRegion: true,
    child: Text(
      message,
      style: TextStyle(color: Theme.of(context).colorScheme.error),
    ),
  );
}
