import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:lessa/playback_envelope.dart';
import 'package:lessa/teacher_avatar.dart';
import 'package:lessa/teacher_avatar_state.dart';
import 'package:lessa/whiteboard.dart';

Uint8List pcm(int samples, int sample) {
  final bytes = ByteData(samples * 2);
  for (var i = 0; i < samples; i++) {
    bytes.setInt16(i * 2, sample, Endian.little);
  }
  return bytes.buffer.asUint8List();
}

void main() {
  test('samples PCM windows by playback position across chunks', () {
    final envelope = PlaybackEnvelope()
      ..append(pcm(250, 0))
      ..append(pcm(230, 0))
      ..append(pcm(480, 16000))
      ..append(pcm(240, 8000));
    expect(envelope.at(Duration.zero), 0);
    expect(envelope.at(const Duration(milliseconds: 20)), 1);
    expect(envelope.at(const Duration(milliseconds: 40)), closeTo(.85, .01));
    expect(envelope.at(const Duration(milliseconds: 60)), 0);
  });

  test('buffering, pause, interruption and a new source reset speaking', () {
    final cursor = PlaybackCursor();
    const audio = Duration(milliseconds: 30);
    expect(cursor.sample(Duration.zero, paused: false), isFalse);
    expect(cursor.sample(audio, paused: true), isFalse);
    expect(cursor.sample(audio, paused: false), isFalse);
    expect(cursor.sample(audio * 2, paused: false), isTrue);
    expect(cursor.sample(audio * 2, paused: false), isTrue);
    expect(cursor.sample(audio * 2, paused: false), isFalse);
    expect(cursor.sample(audio * 3, paused: false), isTrue);
    cursor.reset();
    expect(cursor.sample(Duration.zero, paused: false), isFalse);
  });

  test('focus only follows an applied highlight of an existing ID', () {
    final items = [const BoardItem(action: 'triangle', id: 'right-triangle')];
    final revisions = BoardRevision();
    String? highlight(int revision, String id, String side) =>
        applyBoardFocusEvent(items, {
          'version': 1,
          'revision': revision,
          'action': 'highlight',
          'id': id,
          'side': side,
        }, revision: revisions);

    expect(highlight(1, 'missing', 'c'), isNull);
    expect(highlight(2, 'right-triangle', 'wrong'), isNull);
    expect(highlight(3, 'right-triangle', 'c'), 'right-triangle');
    expect(highlight(3, 'right-triangle', 'a'), isNull);
    expect(items.single.highlightedSide, 'c');
  });

  testWidgets('renders lesson poses and disposes the avatar ticker', (
    tester,
  ) async {
    final controller = TeacherAvatarController();
    for (final (index, pose) in TeacherPose.values.indexed) {
      await tester.pumpWidget(
        MaterialApp(
          home: MediaQuery(
            data: MediaQueryData(disableAnimations: index.isOdd),
            child: Scaffold(
              body: TeacherAvatar(
                controller: controller,
                pose: pose,
                reaction: TeacherReaction.neutral,
                boardFocus: pose == TeacherPose.thinking
                    ? 'right-triangle'
                    : null,
              ),
            ),
          ),
        ),
      );
      controller.amplitude(pose == TeacherPose.speaking ? .8 : 0);
      await tester.pump(const Duration(milliseconds: 24));
      expect(find.byType(TeacherAvatar), findsOneWidget);
      expect(tester.takeException(), isNull);
    }
    await tester.pumpWidget(const SizedBox.shrink());
    controller.dispose();
    expect(tester.takeException(), isNull);
  });
}
