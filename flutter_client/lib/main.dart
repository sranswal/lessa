import 'dart:async';
import 'dart:convert';
import 'dart:js_interop';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter/scheduler.dart';
import 'package:record/record.dart';

import 'lessa_theme.dart';
import 'lesson_audio.dart';
import 'lesson_socket.dart';
import 'whiteboard.dart';
import 'teaching_state.dart';
import 'live_teacher.dart';
import 'presentation_timeline.dart';
import 'workspace.dart';
import 'adaptive_workspace.dart';
import 'lesson_recap.dart';
import 'workspace_api.dart';

const _configuredServerUrl = String.fromEnvironment(
  'LESSA_WS_URL',
  defaultValue: 'ws://127.0.0.1:8765/ws/lesson',
);

@JS('location.origin')
external String get _browserOrigin;

String get serverUrl {
  if (_configuredServerUrl != 'same-origin') return _configuredServerUrl;
  final origin = Uri.parse(_browserOrigin);
  return origin
      .replace(
        scheme: origin.scheme == 'https' ? 'wss' : 'ws',
        path: '/ws/lesson',
      )
      .toString();
}

@JS('navigator.mediaDevices')
external _MediaDevices? get _browserMediaDevices;

extension type _MediaDevices(JSObject _) implements JSObject {
  external void addEventListener(String type, JSFunction listener);
  external void removeEventListener(String type, JSFunction listener);
}

void main() => runApp(LessaApp(api: WorkspaceApi(serverUrl)));

class LessaApp extends StatelessWidget {
  const LessaApp({super.key, required this.api});
  final WorkspaceApi api;

  @override
  Widget build(BuildContext context) => MaterialApp(
    debugShowCheckedModeBanner: false,
    title: 'Lessa',
    theme: lessaTheme(),
    home: WorkspaceHome(
      api: api,
      lessonBuilder: (api, thread, voiceCheck) =>
          LessonPage(api: api, thread: thread, voiceCheck: voiceCheck),
    ),
  );
}

enum LessonState {
  disconnected('Disconnected'),
  connecting('Connecting'),
  reconnecting('Reconnecting'),
  ready('Ready'),
  listening('Listening'),
  thinking('Thinking'),
  speaking('Speaking'),
  interrupted('Interrupted'),
  error('Error');

  const LessonState(this.label);
  final String label;
}

class LessonPage extends StatefulWidget {
  const LessonPage({
    super.key,
    required this.api,
    required this.thread,
    this.voiceCheck = false,
  });
  final WorkspaceApi api;
  final Json thread;
  final bool voiceCheck;

  @override
  State<LessonPage> createState() => _LessonPageState();
}

