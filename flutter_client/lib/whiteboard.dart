import 'package:flutter/material.dart';

import 'board_drawing.dart';

class BoardItem {
  final String action;
  final String text;
  final String a, b, c;
  final String? highlightedSide;
  final String? id;
  final bool emphasized;
  final BoardDrawing? drawing;
  const BoardItem({
    required this.action,
    this.text = '',
    this.a = 'a',
    this.b = 'b',
    this.c = 'c',
    this.highlightedSide,
    this.id,
    this.emphasized = false,
    this.drawing,
  });
  factory BoardItem.fromJson(Map<String, dynamic> json) => BoardItem(
    action: (json['action'] ?? 'note').toString(),
    text: (json['text'] ?? '').toString(),
    a: (json['a'] ?? 'a').toString(),
    b: (json['b'] ?? 'b').toString(),
    c: (json['c'] ?? 'c').toString(),
    id: json['id'] as String?,
  );

  BoardItem withHighlight({String? side, bool? emphasis}) => BoardItem(
    action: action,
    text: text,
    a: a,
    b: b,
    c: c,
    id: id,
    highlightedSide: side ?? highlightedSide,
    emphasized: emphasis ?? emphasized,
    drawing: drawing,
  );
}

final _elementId = RegExp(r'^[a-zA-Z0-9_-]{1,48}$');

class BoardRevision {
  int _latest = 0;

  void reset() => _latest = 0;

  bool accept(Object? revision) {
    if (revision == null) return true;
    if (revision is! int || revision <= _latest) return false;
    _latest = revision;
    return true;
  }
}

/// Apply a live event and return the ID of a newly highlighted element.
/// A replay, rejected revision, or invalid target cannot start a gesture.
String? applyBoardFocusEvent(
  List<BoardItem> items,
  Map<String, dynamic> event, {
  required BoardRevision revision,
}) {
  final id = event['id'];
  final highlights =
      event['action'] == 'highlight' ||
      (event['action'] == 'emphasis' && event['enabled'] == true);
  final before = highlights && id is String
      ? items.where((item) => item.id == id).firstOrNull
      : null;
  applyBoardEvent(items, event, revision: revision);
  if (before == null) return null;
  final after = items.where((item) => item.id == id).firstOrNull;
  return after != null && !identical(before, after) ? after.id : null;
}

void restoreBoardDocument(
  List<BoardItem> items,
  BoardRevision revision,
  Object? document,
) {
  items.clear();
  revision.reset();
  if (document is! Map<String, dynamic> || document['events'] is! List) return;
  for (final event in document['events'] as List) {
    if (event is Map<String, dynamic>) {
      applyBoardEvent(items, event, revision: revision);
    }
  }
}

void applyBoardEvent(
  List<BoardItem> items,
  Map<String, dynamic> event, {
  BoardRevision? revision,
}) {
  if (event['version'] != 1) return;
  if (revision != null && !revision.accept(event['revision'])) return;
  final id = event['id'];
  if (id != null && (id is! String || !_elementId.hasMatch(id))) return;
  final index = id == null ? -1 : items.indexWhere((item) => item.id == id);
  void upsert(BoardItem next) {
    if (index < 0) {
      items.add(next);
    } else {
      final previous = items[index];
      if (previous.action != next.action ||
          previous.drawing?.kind != next.drawing?.kind) {
        return;
      }
      items[index] = next.withHighlight(
        side: previous.highlightedSide,
        emphasis: previous.emphasized,
      );
    }
  }

  switch (event['action']) {
    case 'clear':
      items.clear();
    case 'draw':
      final drawing = BoardDrawing.read(event['element']);
      if (id is String && drawing != null) {
        upsert(BoardItem(action: 'draw', id: id, drawing: drawing));
      }
    case 'remove':
      if (index >= 0) items.removeAt(index);
    case 'heading':
    case 'note':
    case 'equation':
      final value = event['text'];
      if (value is String &&
          value.trim().isNotEmpty &&
          value.runes.length <= 250) {
        upsert(BoardItem.fromJson(event));
      }
    case 'triangle':
      if (['a', 'b', 'c'].every((key) {
        final label = event[key];
        return label is String && label.runes.length <= 24;
      })) {
        upsert(BoardItem.fromJson(event));
      }
    case 'highlight':
      final side = event['side'];
      if (side is! String || !['a', 'b', 'c'].contains(side)) return;
      final target = id == null
          ? items.lastIndexWhere((item) => item.action == 'triangle')
          : index;
      if (target < 0 || items[target].action != 'triangle') return;
      items[target] = items[target].withHighlight(side: side);
    case 'emphasis':
      if (event['enabled'] case final bool enabled when index >= 0) {
        items[index] = items[index].withHighlight(emphasis: enabled);
      }
  }
}

