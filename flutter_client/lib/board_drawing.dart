import 'lessa_theme.dart';

import 'dart:math' as math;

import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

const _bounds = Rect.fromLTRB(-8, -5, 8, 5);
const boardMarkerFont = 'Kalam';
const _colors = {
  'blue': Color(0xffa4c8ff),
  'teal': Color(0xff9ce5cf),
  'orange': Color(0xffffc28e),
  'slate': Color(0xffe3e7ee),
  'purple': Color(0xffcfb7ff),
};
const _properties = {
  'line': ['x', 'y', 'x2', 'y2'],
  'arrow': ['x', 'y', 'x2', 'y2'],
  'rectangle': ['x', 'y', 'width', 'height'],
  'circle': ['x', 'y', 'radius'],
  'polygon': ['points'],
  'label': ['x', 'y', 'text'],
  'math': ['x', 'y', 'text'],
  'axes': <String>[],
  'linear_plot': ['slope', 'intercept'],
};

bool _inside(Offset p) =>
    p.dx >= _bounds.left &&
    p.dx <= _bounds.right &&
    p.dy >= _bounds.top &&
    p.dy <= _bounds.bottom;

class BoardDrawing {
  const BoardDrawing._(
    this.kind,
    this.color,
    this.values,
    this.points,
    this.text,
  );

  final String kind;
  final Color color;
  final Map<String, double> values;
  final List<Offset> points;
  final String? text;

  double number(String key) => values[key]!;
  Offset get position => Offset(number('x'), number('y'));
  Offset get endpoint => Offset(number('x2'), number('y2'));

  static BoardDrawing? read(Object? input) {
    if (input is! Map<String, dynamic>) return null;
    final kind = input['kind'];
    final properties = _properties[kind];
    final color =
        _colors[input['color'] ?? (kind == 'axes' ? 'slate' : 'blue')];
    if (kind is! String ||
        properties == null ||
        color == null ||
        input.keys.any(
          (key) => key != 'kind' && key != 'color' && !properties.contains(key),
        )) {
      return null;
    }
    final values = <String, double>{};
    final points = <Offset>[];
    String? text;
    for (final property in properties) {
      final value = input[property];
      switch (property) {
        case 'text':
          if (value is! String ||
              value.trim().isEmpty ||
              value.runes.length > 80) {
            return null;
          }
          text = value;
        case 'points':
          if (value is! List ||
              value.length < 6 ||
              value.length > 24 ||
              value.length.isOdd ||
              value.any((part) => part is! num || !part.isFinite)) {
            return null;
          }
          for (var i = 0; i < value.length; i += 2) {
            final point = Offset(
              (value[i] as num).toDouble(),
              (value[i + 1] as num).toDouble(),
            );
            if (!_inside(point)) return null;
            points.add(point);
          }
          if (points.toSet().length != points.length) return null;
          var twiceArea = 0.0;
          for (var i = 0; i < points.length; i++) {
            final p = points[i];
            final q = points[(i + 1) % points.length];
            twiceArea += p.dx * q.dy - p.dy * q.dx;
          }
          if (twiceArea.abs() < 1e-8) return null;
        default:
          if (value is! num || !value.isFinite) return null;
          values[property] = value.toDouble();
      }
    }
    final drawing = BoardDrawing._(
      kind,
      color,
      Map.unmodifiable(values),
      List.unmodifiable(points),
      text,
    );
    if (values.containsKey('x') && !_inside(drawing.position)) return null;
    switch (kind) {
      case 'line':
      case 'arrow':
        if (!_inside(drawing.endpoint) ||
            drawing.endpoint == drawing.position) {
          return null;
        }
      case 'rectangle':
        final width = drawing.number('width');
        final height = drawing.number('height');
        if (width <= 0 ||
            height <= 0 ||
            !_inside(drawing.position + Offset(width, height))) {
          return null;
        }
      case 'circle':
        final radius = drawing.number('radius');
        final extent = Offset(radius, radius);
        if (radius <= 0 ||
            !_inside(drawing.position + extent) ||
            !_inside(drawing.position - extent)) {
          return null;
        }
      case 'linear_plot':
        if (drawing.number('slope').abs() > 20 ||
            drawing.number('intercept').abs() > 20) {
          return null;
        }
    }
    return drawing;
  }

  String get description => switch (kind) {
    'axes' => 'Cartesian axes',
    'linear_plot' =>
      'Line with slope ${number('slope')} and intercept ${number('intercept')}',
    'label' || 'math' => text!,
    _ => kind,
  };
}

/// Visible endpoints of y = slope*x + intercept in board coordinates.
(Offset, Offset)? clipLinearPlot(double slope, double intercept) {
  var left = _bounds.left;
  var right = _bounds.right;
  if (slope == 0) {
    if (intercept < _bounds.top || intercept > _bounds.bottom) return null;
  } else {
    final atBottom = (_bounds.top - intercept) / slope;
    final atTop = (_bounds.bottom - intercept) / slope;
    left = math.max(left, math.min(atBottom, atTop));
    right = math.min(right, math.max(atBottom, atTop));
    if (left >= right) return null;
  }
  return (
    Offset(left, slope * left + intercept),
    Offset(right, slope * right + intercept),
  );
}

