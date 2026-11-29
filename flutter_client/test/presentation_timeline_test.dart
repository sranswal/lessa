import 'package:flutter_test/flutter_test.dart';
import 'package:lessa/presentation_timeline.dart';
import 'package:lessa/whiteboard.dart';

Map<String, dynamic> triangle(int revision) => {
  'type': 'whiteboard',
  'version': 1,
  'revision': revision,
  'action': 'triangle',
  'id': 'right-triangle',
  'a': '3',
  'b': '4',
  'c': '5',
};

Map<String, dynamic> highlight(int revision) => {
  'type': 'whiteboard',
  'version': 1,
  'revision': revision,
  'action': 'highlight',
  'id': 'right-triangle',
  'side': 'c',
};

void main() {
  test('snapshot reset cannot replay queued revisions from an old session', () {
    final timeline = PresentationTimeline()..start();
    final items = <BoardItem>[];
    final revision = BoardRevision();
    timeline.enqueueBoard(triangle(1));
    timeline.applyNextBoard(items, revision);
    timeline.enqueueBoard(highlight(2));
    timeline.start();
    expect(timeline.applyNextBoard(items, revision), isNull);
    expect(items.single.highlightedSide, isNull);
    expect(timeline.motions, isEmpty);
    timeline.enqueueBoard(highlight(2));
    expect(timeline.applyNextBoard(items, revision)?.elementId, 'right-triangle');
    timeline.enqueueBoard(highlight(2));
    expect(timeline.applyNextBoard(items, revision), isNull);
  });

  test('shares ordering across captions, accepted drawing and playback', () {
    final timeline = PresentationTimeline()..start();
    final items = <BoardItem>[];
    final revision = BoardRevision();
    final caption = timeline.signal(PresentationSignal.firstCaption);
    timeline.enqueueBoard(triangle(1));
    final drawn = timeline.applyNextBoard(items, revision)!;
    final motion = drawn.motion!;
    expect(motion.elementId, 'right-triangle');
    expect(motion.strokes.first.length, 4);
    expect(
      motion.strokes
          .expand((stroke) => stroke)
          .every(
            (point) =>
                point.dx >= 0 &&
                point.dx <= 1 &&
                point.dy >= 0 &&
                point.dy <= 1,
          ),
      isTrue,
    );
    expect(motion.progressAt(motion.startedAt + motion.duration ~/ 2), 0.5);
    timeline.enqueueBoard(highlight(2));
    final highlighted = timeline.applyNextBoard(items, revision)!;
    final speech = timeline.signal(PresentationSignal.speechStarted);
    expect(drawn.boardAction, BoardPresentationAction.demonstrate);
    expect(highlighted.boardAction, BoardPresentationAction.highlight);
    expect(highlighted.elementId, 'right-triangle');
    expect(items.single.highlightedSide, 'c');
    expect([caption, drawn, highlighted, speech].map((cue) => cue.sequence), [
      1,
      2,
      3,
      4,
    ]);
    expect(speech.elapsed, greaterThanOrEqualTo(caption.elapsed));
  });

  test(
    'interruption keeps committed geometry and suppresses obsolete cues',
    () {
      final timeline = PresentationTimeline()
        ..start()
        ..enqueueBoard(triangle(1));
      final items = <BoardItem>[];
      final revision = BoardRevision();
      final first = timeline.applyNextBoard(items, revision)!;
      timeline.enqueueBoard(highlight(2));
      final interrupt = timeline.signal(PresentationSignal.interrupted);
      expect(interrupt.epoch, isNot(first.epoch));
      expect(first.motion!.cancelled, isTrue);
      expect(timeline.applyNextBoard(items, revision), isNull);
      expect(items.single.highlightedSide, isNull);
      expect(timeline.applyNextBoard(items, revision), isNull);
      timeline.enqueueBoard(highlight(3));
      final fresh = timeline.applyNextBoard(items, revision)!;
      expect(fresh.epoch, interrupt.epoch);
      expect(fresh.sequence, interrupt.sequence + 1);
      timeline.enqueueBoard(highlight(2));
      expect(timeline.applyNextBoard(items, revision), isNull);
      timeline.enqueueBoard(highlight(3));
      expect(timeline.applyNextBoard(items, revision), isNull);
    },
  );

  test(
    'session reset drops pending operations and starts new local ordering',
    () {
      final timeline = PresentationTimeline()
        ..start()
        ..enqueueBoard(triangle(1));
      timeline.start();
      expect(timeline.hasBoardSteps, isFalse);
      expect(timeline.signal(PresentationSignal.firstCaption).sequence, 1);
    },
  );
}