class Whiteboard extends StatelessWidget {
  final List<BoardItem> items;
  final bool inPageScroll;
  final Map<String, double> inkProgress;
  final Map<String, double> highlightProgress;
  const Whiteboard({
    super.key,
    required this.items,
    this.inPageScroll = false,
    this.inkProgress = const {},
    this.highlightProgress = const {},
  });

  @override
  Widget build(BuildContext context) => ClipRRect(
    borderRadius: BorderRadius.circular(18),
    child: ColoredBox(
      color: const Color(0xff171b22),
      child: CustomPaint(
        painter: const _BoardGrid(),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(18, 12, 18, 10),
              child: Row(
                spacing: 8,
                children: [
                  const Icon(
                    Icons.draw_outlined,
                    size: 18,
                    color: Color(0xffbbaeff),
                  ),
                  Semantics(
                    container: true,
                    header: true,
                    child: const Text(
                      'Whiteboard',
                      style: TextStyle(color: Color(0xffe1e5ed)),
                    ),
                  ),
                ],
              ),
            ),
            if (inPageScroll) _content() else Expanded(child: _content()),
          ],
        ),
      ),
    ),
  );

  Widget _content() {
    if (items.isEmpty) {
      const empty = Center(
        child: Padding(
          padding: EdgeInsets.all(16),
          child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(Icons.draw_outlined, size: 50, color: Color(0xff8794ab)),
            SizedBox(height: 10),
            Text(
              'Your ideas will appear here',
              textAlign: TextAlign.center,
              style: TextStyle(color: Color(0xffc6cddd), fontSize: 16),
            ),
            SizedBox(height: 8),
            Text('Start the class and ask a question to see diagrams and notes.',
              textAlign: TextAlign.center,
              style: TextStyle(color: Color(0xffb7c2d5))),
          ],
        ),
        ),
      );
      return inPageScroll ? ConstrainedBox(constraints: const BoxConstraints(minHeight: 180), child: empty) : const SingleChildScrollView(child: empty);
    }
    final children = <Widget>[];
    final drawings = items.where((item) => item.drawing != null).toList();
    var diagramAdded = false;
    for (final item in items) {
      if (item.drawing != null) {
        if (!diagramAdded) {
          children.add(_diagram(drawings));
          diagramAdded = true;
        }
      } else {
        children.add(
          DecoratedBox(
            key: item.id == null ? null : ValueKey(item.id),
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(14),
              color: item.emphasized
                  ? const Color(
                      0xff4e3c30,
                    ).withValues(alpha: highlightProgress[item.id] ?? 1)
                  : null,
            ),
            child: item.action == 'triangle'
                ? _buildItem(item)
                : ClipRect(
                    clipper: _InkClip(inkProgress[item.id] ?? 1),
                    child: _buildItem(item),
                  ),
          ),
        );
      }
    }
    return ListView(
      primary: false,
      shrinkWrap: inPageScroll,
      physics: inPageScroll ? const NeverScrollableScrollPhysics() : null,
      padding: const EdgeInsets.all(20),
      children: children,
    );
  }

  Widget _diagram(List<BoardItem> drawings) => LayoutBuilder(
    builder: (context, constraints) => Container(
      key: const ValueKey('cartesian-diagram'),
      margin: const EdgeInsets.only(bottom: 13),
      height: (constraints.maxWidth * 0.64).clamp(246.0, 460.0),
      child: Semantics(
        label: drawings
            .map(
              (item) =>
                  '${item.drawing!.description}${item.emphasized ? ' highlighted' : ''}',
            )
            .join('. '),
        child: CustomPaint(
          painter: BoardDrawingPainter(
            drawings.map((item) => (item.drawing!, item.emphasized)).toList(),
            progress: {
              for (final item in drawings)
                item.drawing!: inkProgress[item.id] ?? 1,
            },
            highlights: {
              for (final item in drawings)
                item.drawing!: highlightProgress[item.id] ?? 1,
            },
          ),
        ),
      ),
    ),
  );

  Widget _buildItem(BoardItem item) {
    switch (item.action) {
      case 'heading':
        return Padding(
          padding: const EdgeInsets.only(bottom: 16),
          child: Text(
            item.text,
            style: const TextStyle(
              fontSize: 24,
              fontWeight: FontWeight.w800,
              color: Color(0xfff2eee5),
              fontFamily: boardMarkerFont,
            ),
          ),
        );
      case 'equation':
        return Container(
          margin: const EdgeInsets.symmetric(vertical: 7),
          padding: const EdgeInsets.symmetric(vertical: 6, horizontal: 14),
          decoration: BoxDecoration(
            border: Border.all(color: const Color(0xff7166a4)),
            borderRadius: BorderRadius.circular(12),
          ),
          child: Center(
            child: Text(
              item.text,
              semanticsLabel: 'Equation. ${item.text}',
              style: const TextStyle(
                fontSize: 22,
                color: Color(0xffd9ceff),
                fontFamily: boardMarkerFont,
                fontFamilyFallback: ['NotoSansMath'],
                fontWeight: FontWeight.w600,
              ),
            ),
          ),
        );
      case 'triangle':
        return Container(
          margin: const EdgeInsets.only(bottom: 13),
          height: 292,
          child: Semantics(
            label:
                'Right triangle. ${item.a}, ${item.b}, ${item.c}.${item.highlightedSide == null ? '' : ' Side ${item.highlightedSide} highlighted.'}',
            child: CustomPaint(
              painter: TrianglePainter(
                a: item.a,
                b: item.b,
                c: item.c,
                highlightedSide: item.highlightedSide,
                fraction: inkProgress[item.id] ?? 1,
                highlight: highlightProgress[item.id] ?? 1,
              ),
            ),
          ),
        );
      default:
        return Padding(
          padding: const EdgeInsets.symmetric(vertical: 9),
          child: Text(
            item.text,
            style: const TextStyle(
              color: Color(0xfff2eee5),
              fontSize: 22,
              height: 1.35,
              fontFamily: boardMarkerFont,
              fontFamilyFallback: ['NotoSansMath'],
            ),
          ),
        );
    }
  }
}