class DrawingViewport {
  DrawingViewport(Size size)
    : scale = math.max(
        0,
        math.min((size.width - 48) / 16, (size.height - 48) / 10),
      ),
      center = size.center(Offset.zero);
  final double scale;
  final Offset center;

  Offset project(Offset point) =>
      center + Offset(point.dx * scale, -point.dy * scale);
}

/// Strokes in normalized board coordinates, ordered as a pen would draw them.
List<List<Offset>> drawingStrokes(BoardDrawing element) {
  final strokes = switch (element.kind) {
    'line' => [
      [element.position, element.endpoint],
    ],
    'arrow' => _arrowStrokes(element.position, element.endpoint),
    'rectangle' => [
      [
        element.position,
        element.position + Offset(element.number('width'), 0),
        element.position +
            Offset(element.number('width'), element.number('height')),
        element.position + Offset(0, element.number('height')),
        element.position,
      ],
    ],
    'circle' => [
      List.generate(97, (i) {
        final angle = i * math.pi / 48;
        return element.position +
            Offset(math.cos(angle), math.sin(angle)) * element.number('radius');
      }),
    ],
    'polygon' => [
      [...element.points, element.points.first],
    ],
    'linear_plot' => [
      if (clipLinearPlot(element.number('slope'), element.number('intercept'))
          case final segment?)
        [segment.$1, segment.$2],
    ],
    'axes' => [
      [const Offset(-8, 0), const Offset(8, 0)],
      [const Offset(0, -5), const Offset(0, 5)],
    ],
    'label' || 'math' => [
      [element.position],
    ],
    _ => <List<Offset>>[],
  };
  return List.unmodifiable(
    strokes.map(
      (stroke) => List<Offset>.unmodifiable(
        stroke.map((p) => Offset((p.dx + 8) / 16, (5 - p.dy) / 10)),
      ),
    ),
  );
}

List<List<Offset>> _arrowStrokes(Offset start, Offset end) {
  final delta = end - start;
  final unit = delta / delta.distance;
  final head = math.min(0.45, delta.distance * 0.35);
  final back = end - unit * head;
  final wing = Offset(-unit.dy, unit.dx) * head * 0.5;
  return [
    [start, end],
    [back + wing, end, back - wing],
  ];
}

class BoardDrawingPainter extends CustomPainter {
  const BoardDrawingPainter(
    this.elements, {
    this.progress = const {},
    this.highlights = const {},
  });
  final List<(BoardDrawing, bool)> elements;
  final Map<BoardDrawing, double> progress;
  final Map<BoardDrawing, double> highlights;

  @override
  void paint(Canvas canvas, Size size) {
    final viewport = DrawingViewport(size);
    if (viewport.scale == 0) return;
    // Keep the grid behind geometry even when it arrives later.
    for (final (element, highlighted) in elements) {
      if (element.kind == 'axes' && (progress[element] ?? 1) == 1) {
        _axes(canvas, viewport, element.color, highlighted);
      }
    }
    for (final (element, highlighted) in elements) {
      final emphasis = highlighted ? highlights[element] ?? 1.0 : 0.0;
      final stroke = Paint()
        ..color = Color.lerp(element.color, const Color(0xffffc28e), emphasis)!
        ..strokeWidth = 2.4 + 1.6 * emphasis
        ..strokeCap = StrokeCap.round
        ..strokeJoin = StrokeJoin.round
        ..style = PaintingStyle.stroke;
      final fraction = progress[element] ?? 1;
      if (fraction < 1 && element.text == null) {
        _trace(canvas, viewport, drawingStrokes(element), fraction, stroke);
        continue;
      }
      if (element.kind == 'axes') continue;
      final fill = Paint()..color = stroke.color.withValues(alpha: 0.15);
      switch (element.kind) {
        case 'line':
        case 'arrow':
          final start = viewport.project(element.position);
          final end = viewport.project(element.endpoint);
          if (element.kind == 'arrow') {
            _arrow(canvas, start, end, stroke);
          } else {
            canvas.drawLine(start, end, stroke);
          }
        case 'rectangle':
          final other =
              element.position +
              Offset(element.number('width'), element.number('height'));
          final rect = Rect.fromPoints(
            viewport.project(element.position),
            viewport.project(other),
          );
          canvas.drawRect(rect, fill);
          canvas.drawRect(rect, stroke);
        case 'circle':
          final center = viewport.project(element.position);
          final radius = viewport.scale * element.number('radius');
          canvas.drawCircle(center, radius, fill);
          canvas.drawCircle(center, radius, stroke);
        case 'polygon':
          final path = Path()
            ..addPolygon(element.points.map(viewport.project).toList(), true);
          canvas.drawPath(path, fill);
          canvas.drawPath(path, stroke);
        case 'label':
        case 'math':
          _label(
            canvas,
            element.text!,
            viewport.project(element.position),
            stroke.color.withValues(alpha: fraction),
            size: size,
            fontSize: element.kind == 'math' ? 17 : 13,
            emphasized: highlighted && emphasis > 0.5 && fraction == 1,
          );
        case 'linear_plot':
          final segment = clipLinearPlot(
            element.number('slope'),
            element.number('intercept'),
          );
          if (segment != null) {
            canvas.drawLine(
              viewport.project(segment.$1),
              viewport.project(segment.$2),
              stroke,
            );
          }
      }
    }
  }

