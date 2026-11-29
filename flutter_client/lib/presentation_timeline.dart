import 'dart:collection';

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart' show Offset;

import 'board_drawing.dart';
import 'whiteboard.dart';

enum PresentationSignal {
  board('board_presented'),
  firstCaption('first_caption'),
  speechStarted('presentation_speech_started'),
  speechStopped('presentation_speech_stopped'),
  interrupted('presentation_interrupted');

  const PresentationSignal(this.mark);
  final String mark;
}

enum BoardPresentationAction { demonstrate, write, highlight }

class DrawingMotion {
  DrawingMotion({
    required this.operationId,
    required this.elementId,
    required this.strokes,
    required this.startedAt,
    required this.duration,
    required this.action,
  });

  final String operationId;
  final String elementId;
  final List<List<Offset>> strokes;
  final Duration startedAt;
  final Duration duration;
  final BoardPresentationAction action;
  bool _cancelled = false;

  bool get cancelled => _cancelled;
  double progressAt(Duration now) =>
      ((now - startedAt).inMicroseconds / duration.inMicroseconds).clamp(
        0.0,
        1.0,
      );
  bool completedAt(Duration now) => !cancelled && progressAt(now) == 1;
}

class PresentationCue {
  const PresentationCue({
    required this.signal,
    required this.sequence,
    required this.epoch,
    required this.elapsed,
    this.boardAction,
    this.elementId,
    this.motion,
  });

  final PresentationSignal signal;
  final int sequence;
  final int epoch;
  final Duration elapsed;
  final BoardPresentationAction? boardAction;
  final String? elementId;
  final DrawingMotion? motion;
}

/// Orders and timestamps classroom presentation on one local clock.
/// Board commits are durable, while gestures belong to a cancellable epoch.
class PresentationTimeline {
  static const boardStepInterval = Duration(milliseconds: 120);

  final _clock = Stopwatch();
  final _board = Queue<({Map<String, dynamic> event, int epoch})>();
  final _motions = <(String, bool), DrawingMotion>{};
  int _epoch = 0;
  int _sequence = 0;

  bool get hasBoardSteps => _board.isNotEmpty;
  Duration get elapsed => _clock.elapsed;
  Iterable<DrawingMotion> get motions => _motions.values;

  void settleMotions() =>
      _motions.removeWhere((_, motion) => motion.completedAt(elapsed));

  void cancelMotions() {
    for (final motion in _motions.values) {
      if (!motion.completedAt(elapsed)) motion._cancelled = true;
    }
    _motions.clear();
  }

  void start() {
    clear();
    _sequence = 0;
    _clock
      ..reset()
      ..start();
  }

  PresentationCue signal(PresentationSignal signal) {
    if (signal == PresentationSignal.interrupted) {
      _epoch++;
      _board.clear();
      cancelMotions();
    }
    return _cue(signal);
  }

  void enqueueBoard(Map<String, dynamic> event) {
    _board.add((event: event, epoch: _epoch));
  }

  /// Applies the next server operation using the existing revision gate and
  /// renderer model. Cancelled queued operations never reach the renderer.
  PresentationCue? applyNextBoard(
    List<BoardItem> items,
    BoardRevision revision,
  ) {
    if (_board.isEmpty) return null;
    final step = _board.removeFirst();
    final before = List<BoardItem>.of(items);
    final focus = applyBoardFocusEvent(items, step.event, revision: revision);
    if (listEquals(before, items)) return null;
    for (final key in _motions.keys.toList()) {
      if (!items.any((item) => item.id == key.$1)) {
        final removed = _motions.remove(key)!;
        if (!removed.completedAt(elapsed)) removed._cancelled = true;
      }
    }
    if (step.epoch != _epoch) return null;
    final action = focus != null
        ? BoardPresentationAction.highlight
        : switch (step.event['action']) {
            'draw' || 'triangle' => BoardPresentationAction.demonstrate,
            'equation' || 'note' || 'heading' => BoardPresentationAction.write,
            _ => null,
          };
    final id = step.event['id'];
    final target = items.where((item) => item.id == (focus ?? id)).firstOrNull;
    final elementId = target?.id;
    DrawingMotion? motion;
    if (elementId != null && target != null && action != null) {
      final key = (elementId, action == BoardPresentationAction.highlight);
      final old = _motions.remove(key);
      if (old != null && !old.completedAt(elapsed)) old._cancelled = true;
      motion = DrawingMotion(
        operationId: '$_epoch:${step.event['revision'] ?? _sequence + 1}',
        elementId: elementId,
        strokes: switch (target) {
          BoardItem(:final drawing?) => drawingStrokes(drawing),
          BoardItem(action: 'triangle') => List.unmodifiable(
            TrianglePainter.elementsFor(
                  target.a,
                  target.b,
                  target.c,
                  action == BoardPresentationAction.highlight
                      ? target.highlightedSide
                      : null,
                )
                .where(
                  (entry) =>
                      action != BoardPresentationAction.highlight || entry.$2,
                )
                .expand((entry) => drawingStrokes(entry.$1)),
          ),
          _ => const [],
        },
        startedAt: elapsed,
        duration: Duration(
          milliseconds: switch (action) {
            BoardPresentationAction.demonstrate => 480,
            BoardPresentationAction.write => 280,
            BoardPresentationAction.highlight => 360,
          },
        ),
        action: action,
      );
      _motions[key] = motion;
    }
    return _cue(
      PresentationSignal.board,
      boardAction: action,
      elementId: elementId,
      motion: motion,
    );
  }

  PresentationCue _cue(
    PresentationSignal signal, {
    BoardPresentationAction? boardAction,
    String? elementId,
    DrawingMotion? motion,
  }) => PresentationCue(
    signal: signal,
    sequence: ++_sequence,
    epoch: _epoch,
    elapsed: elapsed,
    boardAction: boardAction,
    elementId: elementId,
    motion: motion,
  );

  void clear() {
    _board.clear();
    cancelMotions();
    _epoch++;
    _clock.stop();
  }
}