class _BoardGrid extends CustomPainter {
  const _BoardGrid();

  @override
  void paint(Canvas canvas, Size size) {
    final ink = Paint()..color = const Color(0xff272d38);
    for (double x = 0; x < size.width; x += 24) {
      canvas.drawLine(Offset(x, 0), Offset(x, size.height), ink);
    }
    for (double y = 0; y < size.height; y += 24) {
      canvas.drawLine(Offset(0, y), Offset(size.width, y), ink);
    }
  }

  @override
  bool shouldRepaint(covariant _BoardGrid oldDelegate) => false;
}

class _InkClip extends CustomClipper<Rect> {
  const _InkClip(this.progress);
  final double progress;

  @override
  Rect getClip(Size size) =>
      Rect.fromLTWH(0, 0, size.width * progress, size.height);

  @override
  bool shouldReclip(covariant _InkClip oldClipper) =>
      progress != oldClipper.progress;
}

class TrianglePainter extends BoardDrawingPainter {
  factory TrianglePainter({
    required String a,
    required String b,
    required String c,
    String? highlightedSide,
    double fraction = 1,
    double highlight = 1,
  }) {
    final geometry = elementsFor(a, b, c, highlightedSide);
    return TrianglePainter._(
      geometry,
      highlightedSide,
      {
        for (var i = 0; i < geometry.length; i++)
          geometry[i].$1: i == 0
              ? (fraction / 0.64).clamp(0.0, 1.0)
              : ((fraction - 0.64) / 0.36).clamp(0.0, 1.0),
      },
      {
        for (final (drawing, focused) in geometry)
          if (focused) drawing: highlight,
      },
    );
  }

  TrianglePainter._(
    super.elements,
    this.highlightedSide,
    Map<BoardDrawing, double> ink,
    Map<BoardDrawing, double> focus,
  ) : super(progress: ink, highlights: focus);

  final String? highlightedSide;

  static List<(BoardDrawing, bool)> elementsFor(
    String a,
    String b,
    String c,
    String? side,
  ) {
    final items = <(BoardDrawing, bool)>[];
    void draw(Map<String, dynamic> fields, {bool highlighted = false}) {
      final item = BoardDrawing.read(fields);
      if (item != null) items.add((item, highlighted));
    }

    draw({
      'kind': 'polygon',
      'points': [-2.25, 3, -2.25, -3, 2.25, -3],
    });
    draw({'kind': 'line', 'x': -2.25, 'y': -2.4, 'x2': -1.65, 'y2': -2.4});
    draw({'kind': 'line', 'x': -1.65, 'y': -2.4, 'x2': -1.65, 'y2': -3});
    final edge = switch (side) {
      'a' => (-2.25, -3.0, 2.25, -3.0),
      'b' => (-2.25, 3.0, -2.25, -3.0),
      'c' => (-2.25, 3.0, 2.25, -3.0),
      _ => null,
    };
    if (edge != null) {
      draw({
        'kind': 'line',
        'x': edge.$1,
        'y': edge.$2,
        'x2': edge.$3,
        'y2': edge.$4,
      }, highlighted: true);
    }
    draw({'kind': 'label', 'x': -0.65, 'y': -3.75, 'text': a});
    draw({'kind': 'label', 'x': -4.8, 'y': 0, 'text': b});
    draw({'kind': 'label', 'x': 0.6, 'y': 0.45, 'text': c});
    return items;
  }
}
