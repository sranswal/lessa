import 'dart:async';
import 'dart:convert';
import 'dart:math' as math;
import 'dart:typed_data';

import 'package:flutter/material.dart';

import 'lesson_audio.dart';
import 'live_teacher.dart';
import 'workspace_api.dart';

class TeacherStudio extends StatefulWidget {
  const TeacherStudio({super.key, required this.api});

  final WorkspaceApi api;

  @override
  State<TeacherStudio> createState() => _TeacherStudioState();
}

class _TeacherStudioState extends State<TeacherStudio> {
  static const fields = {
    'name': 'Teacher name',
    'introduction': 'Short introduction',
    'visual_identity': 'Visual identity and framing',
    'profile_image': 'Approved profile image HTTPS URL',
    'personality': 'Personality',
    'teaching_style': 'Teaching style',
  };
  final _fields = {
    for (final name in fields.keys) name: TextEditingController(),
  };
  final _samples = <(String, String), Uint8List>{};
  late final _audio = LessonAudio(
    onSpeaking: (_) {},
    onAmplitude: (_) {},
    onError: (error) {
      if (mounted) setState(() => _message = error);
    },
  );
  Json? _studio;
  Json? _teacher;
  List<Json> _avatars = [];
  List<String> _catalogProblems = [];
  Set<String> _languages = {};
  String _voice = '';
  String _sampleLanguage = 'English';
  String? _candidate;
  String? _auditionCandidate;
  String? _message;
  bool _busy = false;
  bool _confirmPair = false;
  bool _ready = false;
  bool _soundRequired = false;
  bool _sendingSample = false;
  bool _listening = false;
  String _avatarSearch = '';
  LiveTeacher? _preview;
  String? _session;
  Timer? _expires;

  WorkspaceApi get _api => widget.api;
  List<Json> get _teachers =>
      (_studio?['teachers'] as List? ?? []).cast<Json>();
  bool get _approved =>
      _teacher?['pairing_approved'] == true &&
      _teacher?['voice'] == _voice &&
      _teacher?['candidate_avatar'] == _candidate;

  @override
  void initState() {
    super.initState();
    unawaited(_load());
  }

