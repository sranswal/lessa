import 'dart:collection';

import 'package:flutter/foundation.dart';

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

class PresentationCue {
  const PresentationCue({
    required this.signal,
    required this.sequence,
    required this.epoch,
    required this.elapsed,
    this.boardAction,
    this.elementId,
  });

  final PresentationSignal signal;
  final int sequence;
  final int epoch;
  final Duration elapsed;
  final BoardPresentationAction? boardAction;
  final String? elementId;
}

/// Orders and timestamps classroom presentation on one local clock.
/// Board commits are durable, while gestures belong to a cancellable epoch.
class PresentationTimeline {
  static const boardStepInterval = Duration(milliseconds: 120);

  final _clock = Stopwatch();
  final _board = Queue<({Map<String, dynamic> event, int epoch})>();
  int _epoch = 0;
  int _sequence = 0;

  bool get hasBoardSteps => _board.isNotEmpty;
  Duration get elapsed => _clock.elapsed;

  void start() {
    clear();
    _sequence = 0;
    _clock
      ..reset()
      ..start();
  }

  PresentationCue signal(PresentationSignal signal) {
    if (signal == PresentationSignal.interrupted) _epoch++;
    return _cue(signal);
  }

  void enqueueBoard(Map<String, dynamic> event) {
    _board.add((event: event, epoch: _epoch));
  }

  /// Applies the next server operation using the existing revision gate and
  /// renderer model. An obsolete operation still commits but emits no cue.
  PresentationCue? applyNextBoard(
    List<BoardItem> items,
    BoardRevision revision,
  ) {
    if (_board.isEmpty) return null;
    final step = _board.removeFirst();
    final before = List<BoardItem>.of(items);
    final focus = applyBoardFocusEvent(items, step.event, revision: revision);
    if (step.epoch != _epoch || listEquals(before, items)) return null;
    final action = focus != null
        ? BoardPresentationAction.highlight
        : switch (step.event['action']) {
            'draw' || 'triangle' => BoardPresentationAction.demonstrate,
            'equation' || 'note' || 'heading' => BoardPresentationAction.write,
            _ => null,
          };
    final id = step.event['id'];
    return _cue(
      PresentationSignal.board,
      boardAction: action,
      elementId:
          focus ??
          (id is String && items.any((item) => item.id == id) ? id : null),
    );
  }

  PresentationCue _cue(
    PresentationSignal signal, {
    BoardPresentationAction? boardAction,
    String? elementId,
  }) => PresentationCue(
    signal: signal,
    sequence: ++_sequence,
    epoch: _epoch,
    elapsed: elapsed,
    boardAction: boardAction,
    elementId: elementId,
  );

  void clear() {
    _board.clear();
    _epoch++;
    _clock.stop();
  }
}