class _LessonPageState extends State<LessonPage>
    with SingleTickerProviderStateMixin {
  final _composer = TextEditingController();
  final _composerFocus = FocusNode();
  Json? _recap;
  bool _recapDismissed = false;
  String? _submittedDraft;
  final _record = AudioRecorder();
  final _board = <BoardItem>[];
  final _boardRevision = BoardRevision();
  final _lessonTimeline = PresentationTimeline();
  int _presentationTurn = 0;
  bool _presentationComplete = false;
  late final Ticker _inkTicker = createTicker((_) {
    setState(_lessonTimeline.settleMotions);
    if (_lessonTimeline.motions.isEmpty) {
      _inkTicker.stop();
      _present();
    }
  });
  Timer? _boardTimer;
  Timer? _interruptionTimer;
  Timer? _focusTimer;
  String? _boardFocus;
  final _videoSurface = GlobalKey();
  LiveTeacher? _liveTeacher;
  String? _videoSession;
  String? _videoMessage;
  Json? _sessionTeacher;
  bool _expandTeacher = false;
  Timer? _videoExpiry;
  Stopwatch? _videoClock;
  Duration? _videoDuration;
  Completer<bool>? _videoReady;
  bool _openingVideo = false;
  bool _enableVideoSound = false;
  bool _videoTurn = false;
  bool _voiceTurn = false;
  bool _skipAudioTurn = false;
  int _videoGeneration = 0;
  late final LessonSocket _socket;
  late final LessonAudio _audio;
  StreamSubscription<Uint8List>? _mic;
  Future<void>? _stoppingMic;
  Completer<bool>? _ready;
  Completer<void>? _ending;
  LessonState _state = LessonState.disconnected;
  LearningLevel _level = LearningLevel.beginner;
  TeachingState? _teaching;
  Json? _learner;
  late List<Json> _history;
  late bool _startWithCheck = widget.voiceCheck;
  bool _connected = false;
  bool _hasConnected = false;
  bool _busy = false;
  bool _speaking = false;
  bool _disposed = false;
  bool _audioReady = false;
  bool _chat = false;
  bool _tutorMuted = false;
  bool _demo = false;
  bool _captions = false;
  bool _hasGreeted = false;
  JSFunction? _deviceListener;
  List<InputDevice> _inputs = [];
  InputDevice? _input;
  String? _error;
  String _student = '';
  String _teacher = '';
  bool _studentClosed = true;
  bool _teacherClosed = true;

  bool get _usable => mounted && !_disposed;
  LessonState get _idle =>
      _mic != null || _demo ? LessonState.listening : LessonState.ready;
  String get _topic => widget.thread['last_topic'] as String;
  Json? get _identity => _sessionTeacher ?? widget.thread['teacher'] as Json?;
  String get _teacherName => _identity?['name'] as String? ?? 'Lessa';
  String? get _videoMode => _identity?['video_mode'] as String?;
  bool get _canShowVideo => _videoMode == 'approved' || _videoMode == 'sandbox';

  @override
  void initState() {
    super.initState();
    _composer.text = (widget.thread['draft'] as String?) ?? '';
    _level = LearningLevel.values.byName(widget.thread['level'] as String);
    _history = (widget.thread['messages'] as List).cast<Json>();
    _learner = widget.thread['learner'] as Json?;
    _recap = widget.thread['recap'] as Json?;
    _restoreBoard(widget.thread['board']);
    _socket = LessonSocket(
      onEvent: _receive,
      onError: _showError,
      onDisconnect: _disconnect,
    );
    _audio = LessonAudio(
      onSpeaking: _onSpeaking,
      onAmplitude: (_) {},
      onError: _showError,
    );
    if (widget.thread['start_video'] == true && _videoMode == 'approved') {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (_usable) unawaited(_startVideoLesson());
      });
    } else if (widget.thread['start'] == true ||
        (widget.voiceCheck && widget.thread['demo_mode'] == false)) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (_usable) {
          unawaited(_startLesson(voice: widget.thread['demo_mode'] != true));
        }
      });
    }
  }

  Future<void> _startVideoLesson() async {
    if (_busy || _openingVideo || _speaking || _chat || _liveTeacher != null) {
      return;
    }
    markTeacherTiming('requested');
    final playback = _connected ? null : _prepareVoice();
    final permission = _connected ? null : _requestMic();
    final generation = ++_videoGeneration;
    final clock = _videoClock = Stopwatch()..start();
    setState(() {
      _openingVideo = true;
      _videoMessage = 'Connecting teacher video…';
    });
    try {
      final media = await widget.api.startTeacherVideo(
        widget.thread['id'] as String,
        _identity?['revision'] as int? ?? 0,
      );
      final id = media['session_id'] as String;
      if (!_usable || generation != _videoGeneration) {
        unawaited(_stopVideoLease(id));
        return;
      }
      _videoSession = id;
      final duration = _videoDuration = Duration(
        seconds: media['duration_seconds'] as int,
      );
      _videoExpiry = Timer(duration - clock.elapsed, () {
        if (_usable && generation == _videoGeneration) {
          _onVideoEvent('expired', clock.elapsedMilliseconds);
        }
      });
      final ready = _videoReady = Completer<bool>();
      setState(() {
        _liveTeacher = LiveAvatarTeacher(media, (event, milliseconds) {
          if (_usable && generation == _videoGeneration) {
            _onVideoEvent(event, milliseconds);
          }
        });
      });
      if (!await ready.future.timeout(const Duration(seconds: 17))) {
        if (_usable &&
            !_connected &&
            !_openingVideo &&
            _videoSession == null &&
            generation + 1 == _videoGeneration &&
            _videoMessage != null) {
          await _startLesson(playback: playback, permission: permission);
        }
        return;
      }
      if (!_usable || generation != _videoGeneration) return;
      setState(() {
        _openingVideo = false;
        _videoMessage = _videoMode == 'sandbox'
            ? 'LiveAvatar technical preview · provider face · up to 60 seconds'
            : null;
      });
      if (!_connected) {
        await _startLesson(playback: playback, permission: permission);
      }
    } catch (error) {
      if (!_usable || generation != _videoGeneration) return;
      _stopVideo();
      setState(() {
        _openingVideo = false;
        _videoMessage = error is WorkspaceException && error.status == 404
            ? 'Teacher video is not configured. Voice and Chat Mode are available.'
            : 'Teacher video could not connect.';
      });
      if (!_connected) {
        await _startLesson(playback: playback, permission: permission);
      }
    }
  }

  void _onVideoEvent(String event, int milliseconds) {
    _debug(
      'teacher video $event at ${milliseconds}ms since adapter start '
      '(${_lessonTimeline.elapsed.inMilliseconds}ms lesson clock)',
    );
    switch (event) {
      case 'ready':
        if (_videoReady case final ready? when !ready.isCompleted) {
          ready.complete(true);
        }
        _present();
      case 'speaking':
        _onSpeaking(true);
      case 'silent':
        if (_speaking) _onSpeaking(false);
      case 'sound_required':
        setState(() => _enableVideoSound = true);
      case 'error':
      case 'provider_disconnected':
      case 'media_failure':
      case 'bridge_failure':
      case 'startup_timeout':
      case 'expired':
        final duration = _videoDuration;
        final elapsed = _videoClock?.elapsed;
        final expired =
            event == 'expired' ||
            (event == 'provider_disconnected' &&
                duration != null &&
                elapsed != null &&
                elapsed >= duration - const Duration(seconds: 3));
        final connected = _connected;
        final skip = _videoTurn;
        _stopVideo();
        setState(() {
          _openingVideo = false;
          _skipAudioTurn = skip;
          _videoMessage = expired
              ? (_videoMode == 'sandbox'
                    ? 'Sandbox preview ended.'
                    : 'Teacher video time limit reached.')
              : switch (event) {
                  'media_failure' => 'Teacher video lost its media connection.',
                  'bridge_failure' =>
                    'Teacher video lost its audio connection.',
                  'startup_timeout' =>
                    'Teacher video took too long to connect.',
                  _ => 'Teacher video disconnected before its time limit.',
                };
          if (connected) {
            _videoMessage =
                '$_videoMessage Voice continues with the next reply.';
          }
        });
        if (_speaking) _onSpeaking(false);
        if (connected) unawaited(_prepareVoice());
    }
  }

  Future<void> _stopVideoLease(String session) async {
    try {
      await widget.api.stopTeacherVideo(widget.thread['id'] as String, session);
    } catch (_) {
      _debug('teacher video stop request failed');
    }
  }

  void _stopVideo() {
    if (_liveTeacher != null) markTeacherTiming('surface_closed');
    _videoGeneration++;
    _videoExpiry?.cancel();
    _videoExpiry = null;
    _videoClock = null;
    _videoDuration = null;
    _liveTeacher?.dispose();
    _liveTeacher = null;
    _videoTurn = _enableVideoSound = _skipAudioTurn = false;
    if (_videoReady case final ready? when !ready.isCompleted) {
      ready.complete(false);
    }
    _videoReady = null;
    if (_videoSession case final session?) unawaited(_stopVideoLease(session));
    _videoSession = null;
  }

  void _present({TeacherAction? action}) {
    final thinking = _state == LessonState.thinking;
    final reaction = _teaching?.reaction;
    final active = _lessonTimeline.motions.lastOrNull;
    final element = active?.elementId ?? _boardFocus;
    _liveTeacher?.present(
      TeachingPresentation(
        speech: switch (_state) {
          LessonState.interrupted => TeacherSpeech.interrupted,
          _ when _speaking => TeacherSpeech.speaking,
          _ when thinking => TeacherSpeech.thinking,
          _ when !_teacherClosed => TeacherSpeech.pausing,
          _ when _teaching?.question != null => TeacherSpeech.waiting,
          _ when _mic != null => TeacherSpeech.listening,
          _ => TeacherSpeech.silent,
        },
        attention: element != null
            ? TeacherAttention.boardElement
            : TeacherAttention.student,
        action:
            action ??
            switch (active?.action) {
              BoardPresentationAction.demonstrate => TeacherAction.drawing,
              BoardPresentationAction.write => TeacherAction.writing,
              BoardPresentationAction.highlight => TeacherAction.highlighting,
              null => switch (_teaching?.strategy) {
                'demonstrate' => TeacherAction.demonstrating,
                'simplify' => TeacherAction.simplifying,
                'correct_misconception' => TeacherAction.correcting,
                'recap' => TeacherAction.recapping,
                _ when reaction == CheckReaction.correct =>
                  TeacherAction.encouraging,
                _ when reaction == CheckReaction.incorrect =>
                  TeacherAction.correcting,
                _ when _teaching?.question != null => TeacherAction.asking,
                _ => TeacherAction.explaining,
              },
            },
        expression: switch (reaction) {
          CheckReaction.correct => TeacherExpression.encouraging,
          CheckReaction.incorrect => TeacherExpression.thoughtful,
          null =>
            thinking
                ? TeacherExpression.thoughtful
                : (_mic != null
                      ? TeacherExpression.attentive
                      : TeacherExpression.neutral),
        },
        boardElement: element,
      ),
    );
  }

  void _debug(String message) {
    if (kDebugMode) debugPrint('Lessa: $message');
  }

  Future<bool> _prepareVoice() async {
    try {
      await _audio.initialize();
      _audioReady = true;
      return true;
    } catch (_) {
      _showError(
        'Chrome could not start audio playback. Reload the page and try again.',
      );
      return false;
    }
  }

  Future<bool> _requestMic() async {
    if (kIsWeb &&
        Uri.base.scheme != 'https' &&
        !['localhost', '127.0.0.1', '::1'].contains(Uri.base.host)) {
      _showError('Chrome requires HTTPS or localhost for microphone access.');
      return false;
    }
    try {
      if (!await _record.hasPermission()) {
        _showError(
          'Microphone access was denied or no input is available. Check Chrome site permissions and your selected microphone.',
        );
        return false;
      }
      return true;
    } catch (_) {
      _showError(
        'Microphone capture is unavailable. Open Lessa in Chrome on localhost or HTTPS.',
      );
      return false;
    }
  }

  Future<void> _startLesson({
    bool voice = true,
    Future<bool>? playback,
    Future<bool>? permission,
  }) async {
    if (_busy || _openingVideo || _connected) return;
    if (voice && widget.thread['demo_mode'] == true) {
      _showError(
        'Demo supports Chat Mode. Voice requires a Gemini Live connection.',
      );
      return;
    }
    _lessonTimeline.start();
    setState(() {
      _busy = true;
      _error = null;
      _state = _hasConnected
          ? LessonState.reconnecting
          : LessonState.connecting;
      _chat = !voice;
    });
    // Start Chrome audio setup and request capture from the Start Learning gesture.
    final preparePlayback =
        playback ??
        (voice && _liveTeacher == null ? _prepareVoice() : Future.value(voice));
    final requestPermission =
        permission ?? (voice ? _requestMic() : Future.value(false));
    try {
      await _stoppingMic;
      if (!_usable) return;
      final thread = await widget.api.thread(widget.thread['id'] as String);
      if (!_usable) return;
      setState(() {
        _history = (thread['messages'] as List).cast<Json>();
        _recap = thread['recap'] as Json?;
        _student = _teacher = '';
      });
      final ready = _ready = Completer<bool>();
      await _socket.connect(
        baseUrl: serverUrl,
        topic: _topic,
        mode: voice ? 'live' : 'auto',
        interaction: voice ? 'voice' : 'chat',
        level: _level.name,
        threadId: widget.thread['id'] as String,
        token: widget.api.token,
      );
      if (!await ready.future.timeout(const Duration(seconds: 20))) return;
      final canPlay = await preparePlayback;
      if (voice && !_startWithCheck && !_hasGreeted && _recap == null) {
        _hasGreeted = true;
        _socket.send({'type': 'start_greeting'});
      }
      final canRecord = await requestPermission;
      if (canRecord && _usable) await _refreshInputs();
      if (voice && _startWithCheck && _usable && _connected) {
        _requestVoiceCheck();
        _startWithCheck = false;
      }
      if (canPlay && canRecord && _usable && _connected) {
        await _startMic();
      }
    } catch (_) {
      if (_error == null) {
        _showError(
          'Could not start the lesson. Check the backend and try again.',
        );
      }
      _connected = false;
      await _socket.close();
    } finally {
      _ready = null;
      if (_usable) {
        setState(() {
          if (!_connected) _stopVideo();
          _busy = false;
        });
      }
    }
  }

  Future<void> _refreshInputs() async {
    try {
      final devices = await _record.listInputDevices();
      if (!_usable) return;
      final previous = _input;
      final selected = devices.where((d) => d.id == previous?.id).firstOrNull;
      setState(() {
        _inputs = devices;
        _input = selected;
      });
      if (previous != null && selected == null && _mic != null) {
        await _stopMic();
        if (_usable && _connected && !_chat) {
          _socket.send({'type': 'audio_end'});
          _showError(
            'The selected microphone was removed. Choose an input and enable your microphone.',
          );
        }
      }
      if (kIsWeb && _deviceListener == null) {
        _deviceListener = ((JSAny? _) {
          if (_usable && !_chat) unawaited(_refreshInputs());
        }).toJS;
        _browserMediaDevices?.addEventListener(
          'devicechange',
          _deviceListener!,
        );
      }
    } catch (_) {
      // A browser may expose only its currently selected default input.
    }
  }

  Future<void> _switchInteraction(bool chat) async {
    if (_busy || chat == _chat) return;
    if (!chat && _demo) {
      _showError(
        'Demo supports Chat Mode. Voice requires a Gemini Live connection.',
      );
      return;
    }
    if (!_connected) {
      await _startLesson(voice: !chat);
      return;
    }
    setState(() => _busy = true);
    _stopVideo();
    _speaking = false;
    _audio.cancel();
    _cancelBoardUpdates();
    final ending = _ending = Completer<void>();
    await _stopMic();
    if (!_usable) return;
    _socket.send({'type': 'end_lesson'});
    await ending.future.timeout(const Duration(seconds: 4), onTimeout: () {});
    _ending = null;
    await _socket.close();
    if (!_usable) return;
    setState(() {
      _busy = false;
      _connected = false;
    });
    await _startLesson(voice: !chat);
  }

  Future<void> _selectInput(InputDevice? device) async {
    final active = _mic != null;
    setState(() {
      _input = device;
      _busy = true;
    });
    try {
      if (active) {
        await _stopMic();
        if (_usable && _connected) {
          _socket.send({'type': 'audio_end'});
          await _startMic();
        }
      }
    } finally {
      if (_usable) setState(() => _busy = false);
    }
  }

  Future<void> _startMic() async {
    if (!_usable || !_connected) return;
    try {
      final stream = await _record.startStream(
        RecordConfig(
          device: _input,
          encoder: AudioEncoder.pcm16bits,
          sampleRate: 16000,
          numChannels: 1,
          echoCancel: true,
          noiseSuppress: true,
        ),
      );
      if (!_usable || !_connected) {
        await _record.stop();
        return;
      }
      _mic = stream.listen(
        (pcm) {
          if (_connected && pcm.isNotEmpty) {
            _socket.send({'type': 'audio_chunk', 'data': base64Encode(pcm)});
          }
        },
        onError: (Object _) => _captureFailed(),
        onDone: _captureFailed,
      );
      _debug('microphone capture started');
      setState(() {
        _error = null;
        _state = _speaking ? LessonState.speaking : LessonState.listening;
      });
      _present();
    } catch (_) {
      _showError(
        'Could not capture audio. Check the microphone in Chrome and try again.',
      );
    }
  }

  void _captureFailed() {
    if (!_usable || !_connected) return;
    unawaited(_stopMic());
    _socket.send({'type': 'audio_end'});
    _showError(
      'Microphone capture stopped. Check your input device and try again.',
    );
  }

  Future<void> _stopMic() {
    final mic = _mic;
    if (mic == null) return _stoppingMic ?? Future.value();
    _mic = null;
    return _stoppingMic = _releaseMic(
      mic,
    ).whenComplete(() => _stoppingMic = null);
  }

  Future<void> _releaseMic(StreamSubscription<Uint8List> mic) async {
    try {
      await mic.cancel();
      await _record.stop();
      _debug('microphone capture stopped');
    } catch (_) {
      _showError('Chrome could not stop the microphone cleanly.');
    }
  }

  Future<void> _toggleMic() async {
    if (!_connected || _busy) return;
    setState(() => _busy = true);
    try {
      if (_mic != null) {
        await _stopMic();
        if (_usable && _connected) {
          _socket.send({'type': 'audio_end'});
          setState(
            () => _state = _speaking ? LessonState.speaking : LessonState.ready,
          );
        }
      } else if ((_liveTeacher != null ||
              _audioReady ||
              await _prepareVoice()) &&
          await _requestMic()) {
        await _startMic();
      }
    } finally {
      _present();
      if (_usable) setState(() => _busy = false);
    }
  }

  Future<void> _endLesson() async {
    if (_busy) return;
    final wasConnected = _connected;
    setState(() {
      _busy = true;
      _connected = false;
      _error = null;
      _state = LessonState.disconnected;
      _board.clear();
      _teaching = null;
      _student = _teacher = '';
      _composer.clear();
    });
    _audio.cancel();
    _stopVideo();
    _cancelBoardUpdates();
    await _stopMic();
    if (wasConnected && _socket.isOpen) {
      final ending = _ending = Completer<void>();
      _socket.send({'type': 'end_lesson'});
      await ending.future.timeout(const Duration(seconds: 4), onTimeout: () {});
      _ending = null;
    }
    await _socket.close();
    if (mounted && !_disposed) Navigator.of(context).pop();
  }

  void _disconnect(String message) {
    if (!_usable) return;
    if (_ending case final ending? when !ending.isCompleted) {
      ending.complete();
      return;
    }
    setState(() => _connected = false);
    _audio.cancel();
    _stopVideo();
    _speaking = false;
    _cancelBoardUpdates();
    unawaited(_stopMic());
    _submittedDraft = null;
    _showError(
      _error ??
          (_hasConnected
              ? 'Connection lost. Reconnect to load saved work. Check history before '
                    'sending an unfinished question again.'
              : message),
    );
    if (_ready case final ready? when !ready.isCompleted) ready.complete(false);
    _debug('lesson transport disconnected');
  }

  void _showError(String message) {
    if (!_usable) return;
    setState(() {
      _error = message;
      _state = LessonState.error;
    });
    _present();
  }

  void _onSpeaking(bool speaking) {
    _speaking = speaking;
    if (!_usable || !_connected) return;
    _recordPresentation(
      _lessonTimeline.signal(
        speaking
            ? PresentationSignal.speechStarted
            : PresentationSignal.speechStopped,
      ),
    );
    _debug(speaking ? 'playback started' : 'playback drained');
    setState(() {
      if (_state != LessonState.error) {
        _state = speaking ? LessonState.speaking : _idle;
      }
    });
    _present();
  }

  void _receive(Map<String, dynamic> event) {
    if (!_usable) return;
    if (event['turn_id'] case final int owner) {
      if (owner != _presentationTurn || _presentationComplete) return;
    }
    if (_ending != null && event['type'] != 'lesson_ended') return;
    if (!_connected &&
        !['connected', 'error', 'lesson_ended'].contains(event['type'])) {
      return;
    }
    switch (event['type']) {
      case 'turn_started':
        if (event['board'] != null) {
          setState(() => _restoreBoard(event['board']));
        }
        markTeacherTiming('turn_started');
      case 'connected':
        setState(() {
          if (event['teacher'] case final Json teacher) {
            if (_liveTeacher != null &&
                teacher['revision'] != _identity?['revision']) {
              _stopVideo();
              _videoMessage =
                  'Teacher identity was updated. This class will continue in Voice.';
            }
            _sessionTeacher = teacher;
          }
          _demo = event['mode'] == 'demo';
          _connected = true;
          _hasConnected = true;
          _teaching = null;
          _learner = event['learner'] as Json?;
          _restoreBoard(event['board']);
          _teacher = _student = '';
          _teacherClosed = _studentClosed = true;
          _state = _error == null ? _idle : LessonState.error;
        });
        if (_ready case final ready? when !ready.isCompleted) {
          ready.complete(true);
        }
        _debug('lesson session opened');
      case 'lesson_ended':
        if (_ending case final ending? when !ending.isCompleted) {
          ending.complete();
        }
      case 'teaching_state':
        final teaching = TeachingState.read(event);
        if (teaching != null) {
          setState(() {
            _teaching = teaching;
            _learner = event['learner'] as Json?;
          });
        }
      case 'whiteboard':
        markTeacherTiming('board_received');
        _queueBoardUpdate(event);
        _debug('whiteboard event received');
        return;
      case 'student_transcript':
        if (event['text'] case final String text) {
          setState(() {
            _student = _studentClosed ? text : _student + text;
            _studentClosed = false;
            if (_state == LessonState.interrupted) _state = _idle;
          });
        }
      case 'thinking':
        markTeacherTiming('thinking_received');
        if (!_speaking && _state != LessonState.error) {
          setState(() => _state = LessonState.thinking);
        }
      case 'assistant_transcript':
        _commitPendingBoard();
        if (event['text'] case final String text) {
          if (_teacherClosed) {
            _recordPresentation(
              _lessonTimeline.signal(PresentationSignal.firstCaption),
            );
          }
          setState(() {
            _teacher = _teacherClosed ? text : _teacher + text;
            _teacherClosed = false;
          });
        }
      case 'audio_out':
        _commitPendingBoard();
        if (_chat) return;
        if (_tutorMuted) _skipAudioTurn = true;
        if (_skipAudioTurn) return;
        if (event['data'] case final String encoded
            when event['sample_rate'] == 24000) {
          try {
            if (!_voiceTurn && !_videoTurn) {
              markTeacherTiming('first_audio_received');
            }
            if (_liveTeacher case final teacher?
                when !_openingVideo && !_voiceTurn) {
              _videoTurn = true;
              teacher.speech(encoded);
            } else {
              _voiceTurn = true;
              _audio.add(base64Decode(encoded));
            }
          } on FormatException {
            _showError('Received invalid playback audio.');
          }
        }
        return;
      case 'interrupted':
        _recordPresentation(
          _lessonTimeline.signal(PresentationSignal.interrupted),
        );
        _inkTicker.stop();
        _audio.cancel();
        _liveTeacher?.interrupt();
        _videoTurn = false;
        _voiceTurn = false;
        _skipAudioTurn = false;
        _teacherClosed = true;
        _debug('provider interrupted playback');
        setState(() {
          _state = LessonState.interrupted;
          _boardFocus = null;
        });
        _interruptionTimer?.cancel();
        _interruptionTimer = Timer(const Duration(milliseconds: 180), () {
          if (_usable && _connected && _state == LessonState.interrupted) {
            setState(() => _state = _idle);
            _present();
          }
        });
      case 'turn_complete':
        markTeacherTiming('turn_complete_received');
        _presentationComplete = true;
        _commitPendingBoard();
        if (_submittedDraft case final draft? when _composer.text == draft) {
          _composer.clear();
        }
        _submittedDraft = null;
        if (_liveTeacher case final teacher? when _videoTurn) {
          teacher.finishSpeech();
        } else {
          _audio.finishTurn();
        }
        _videoTurn = _voiceTurn = _skipAudioTurn = false;
        if (_student.isNotEmpty || _teacher.isNotEmpty) {
          setState(() {
            _history = [
              ..._history,
              if (_student.isNotEmpty) {'role': 'student', 'text': _student},
              if (_teacher.isNotEmpty) {'role': 'tutor', 'text': _teacher},
            ];
            _student = _teacher = '';
          });
        }
        _studentClosed = _teacherClosed = true;
        if (_state != LessonState.error &&
            _state != LessonState.interrupted &&
            !(_demo && _boardTimer != null)) {
          setState(() => _state = _speaking ? LessonState.speaking : _idle);
        }
      case 'error':
        _submittedDraft = null;
        if (event['message'] case final String message) _showError(message);
    }
    _present();
  }

  void _restoreBoard(Object? document) {
    _boardTimer?.cancel();
    _boardTimer = null;
    _lessonTimeline.start();
    _lessonTimeline.cancelMotions();
    restoreBoardDocument(_board, _boardRevision, document);
  }

  void _queueBoardUpdate(Map<String, dynamic> event) {
    _lessonTimeline.enqueueBoard(event);
    if (_boardTimer == null) _showBoardStep();
  }

  // Server board events precede their explanation. Commit their revisions
  // before presenting captions or speech, while retaining progressive ink.
  void _commitPendingBoard() {
    if (!_usable || !_connected) return;
    _boardTimer?.cancel();
    _boardTimer = null;
    while (_lessonTimeline.hasBoardSteps) {
      _showBoardStep();
      _boardTimer?.cancel();
      _boardTimer = null;
    }
  }

  void _showBoardStep() {
    _boardTimer = null;
    if (!_usable || !_connected) return;
    if (!_lessonTimeline.hasBoardSteps) {
      if (_demo && _presentationComplete && _state == LessonState.thinking && _teacherClosed) {
        setState(() => _state = _idle);
      }
      return;
    }
    PresentationCue? cue;
    setState(() {
      cue = _lessonTimeline.applyNextBoard(_board, _boardRevision);
      if (!_board.any(
        (item) =>
            item.id == _boardFocus &&
            (item.emphasized || item.highlightedSide != null),
      )) {
        _boardFocus = null;
      }
      if (cue?.boardAction == BoardPresentationAction.highlight) {
        _boardFocus = cue?.elementId;
        _focusTimer?.cancel();
        _focusTimer = Timer(const Duration(seconds: 3), () {
          if (_usable) {
            setState(() => _boardFocus = null);
            _present();
          }
        });
      }
    });
    if (cue case final applied?) {
      final owner = _presentationTurn;
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (_usable && _connected && owner == _presentationTurn) {
          markTeacherTiming('board_frame_completed');
        }
      });
      if (applied.motion != null && !_inkTicker.isActive) _inkTicker.start();
      _recordPresentation(applied);
      _present(
        action: switch (applied.boardAction) {
          BoardPresentationAction.demonstrate => TeacherAction.demonstrating,
          BoardPresentationAction.write => TeacherAction.writing,
          BoardPresentationAction.highlight => TeacherAction.highlighting,
          null => null,
        },
      );
    }
    // A tool can emit several events within a single Flutter frame.
    _boardTimer = Timer(PresentationTimeline.boardStepInterval, _showBoardStep);
  }

  void _recordPresentation(PresentationCue cue) {
    markTeacherTiming(cue.signal.mark);
    _debug(
      '${cue.signal.mark} at ${cue.elapsed.inMilliseconds}ms '
      '(presentation ${cue.sequence}, epoch ${cue.epoch})',
    );
  }

  void _cancelBoardUpdates() {
    _interruptionTimer?.cancel();
    _focusTimer?.cancel();
    _boardFocus = null;
    _boardTimer?.cancel();
    _boardTimer = null;
    _lessonTimeline.clear();
    _inkTicker.stop();
  }

  void _requestVoiceCheck() {
    if (!_connected) return;
    setState(() {
      if (_error == null) _state = LessonState.thinking;
    });
    _present();
    _socket.send({'type': 'voice_check'});
  }

  void _sendQuestion() {
    if (!_connected || _busy || (_submittedDraft != null && !_demo)) return;
    final draft = _composer.text;
    if (_submittedDraft == draft) return;
    if (draft.trim().isEmpty) {
      _showError('Enter a question before sending.');
      return;
    }
    if (_submitQuestion(draft.trim())) {
      if (_chat) {
        _submittedDraft = draft;
      } else {
        _composer.clear();
      }
    }
  }

  bool _submitQuestion(String text) {
    if (!_connected ||
        _busy ||
        (_chat && !_demo && _state == LessonState.thinking) ||
        text.isEmpty) {
      return false;
    }
    if (text.runes.length > 1500) {
      _showError('Keep questions to 1,500 characters.');
      return false;
    }
    if (_demo) {
      markTeacherTiming('interruption_requested');
      _cancelBoardUpdates();
      _audio.cancel();
      _liveTeacher?.interrupt();
      _videoTurn = _voiceTurn = _skipAudioTurn = false;
      _presentationTurn++;
      _presentationComplete = false;
      _teacher = '';
      markTeacherTiming('presentation_cancelled');
    }
    setState(() {
      _student = text;
      _studentClosed = _teacherClosed = true;
      _error = null;
      _state = _speaking ? LessonState.speaking : LessonState.thinking;
    });
    _present();
    markTeacherTiming('student_input_sent');
    _socket.send({'type': 'user_text', 'text': text,
      if (_demo) 'turn_id': _presentationTurn});
    return true;
  }

  @override
  void dispose() {
    _disposed = true;
    final listener = _deviceListener;
    if (kIsWeb && listener != null) {
      _browserMediaDevices?.removeEventListener('devicechange', listener);
    }
    _cancelBoardUpdates();
    _inkTicker.dispose();
    _stopVideo();
    unawaited(_socket.close());
    unawaited(_stopMic().whenComplete(_record.dispose));
    unawaited(_audio.dispose());
    _composer.dispose();
    _composerFocus.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      automaticallyImplyLeading: false,
      title: Row(
        children: [
          if (MediaQuery.sizeOf(context).width >= 480) ...[
            const LessaMark(width: 122),
            const SizedBox(width: 14),
          ],
          Flexible(
            child: Text(
              _connected ? _teaching?.topic ?? _topic : _topic,
              overflow: TextOverflow.ellipsis,
              style: Theme.of(context).textTheme.titleMedium,
            ),
          ),
        ],
      ),
      actions: [
        IconButton(
          onPressed: _showHistory,
          icon: const Icon(Icons.history),
          tooltip: 'Open conversation history',
        ),
        TextButton.icon(
          onPressed: _busy ? null : _endLesson,
          icon: Icon(
            _connected ? Icons.stop_circle_outlined : Icons.arrow_back,
          ),
          label: Text(
            _connected
                ? 'End Class'
                : 'Return to ${widget.thread['chapter_id'] == null ? 'workspace' : 'chapter'}',
          ),
        ),
        const SizedBox(width: 12),
      ],
    ),
    bottomNavigationBar: _connected
        ? SafeArea(
            minimum: const EdgeInsets.all(10),
            child: Wrap(
              alignment: WrapAlignment.center,
              crossAxisAlignment: WrapCrossAlignment.center,
              spacing: 8,
              runSpacing: 4,
              children: [
                if (!_chat) ...[
                  FilledButton.tonalIcon(
                    onPressed: _busy ? null : _toggleMic,
                    icon: Icon(_mic == null ? Icons.mic_off : Icons.mic),
                    label: Text(_mic == null ? 'Mic off' : 'Mic on'),
                  ),
                  FilledButton.tonalIcon(
                    onPressed: () {
                      setState(() => _tutorMuted = !_tutorMuted);
                      if (_tutorMuted) {
                        _audio.cancel();
                        _skipAudioTurn = _videoTurn;
                      }
                      _liveTeacher?.mute(_tutorMuted);
                    },
                    icon: Icon(
                      _tutorMuted ? Icons.volume_off : Icons.volume_up,
                    ),
                    label: Text(_tutorMuted ? 'Tutor muted' : 'Tutor sound'),
                  ),
                  if (_inputs.isNotEmpty)
                    PopupMenuButton<String>(
                      tooltip: 'Microphone input',
                      icon: const Icon(Icons.settings_voice_outlined),
                      onSelected: _busy
                          ? null
                          : (id) => _selectInput(
                              _inputs
                                  .where((device) => device.id == id)
                                  .firstOrNull,
                            ),
                      itemBuilder: (_) => [
                        CheckedPopupMenuItem(
                          value: '',
                          checked: _input == null,
                          child: const Text('System Default'),
                        ),
                        for (final device in _inputs)
                          CheckedPopupMenuItem(
                            value: device.id,
                            checked: device.id == _input?.id,
                            child: Text(device.label),
                          ),
                      ],
                    ),
                ],
                if (_canShowVideo && !_chat && !_demo)
                  IconButton(
                    tooltip: _liveTeacher == null
                        ? 'Enable teacher video'
                        : 'Turn off teacher video',
                    icon: Icon(
                      _liveTeacher == null
                          ? Icons.videocam_off_outlined
                          : Icons.videocam_outlined,
                    ),
                    onPressed:
                        _busy ||
                            _openingVideo ||
                            _speaking ||
                            _state == LessonState.thinking
                        ? null
                        : _liveTeacher == null
                        ? _startVideoLesson
                        : () {
                            setState(() {
                              _stopVideo();
                              _videoMessage = null;
                            });
                            unawaited(_prepareVoice());
                          },
                  ),
                if (!_demo)
                  OutlinedButton.icon(
                    onPressed: _busy ? null : () => _switchInteraction(!_chat),
                    icon: Icon(
                      _chat ? Icons.mic_none : Icons.chat_bubble_outline,
                    ),
                    label: Text(_chat ? 'Voice' : 'Chat'),
                  ),
                IconButton(
                  onPressed: () => setState(() => _captions = !_captions),
                  icon: Icon(
                    _captions
                        ? Icons.closed_caption
                        : Icons.closed_caption_off_outlined,
                  ),
                  tooltip: _captions ? 'Hide captions' : 'Show captions',
                ),
              ],
            ),
          )
        : MediaQuery.sizeOf(context).width < 972 &&
              widget.thread['demo_mode'] != true &&
              _videoMode != 'approved'
        ? SafeArea(
            minimum: const EdgeInsets.all(spaceMedium),
            child: _startVoiceButton(),
          )
        : null,
    body: ColoredBox(
      color: _liveTeacher != null
          ? const Color(0xff101219)
          : const Color(0xffeae8f1),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: LayoutBuilder(
          builder: (context, size) {
            final wide = size.maxWidth >= 940 &&
                MediaQuery.textScalerOf(context).scale(16) <= 24;
            final hasVideo = _liveTeacher != null;
            final teacherFlex = !hasVideo
                ? 32
                : _expandTeacher
                ? 50
                : 39;
            final board = _boardWithExplanation(wide);
            final controls = _card(
              title: _liveTeacher != null && _videoMode == 'sandbox'
                  ? 'LiveAvatar preview'
                  : _teacherName,
              child: Column(
                children: [
                  if (_liveTeacher case final teacher?)
                    ConstrainedBox(
                      constraints: BoxConstraints(
                        maxHeight: wide ? size.maxHeight * 0.68 : 420,
                      ),
                      child: LiveTeacherSurface(
                        key: _videoSurface,
                        teacher: teacher,
                      ),
                    ),
                  if (wide)
                    Expanded(child: _controls(inPageScroll: false))
                  else
                    _controls(inPageScroll: true),
                ],
              ),
              expand: wide,
              video: hasVideo,
            );
            return wide
                ? Row(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Expanded(flex: 100 - teacherFlex, child: board),
                      const SizedBox(width: spaceMedium),
                      Expanded(flex: teacherFlex, child: controls),
                    ],
                  )
                : SingleChildScrollView(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      spacing: spaceMedium,
                      children: [
                        // Keep the start action ahead of an empty board on phones.
                        // Once connected, keep layout order stable as ink arrives.
                        if (!_hasConnected && _board.isEmpty) ...[controls, board]
                        else ...[board, controls],
                      ],
                    ),
                  );
          },
        ),
      ),
    ),
  );

  Widget _boardWithExplanation(bool wide) {
    final animate = !MediaQuery.disableAnimationsOf(context);
    final motions = _lessonTimeline.motions;
    final now = _lessonTimeline.elapsed;
    final board = Whiteboard(
      items: _board,
      inPageScroll: !wide,
      inkProgress: {
        if (animate)
          for (final motion in motions)
            if (motion.action != BoardPresentationAction.highlight)
              motion.elementId: motion.progressAt(now),
      },
      highlightProgress: {
        if (animate)
          for (final motion in motions)
            if (motion.action == BoardPresentationAction.highlight)
              motion.elementId: motion.progressAt(now),
      },
    );
    final completed = _history.reversed
        .where((m) => m['role'] == 'tutor')
        .firstOrNull;
    final explanation = _teacher.isNotEmpty
        ? _teacher
        : completed?['text'] as String?;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (wide) Expanded(child: board) else board,
        if (_captions && explanation != null && explanation.isNotEmpty)
          Container(
            constraints: const BoxConstraints(maxHeight: 150),
            decoration: const BoxDecoration(
              color: Colors.white,
              border: Border(top: BorderSide(color: brandBorder)),
            ),
            padding: const EdgeInsets.all(12),
            child: SingleChildScrollView(
              key: const PageStorageKey('board-explanation'),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    _teacherName,
                    style: const TextStyle(fontWeight: FontWeight.w700),
                  ),
                  SelectableText(explanation),
                ],
              ),
            ),
          ),
      ],
    );
  }

  Future<void> _continueRecap() async {
    if (!_connected) await _startLesson(voice: false);
    if (!_usable || !_connected) return;
    setState(() => _recapDismissed = true);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (_usable && _connected) _composerFocus.requestFocus();
    });
  }

  Future<void> _practiceRecap() async {
    if (_busy || _connected) return;
    setState(() => _busy = true);
    try {
      final assessment = await widget.api.startAssessment(
        'practice', _recap!['practice_concept_id'] as String);
      if (!mounted || _disposed) return;
      await Navigator.of(context).push<Json>(MaterialPageRoute(
        builder: (_) => AssessmentPage(api: widget.api, assessment: assessment),
      ));
      if (!_usable) return;
      final thread = await widget.api.thread(widget.thread['id'] as String);
      if (_usable) {
        setState(() {
          _recap = thread['recap'] as Json?;
          _learner = thread['learner'] as Json?;
        });
      }
    } catch (_) {
      if (_usable) _showError('Could not open practice. Please try again.');
    } finally {
      if (_usable) setState(() => _busy = false);
    }
  }

  Future<void> _showHistory() => showDialog<void>(
    context: context,
    builder: (context) => AlertDialog(
      title: const Text('Conversation history'),
      content: SizedBox(
        width: 560,
        child: SingleChildScrollView(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            spacing: 10,
            children: [
              if (_history.isEmpty) const Text('No saved messages yet.'),
              for (final message in _history)
                _message(
                  message['role'] == 'student' ? 'You' : _teacherName,
                  message['text'] as String,
                  student: message['role'] == 'student',
                ),
            ],
          ),
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Close'),
        ),
      ],
    ),
  );

  Widget _startVoiceButton() => FilledButton.icon(
    onPressed: _busy || _openingVideo ? null : () => _startLesson(),
    icon: const Icon(Icons.mic_rounded),
    label: Text(
      _busy
          ? _state.label
          : _state == LessonState.error
          ? 'Retry voice lesson'
          : _videoMode == 'approved'
          ? 'Start with voice'
          : 'Start Learning',
    ),
  );

  Widget _card({
    required String title,
    required Widget child,
    required bool expand,
    required bool video,
  }) => Card(
    margin: EdgeInsets.zero,
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        ColoredBox(
          color: video ? const Color(0xff181b24) : Colors.transparent,
          child: Padding(
            padding: const EdgeInsets.fromLTRB(18, 14, 18, 12),
            child: Row(
              children: [
                Icon(Icons.graphic_eq_rounded, color: brandPurple, size: 20),
                const SizedBox(width: spaceSmall),
                Expanded(
                  child: Text(
                    title,
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(
                      color: video ? Colors.white : null,
                    ),
                  ),
                ),
                if (video && expand)
                  IconButton(
                    color: Colors.white70,
                    tooltip: _expandTeacher
                        ? 'Restore whiteboard width'
                        : 'Expand teacher view',
                    onPressed: () =>
                        setState(() => _expandTeacher = !_expandTeacher),
                    icon: Icon(
                      _expandTeacher
                          ? Icons.close_fullscreen
                          : Icons.open_in_full,
                    ),
                  ),
              ],
            ),
          ),
        ),
        const Divider(height: 1),
        if (expand) Expanded(child: child) else child,
      ],
    ),
  );

  Widget _controls({required bool inPageScroll}) => ListView(
    primary: false,
    shrinkWrap: inPageScroll,
    physics: inPageScroll ? const NeverScrollableScrollPhysics() : null,
    padding: const EdgeInsets.all(16),
    children: [
      Semantics(
        liveRegion: true,
        child: Row(
          children: [
            Icon(
              _speaking ? Icons.graphic_eq : Icons.circle,
              color: _state == LessonState.error ? Colors.red : brandBlue,
              size: _speaking ? 20 : 10,
            ),
            const SizedBox(width: 8),
            Expanded(child: Text(
              _chat && _state == LessonState.listening
                  ? 'Ready for a question'
                  : _state.label,
              style: const TextStyle(fontWeight: FontWeight.w700),
            )),
          ],
        ),
      ),
      if (_videoMessage case final message?)
        Padding(
          padding: const EdgeInsets.only(top: 8),
          child: Semantics(liveRegion: true, child: Text(message)),
        ),
      if (widget.thread['demo_mode'] != true && _videoMode == 'voice')
        const Text('Voice classroom · teacher video unavailable'),
      if (!_connected && _canShowVideo && !_chat && _liveTeacher == null)
        FilledButton.icon(
          onPressed:
              _busy ||
                  _openingVideo ||
                  _speaking ||
                  _state == LessonState.thinking
              ? null
              : _startVideoLesson,
          icon: const Icon(Icons.videocam_outlined),
          label: Text(
            _videoMode == 'sandbox'
                ? 'Open 60-second technical preview'
                : 'Start Learning with Video',
          ),
        ),
      if (!_connected && _videoMode == 'approved')
        const Text(
          'Starts a LiveAvatar video session. Provider credits may apply.',
        ),
      if (_enableVideoSound)
        OutlinedButton.icon(
          onPressed: _tutorMuted
              ? null
              : () {
                  setState(() => _enableVideoSound = false);
                  _liveTeacher?.enableSound();
                },
          icon: const Icon(Icons.volume_up_outlined),
          label: const Text('Enable teacher sound'),
        ),
      if (_error != null)
        Padding(
          padding: const EdgeInsets.only(top: 8),
          child: Semantics(
            liveRegion: true,
            child: Text(
              _error!,
              style: TextStyle(color: Theme.of(context).colorScheme.error),
            ),
          ),
        ),
      const SizedBox(height: 16),
      if (!_connected && _recap == null)
        Padding(
          padding: const EdgeInsets.only(bottom: 12),
          child: Text(widget.thread['demo_mode'] == true
              ? 'Start the scripted demo below, then send a question. Follow the whiteboard and use Explain simpler whenever you need another explanation.'
              : 'Choose a mode below to begin. Chat works without a microphone; you can ask follow-up questions as the board develops.'),
        ),
      if (_recap != null && !_recapDismissed)
        LessonRecap(
          recap: _recap!,
          onContinue: _busy ? null : _continueRecap,
          onPractice: _busy || _connected || _recap?['practice_concept_id'] == null
              ? null : _practiceRecap,
        ),
      if (_learner?['decision'] case final Json decision)
        ExpansionTile(
          tilePadding: EdgeInsets.zero,
          title: const Text('Learning progress'),
          children: [
            Padding(
              padding: const EdgeInsets.all(11),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                spacing: 5,
                children: [
                  Text(
                    decision['title'] as String,
                    style: Theme.of(context).textTheme.titleSmall,
                  ),
                  Text(decision['action'] as String),
                  Text(decision['reason'] as String),
                  if (decision['mastery'] != null)
                    Text(
                      [
                        'Mastery estimate:',
                        [decision['mastery'], '%'].join(),
                      ].join(' '),
                    ),
                  if (_connected && (!_demo || !_chat))
                    FilledButton.tonal(
                      onPressed: _busy
                          ? null
                          : () => _submitQuestion(
                              'Teach me the recommended next step.',
                            ),
                      child: const Text('Teach recommended step'),
                    ),
                ],
              ),
            ),
          ],
        ),
      if (!_connected) ...[
        ExpansionTile(
          tilePadding: EdgeInsets.zero,
          title: const Text('Lesson preferences'),
          children: [
            DropdownButtonFormField<LearningLevel>(
              initialValue: _level,
              isExpanded: true,
              decoration: const InputDecoration(labelText: 'Learning level'),
              items: LearningLevel.values
                  .map(
                    (level) => DropdownMenuItem(
                      value: level,
                      child: Text(level.label),
                    ),
                  )
                  .toList(),
              onChanged: _busy
                  ? null
                  : (level) {
                      if (level != null) setState(() => _level = level);
                    },
            ),
          ],
        ),
        const SizedBox(height: 10),
        if ((!inPageScroll || _videoMode == 'approved') &&
            widget.thread['demo_mode'] != true)
          _startVoiceButton(),
        OutlinedButton.icon(
          onPressed: _busy || _openingVideo
              ? null
              : () => _startLesson(voice: false),
          icon: const Icon(Icons.chat_bubble_outline),
          label: Text(
            widget.thread['demo_mode'] == true
                ? (_hasConnected
                      ? 'Reconnect scripted chat'
                      : 'Start scripted demo')
                : (_hasConnected ? 'Reconnect Chat Mode' : 'Start Chat Mode'),
          ),
        ),
      ] else ...[
        if (_demo) ...[
          const Text(
            'Scripted examples use the selected lesson. Questions are '
            'saved in your class history when the turn completes.',
          ),
          if (widget.thread['topic_id'] == 'pythagoras')
            OutlinedButton(
              onPressed: _state == LessonState.thinking
                  ? null
                  : () => _submitQuestion(
                      _board.any((item) => item.id == 'right-triangle')
                          ? 'Why is the hypotenuse the longest side?'
                          : 'Teach me the Pythagorean theorem.',
                    ),
              child: Text(
                _board.any((item) => item.id == 'right-triangle')
                    ? 'Ask about the hypotenuse'
                    : 'Teach the Pythagorean theorem',
              ),
            ),
        ],
        const SizedBox(height: 10),
        if (_learner?['question'] != null && !_chat)
          OutlinedButton.icon(
            onPressed: _busy || _teaching?.question != null
                ? null
                : _requestVoiceCheck,
            icon: const Icon(Icons.quiz_outlined),
            label: const Text('Check my understanding'),
          ),
        if (_teaching?.objective case final objective?)
          Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: _lessonNote(
              'Learning objective',
              objective,
              Icons.flag_outlined,
            ),
          ),
        Wrap(
          spacing: 6,
          runSpacing: 4,
          children: [
            OutlinedButton(
              onPressed: _busy
                  ? null
                  : () => _submitQuestion(
                      'Please explain that with a simpler example.',
                    ),
              child: const Text('Explain simpler'),
            ),
            OutlinedButton(
              onPressed: _busy
                  ? null
                  : () => _submitQuestion(
                      'Go deeper and explain the reasoning mathematically.',
                    ),
              child: const Text('Go deeper'),
            ),
            if (_learner == null)
              OutlinedButton(
                onPressed: _busy
                    ? null
                    : () => _submitQuestion(
                        'Test my understanding with one short question.',
                      ),
                child: const Text('Test my understanding'),
              ),
          ],
        ),
        const SizedBox(height: 10),
        if (_teaching?.question case final question?)
          Semantics(
            liveRegion: true,
            child: Padding(
              padding: const EdgeInsets.symmetric(vertical: 8),
              child: _lessonNote(
                'Check your understanding',
                question,
                Icons.quiz_outlined,
              ),
            ),
          ),
        Row(
          children: [
            Expanded(
              child: CallbackShortcuts(
                bindings: {
                  const SingleActivator(LogicalKeyboardKey.enter):
                      _sendQuestion,
                },
                child: TextField(
                  controller: _composer,
                  focusNode: _composerFocus,
                  minLines: 1,
                  maxLines: 4,
                  decoration: const InputDecoration(
                    labelText: 'Type a question',
                    helperText: 'Enter to send · Shift+Enter for a new line',
                    helperMaxLines: 2,
                    isDense: true,
                    border: OutlineInputBorder(),
                  ),
                ),
              ),
            ),
            const SizedBox(width: spaceSmall),
            IconButton.filled(
              onPressed:
                  _busy ||
                      (_chat && !_demo && _state == LessonState.thinking) ||
                      (!_demo && _submittedDraft != null)
                  ? null
                  : _sendQuestion,
              tooltip: 'Send question',
              icon: const Icon(Icons.arrow_upward_rounded),
            ),
          ],
        ),
        if (_student.isNotEmpty) ...[
          const SizedBox(height: 18),
          _message('You', _student, student: true),
        ],
        if (_teacher.isNotEmpty) ...[
          const SizedBox(height: spaceSmall),
          _message(_teacherName, _teacher),
        ],
      ],
      if (_history.lastOrNull case final message?
          when _chat && _teacher.isEmpty && message['role'] == 'tutor')
        Padding(
          padding: const EdgeInsets.only(top: 12),
          child: _message(_teacherName, message['text'] as String),
        ),
    ],
  );
  Widget _lessonNote(String label, String body, IconData icon) => Row(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      LessaBadge(icon),
      const SizedBox(width: spaceSmall),
      Expanded(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(label, style: Theme.of(context).textTheme.titleSmall),
            Text(body),
          ],
        ),
      ),
    ],
  );

  Widget _message(String author, String message, {bool student = false}) =>
      Container(
        margin: EdgeInsets.only(
          left: student ? spaceLarge : 0,
          right: student ? 0 : spaceLarge,
        ),
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: student ? brandMist : brandSky,
          borderRadius: BorderRadius.circular(12),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          spacing: 4,
          children: [
            Text(author, style: Theme.of(context).textTheme.titleSmall),
            Text(
              message,
              style: Theme.of(
                context,
              ).textTheme.bodyLarge?.copyWith(color: brandInk),
            ),
          ],
        ),
      );
}