  Future<void> _run(Future<void> Function() operation) async {
    if (_busy) return;
    setState(() {
      _busy = true;
      _message = null;
    });
    try {
      await operation();
    } catch (error) {
      if (mounted) {
        setState(
          () => _message = error is WorkspaceException
              ? error.message
              : 'The Studio could not finish this action.',
        );
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _load() => _run(() async {
    final studio = await _api.teacherStudio();
    if (!mounted) return;
    setState(() {
      _studio = studio;
      _select(_teachers.first);
    });
    await _refreshAvatars();
  });

  Future<void> _refreshAvatars() async {
    final catalog = await _api.studioAvatars();
    if (!mounted) return;
    setState(() {
      _avatars = (catalog['candidates'] as List).cast<Json>();
      _catalogProblems = (catalog['problems'] as List).cast<String>();
      if (!_avatars.any((avatar) => avatar['id'] == _auditionCandidate)) {
        _auditionCandidate =
            _avatars
                    .where((avatar) => avatar['available'] == true)
                    .firstOrNull?['id']
                as String?;
      }
    });
  }

  void _select(Json teacher) {
    _teacher = teacher;
    for (final entry in _fields.entries) {
      entry.value.text = teacher[entry.key] as String? ?? '';
    }
    _voice = teacher['voice'] as String;
    _candidate = teacher['candidate_avatar'] as String?;
    _languages = (teacher['languages'] as List).cast<String>().toSet();
    _confirmPair = false;
  }

  Future<void> _save() => _run(() async {
    final teacher = _teacher!;
    final saved = await _api.saveTeacher(teacher['subject_id'] as String, {
      'revision': teacher['revision'],
      for (final entry in _fields.entries) entry.key: entry.value.text.trim(),
      'voice': _voice,
      'languages': _languages.toList(),
      'candidate_avatar': _candidate,
      'approve_pair': _confirmPair,
    });
    if (!mounted) return;
    setState(() {
      final index = _teachers.indexWhere(
        (item) => item['subject_id'] == saved['subject_id'],
      );
      _teachers[index] = saved;
      _select(saved);
      _message = 'Saved for future classes.';
    });
  });

  Future<bool> _authorize(String title, String detail) async =>
      await showDialog<bool>(
        context: context,
        builder: (dialog) => AlertDialog(
          title: Text(title),
          content: Text(detail),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(dialog, false),
              child: const Text('Cancel'),
            ),
            FilledButton(
              onPressed: () => Navigator.pop(dialog, true),
              child: const Text('Authorize and start'),
            ),
          ],
        ),
      ) ??
      false;

  Future<void> _voiceAudition() async {
    final key = (_voice, _sampleLanguage);
    final authorized = await _authorize(
      'Generate Gemini Live sample?',
      'This sends the displayed sentence to Gemini Live and may incur Gemini API charges.',
    );
    if (!mounted || !authorized) return;
    await _run(() async {
      await _audio.initialize();
      final result = await _api.auditionVoice(
        key.$1,
        key.$2,
        authorizeCost: authorized,
      );
      if (!mounted) return;
      final bytes = base64Decode(result['pcm'] as String);
      setState(() => _samples[key] = bytes);
      _play(bytes);
    });
  }

  void _play(Uint8List pcm) {
    _audio.cancel();
    _audio.add(pcm);
    _audio.finishTurn();
  }

  Future<void> _videoAudition(Json candidate) async {
    final sandbox = candidate['kind'] == 'sandbox';
    final authorized =
        !sandbox &&
        await _authorize(
          'Start LiveAvatar audition?',
          'This starts a paid LiveAvatar Lite session for up to 60 seconds. It uses LiveAvatar credits.',
        );
    if (!mounted || (!sandbox && !authorized)) return;
    await _run(() async {
      final result = await _api.auditionAvatar(
        candidate['id'] as String,
        authorizeCost: authorized,
      );
      final session = result['session_id'] as String;
      if (!mounted) {
        await _api.stopAudition(session);
        return;
      }
      _session = session;
      _expires = Timer(
        Duration(seconds: result['duration_seconds'] as int),
        () => unawaited(_endPreview('Audition reached its time limit.')),
      );
      setState(() {
        _preview = LiveAvatarTeacher(result, (event, _) {
          if (!mounted || _session != session) return;
          if (event == 'ready') {
            setState(() => _ready = true);
          } else if (event == 'sound_required') {
            setState(() => _soundRequired = true);
          } else if (const {
            'startup_timeout',
            'error',
            'provider_disconnected',
            'media_failure',
            'bridge_failure',
          }.contains(event)) {
            unawaited(
              _endPreview(
                'Video audition ended (${event.replaceAll('_', ' ')}).',
              ),
            );
          }
        });
      });
    });
  }

  Future<void> _sendSample(Uint8List pcm) async {
    final preview = _preview;
    if (preview == null || !_ready || _sendingSample) return;
    setState(() => _sendingSample = true);
    _audio.cancel();
    preview.enableSound();
    for (
      var offset = 0;
      offset < pcm.length && identical(_preview, preview);
      offset += 14400
    ) {
      preview.speech(
        base64Encode(
          Uint8List.sublistView(
            pcm,
            offset,
            math.min(offset + 14400, pcm.length),
          ),
        ),
      );
      await Future<void>.delayed(const Duration(milliseconds: 240));
    }
    if (identical(_preview, preview)) {
      preview.finishSpeech();
      if (mounted) setState(() => _sendingSample = false);
    }
  }

  Future<void> _endPreview([String? message]) async {
    final session = _session;
    _session = null;
    _expires?.cancel();
    _preview?.dispose();
    _preview = null;
    _ready = _soundRequired = _sendingSample = _listening = false;
    if (mounted) setState(() => _message = message);
    if (session != null) {
      try {
        await _api.stopAudition(session);
      } catch (_) {
        if (mounted) {
          setState(
            () => _message =
                'Video closed. The provider lease will expire automatically.',
          );
        }
      }
    }
  }

  @override
  void dispose() {
    final session = _session;
    _session = null;
    _expires?.cancel();
    _preview?.dispose();
    if (session != null) {
      unawaited(_api.stopAudition(session).catchError((Object _) {}));
    }
    unawaited(_audio.dispose());
    for (final field in _fields.values) {
      field.dispose();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Teacher Studio')),
    body: Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 1160),
        child: ListView(
          padding: const EdgeInsets.all(24),
          children: [
            if (_busy) const LinearProgressIndicator(),
            if (_message case final message?)
              Semantics(liveRegion: true, child: Text(message)),
            if (_teacher == null)
              if (!_busy)
                OutlinedButton(
                  onPressed: _load,
                  child: const Text('Reload Studio'),
                ),
            if (_teacher != null) ...[
              Text(
                'Subject teachers',
                style: Theme.of(context).textTheme.headlineMedium,
              ),
              const SizedBox(height: 16),
              DropdownButtonFormField<String>(
                initialValue: _teacher!['subject_id'] as String,
                decoration: const InputDecoration(
                  labelText: 'Subject assignment',
                ),
                items: [
                  for (final teacher in _teachers)
                    DropdownMenuItem(
                      value: teacher['subject_id'] as String,
                      child: Text(teacher['subject'] as String),
                    ),
                ],
                onChanged: _busy
                    ? null
                    : (id) => setState(
                        () => _select(
                          _teachers.firstWhere((t) => t['subject_id'] == id),
                        ),
                      ),
              ),
              const SizedBox(height: 20),
              LayoutBuilder(
                builder: (context, constraints) {
                  final profile = _profileForm();
                  final auditions = _auditions();
                  return constraints.maxWidth >= 810
                      ? Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          spacing: 28,
                          children: [
                            Expanded(child: profile),
                            Expanded(child: auditions),
                          ],
                        )
                      : Column(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          spacing: 24,
                          children: [profile, auditions],
                        );
                },
              ),
            ],
          ],
        ),
      ),
    ),
  );

  Widget _profileForm() => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    spacing: 12,
    children: [
      Text('Identity', style: Theme.of(context).textTheme.titleLarge),
      for (final entry in fields.entries)
        TextField(
          controller: _fields[entry.key],
          enabled: !_busy,
          decoration: InputDecoration(labelText: entry.value),
        ),
      Wrap(
        spacing: 8,
        children: [
          for (final language in const ['English', 'Hindi', 'Hinglish'])
            FilterChip(
              label: Text(language),
              selected: _languages.contains(language),
              onSelected: _busy
                  ? null
                  : (selected) => setState(() {
                      if (selected) {
                        _languages.add(language);
                      } else if (_languages.length > 1) {
                        _languages.remove(language);
                      }
                    }),
            ),
        ],
      ),
      Text(
        _approved
            ? 'Face–voice pairing approved'
            : _candidate == null
            ? 'Voice identity · no approved avatar'
            : 'Face–voice pairing pending',
      ),
      if (_candidate != null) ...[
        SelectableText('LiveAvatar · $_candidate'),
        if (!_approved)
          CheckboxListTile(
            contentPadding: EdgeInsets.zero,
            title: Text(
              'I reviewed this face and the $_voice voice together. Approve this pairing.',
            ),
            value: _confirmPair,
            onChanged: _busy
                ? null
                : (value) => setState(() => _confirmPair = value ?? false),
          ),
        TextButton(
          onPressed: _busy
              ? null
              : () => setState(() {
                  _candidate = null;
                  _confirmPair = false;
                }),
          child: const Text('Remove avatar assignment'),
        ),
      ],
      FilledButton(
        onPressed: _busy ? null : _save,
        child: const Text('Save teacher'),
      ),
    ],
  );

  Widget _auditions() {
    final matching = _avatars
        .where(
          (avatar) =>
              avatar['id'] == _auditionCandidate ||
              '${avatar['name']} ${avatar['kind']}'.toLowerCase().contains(
                _avatarSearch,
              ),
        )
        .toList();
    final sample = _samples[(_voice, _sampleLanguage)];
    final candidate = _avatars
        .where((avatar) => avatar['id'] == _auditionCandidate)
        .firstOrNull;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      spacing: 12,
      children: [
        Text(
          'Gemini Live voice',
          style: Theme.of(context).textTheme.titleLarge,
        ),
        DropdownButtonFormField<String>(
          key: ValueKey(_teacher!['subject_id']),
          initialValue: _voice,
          decoration: const InputDecoration(labelText: 'Voice'),
          items: [
            for (final voice in (_studio!['voices'] as List).cast<String>())
              DropdownMenuItem(value: voice, child: Text(voice)),
          ],
          onChanged: _busy
              ? null
              : (voice) => setState(() {
                  _voice = voice!;
                  _confirmPair = false;
                }),
        ),
        SegmentedButton<String>(
          segments: [
            for (final language in const ['English', 'Hindi', 'Hinglish'])
              ButtonSegment(value: language, label: Text(language)),
          ],
          selected: {_sampleLanguage},
          onSelectionChanged: _busy
              ? null
              : (choice) => setState(() => _sampleLanguage = choice.single),
        ),
        Text((_studio!['samples'] as Json)[_sampleLanguage] as String),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            OutlinedButton.icon(
              onPressed: _busy || _studio!['voice_configured'] != true
                  ? null
                  : _voiceAudition,
              icon: const Icon(Icons.graphic_eq),
              label: const Text('Generate voice sample'),
            ),
            if (sample != null)
              TextButton(
                onPressed: () => _play(sample),
                child: const Text('Replay sample'),
              ),
          ],
        ),
        if (_studio!['voice_configured'] != true)
          const Text('Gemini Live is unavailable on this server.'),
        const Divider(),
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Text(
              'LiveAvatar catalog',
              style: Theme.of(context).textTheme.titleLarge,
            ),
            IconButton(
              onPressed: _busy ? null : () => _run(_refreshAvatars),
              tooltip: 'Refresh provider catalog',
              icon: const Icon(Icons.refresh),
            ),
          ],
        ),
        for (final problem in _catalogProblems) Text(problem),
        if (_avatars.length > 8)
          TextField(
            onChanged: (value) =>
                setState(() => _avatarSearch = value.trim().toLowerCase()),
            decoration: const InputDecoration(
              labelText: 'Search avatar names or asset types',
            ),
          ),
        if (_avatars.isNotEmpty)
          DropdownButtonFormField<String>(
            key: ValueKey(matching.map((avatar) => avatar['id']).join(',')),
            initialValue: _auditionCandidate,
            isExpanded: true,
            decoration: const InputDecoration(labelText: 'Avatar candidate'),
            items: [
              for (final avatar in matching)
                DropdownMenuItem(
                  value: avatar['id'] as String,
                  child: Text(
                    '${avatar['name']} · ${avatar['kind']} · ${avatar['availability']}',
                    overflow: TextOverflow.ellipsis,
                  ),
                ),
            ],
            onChanged: _busy || _preview != null
                ? null
                : (id) => setState(() => _auditionCandidate = id),
          ),
        if (candidate?['thumbnail'] case final String image)
          Image.network(
            image,
            height: 130,
            errorBuilder: (_, _, _) => const SizedBox.shrink(),
          ),
        if (candidate != null)
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              OutlinedButton(
                onPressed:
                    _busy || _preview != null || candidate['available'] != true
                    ? null
                    : () => _videoAudition(candidate),
                child: Text(
                  candidate['kind'] == 'sandbox'
                      ? 'Start free sandbox preview'
                      : 'Audition avatar with credits',
                ),
              ),
              if (candidate['kind'] != 'sandbox')
                TextButton(
                  onPressed: _busy || candidate['available'] != true
                      ? null
                      : () => setState(() {
                          _candidate = candidate['id'] as String;
                          _fields['profile_image']!.text =
                              candidate['thumbnail'] as String? ?? '';
                          _confirmPair = false;
                        }),
                  child: const Text('Select for pairing'),
                ),
            ],
          ),
        if (_preview case final preview?) ...[
          LiveTeacherSurface(key: ValueKey(_session), teacher: preview),
          Text(_ready ? 'Video connected' : 'Connecting video…'),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              TextButton(
                onPressed: _endPreview,
                child: const Text('End preview'),
              ),
              if (_ready)
                TextButton(
                  onPressed: () {
                    setState(() => _listening = !_listening);
                    preview.present(
                      TeachingPresentation(
                        speech: _listening
                            ? TeacherSpeech.listening
                            : TeacherSpeech.silent,
                        attention: TeacherAttention.student,
                        action: TeacherAction.explaining,
                        expression: TeacherExpression.attentive,
                      ),
                    );
                  },
                  child: Text(
                    _listening ? 'Stop listening pose' : 'Try listening pose',
                  ),
                ),
              if (_soundRequired)
                TextButton(
                  onPressed: preview.enableSound,
                  child: const Text('Enable preview sound'),
                ),
              if (sample != null)
                FilledButton.tonal(
                  onPressed: !_ready || _sendingSample
                      ? null
                      : () => _sendSample(sample),
                  child: const Text('Play voice through avatar'),
                ),
            ],
          ),
        ],
      ],
    );
  }
}
