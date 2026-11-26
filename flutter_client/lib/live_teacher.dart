import 'dart:convert';
import 'dart:js_interop';

import 'package:flutter/material.dart';

@JS('performance.mark')
external void _markPerformance(String name);

final _teacherDiagnostics =
    Uri.base.queryParameters['teacherDiagnostics'] == '1';

void markTeacherTiming(String event) {
  if (_teacherDiagnostics) _markPerformance('lessa:teacher:$event');
}

enum TeacherSpeech {
  silent,
  listening,
  thinking,
  speaking,
  pausing,
  interrupted,
  waiting,
}

enum TeacherAttention { student, tablet, whiteboard, boardElement }

enum TeacherAction {
  explaining,
  demonstrating,
  writing,
  drawing,
  highlighting,
  asking,
  simplifying,
  correcting,
  encouraging,
  recapping,
}

enum TeacherExpression {
  neutral,
  attentive,
  thoughtful,
  encouraging,
  enthusiastic,
}

class TeachingPresentation {
  const TeachingPresentation({
    required this.speech,
    required this.attention,
    required this.action,
    required this.expression,
    this.boardElement,
  });

  final TeacherSpeech speech;
  final TeacherAttention attention;
  final TeacherAction action;
  final TeacherExpression expression;
  final String? boardElement;

  String get encoded => jsonEncode({
    'speech': speech.name,
    'attention': attention.name,
    'action': action.name,
    'expression': expression.name,
    'board_element': boardElement,
  });
}

abstract interface class LiveTeacher {
  void start(JSObject surface);
  void speech(String base64Pcm);
  void finishSpeech();
  void interrupt();
  void mute(bool muted);
  void enableSound();
  void present(TeachingPresentation presentation);
  void dispose();
}

@JS('LessaLiveAvatar')
extension type _LiveAvatarJs._(JSObject _) implements JSObject {
  external factory _LiveAvatarJs(String media, JSFunction onEvent);
  external void start(JSObject surface);
  external void append(String pcm);
  external void finish();
  external void interrupt();
  external void setMuted(bool muted);
  external void enableSound();
  external void present(String behavior);
  external void dispose();
}

class LiveAvatarTeacher implements LiveTeacher {
  LiveAvatarTeacher(
    Map<String, dynamic> media,
    void Function(String, int) event,
  ) : _player = _LiveAvatarJs(
        jsonEncode(media),
        ((String data) {
          final message = jsonDecode(data) as Map<String, dynamic>;
          event(message['type'] as String, message['ms'] as int);
        }).toJS,
      );

  final _LiveAvatarJs _player;

  @override
  void start(JSObject surface) => _player.start(surface);

  @override
  void speech(String base64Pcm) => _player.append(base64Pcm);

  @override
  void finishSpeech() => _player.finish();

  @override
  void interrupt() => _player.interrupt();

  @override
  void mute(bool muted) => _player.setMuted(muted);

  @override
  void enableSound() => _player.enableSound();

  @override
  void present(TeachingPresentation presentation) =>
      _player.present(presentation.encoded);

  @override
  void dispose() => _player.dispose();
}

class LiveTeacherSurface extends StatelessWidget {
  const LiveTeacherSurface({super.key, required this.teacher});

  final LiveTeacher teacher;

  @override
  Widget build(BuildContext context) => AspectRatio(
    aspectRatio: 16 / 10,
    child: HtmlElementView.fromTagName(
      tagName: 'video',
      onElementCreated: (element) => teacher.start(element as JSObject),
    ),
  );
}