  void _trace(
    Canvas canvas,
    DrawingViewport viewport,
    List<List<Offset>> strokes,
    double fraction,
    Paint ink,
  ) {
    final path = Path();
    for (final stroke in strokes) {
      path.addPolygon(
        stroke
            .map((p) => viewport.project(Offset(p.dx * 16 - 8, 5 - p.dy * 10)))
            .toList(),
        false,
      );
    }
    final segments = path.computeMetrics().toList();
    var remaining =
        segments.fold(0.0, (sum, part) => sum + part.length) * fraction;
    for (final segment in segments) {
      if (remaining <= 0) break;
      canvas.drawPath(
        segment.extractPath(0, math.min(remaining, segment.length)),
        ink,
      );
      remaining -= segment.length;
    }
  }

  void _axes(
    Canvas canvas,
    DrawingViewport viewport,
    Color baseColor,
    bool highlighted,
  ) {
    final grid = Paint()
      ..color = const Color(0xff343e50)
      ..strokeWidth = 1;
    final color = highlighted ? const Color(0xffffc28e) : baseColor;
    final axis = Paint()
      ..color = color
      ..strokeWidth = highlighted ? 3 : 1.6;
    final project = viewport.project;
    for (var x = -8; x <= 8; x++) {
      if (x == 0) continue;
      canvas.drawLine(
        project(Offset(x.toDouble(), -5)),
        project(Offset(x.toDouble(), 5)),
        grid,
      );
      if (x.isEven && x.abs() < 8) {
        _label(
          canvas,
          '$x',
          project(Offset(x.toDouble(), 0)) + const Offset(-5, 12),
          color,
          fontSize: 11,
        );
      }
    }
    for (var y = -5; y <= 5; y++) {
      if (y == 0) continue;
      canvas.drawLine(
        project(Offset(-8, y.toDouble())),
        project(Offset(8, y.toDouble())),
        grid,
      );
      if (y.abs() < 5) {
        _label(
          canvas,
          '$y',
          project(Offset(0, y.toDouble())) + const Offset(-18, 0),
          color,
          fontSize: 11,
        );
      }
    }
    _arrow(
      canvas,
      project(const Offset(-8, 0)),
      project(const Offset(8, 0)),
      axis,
    );
    _arrow(
      canvas,
      project(const Offset(0, -5)),
      project(const Offset(0, 5)),
      axis,
    );
    _label(
      canvas,
      'x',
      project(const Offset(8, 0)) + const Offset(5, 11),
      color,
    );
    _label(
      canvas,
      'y',
      project(const Offset(0, 5)) + const Offset(9, -5),
      color,
    );
  }

  void _arrow(Canvas canvas, Offset start, Offset end, Paint stroke) {
    final vector = end - start;
    final length = vector.distance;
    if (length == 0) return;
    final unit = vector / length;
    final back = end - unit * math.min(11, length * 0.4);
    final spread = Offset(-unit.dy, unit.dx) * math.min(5, length * 0.2);
    canvas.drawLine(start, end, stroke);
    canvas.drawLine(end, back + spread, stroke);
    canvas.drawLine(end, back - spread, stroke);
  }

  void _label(
    Canvas canvas,
    String text,
    Offset point,
    Color color, {
    Size? size,
    double fontSize = 13,
    bool emphasized = false,
  }) {
    final painter =
        TextPainter(
          text: TextSpan(
            text: text,
            style: TextStyle(
              fontFamily: boardMarkerFont,
              fontFamilyFallback: const [mathFont],
              color: color,
              fontSize: fontSize,
              fontWeight: emphasized ? FontWeight.w800 : FontWeight.w600,
            ),
          ),
          textDirection: TextDirection.ltr,
          maxLines: 1,
          ellipsis: '…',
        )..layout(
          maxWidth: size == null
              ? double.infinity
              : math.max(0, size.width - 16),
        );
    final x = size == null
        ? point.dx
        : point.dx.clamp(8.0, math.max(8, size.width - painter.width - 8));
    final at = Offset(x.toDouble(), point.dy - painter.height / 2);
    if (size != null) {
      canvas.drawRRect(
        RRect.fromRectAndRadius(
          (at & painter.size).inflate(2),
          const Radius.circular(4),
        ),
        Paint()
          ..color = emphasized
              ? const Color(0xff4e3c30)
              : const Color(0xff171b22),
      );
    }
    painter.paint(canvas, at);
    painter.dispose();
  }

  @override
  bool shouldRepaint(covariant BoardDrawingPainter oldDelegate) =>
      !listEquals(oldDelegate.elements, elements) ||
      !mapEquals(oldDelegate.progress, progress) ||
      !mapEquals(oldDelegate.highlights, highlights);
}
