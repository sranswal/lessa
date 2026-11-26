import 'dart:math' as math;
import 'package:flutter/material.dart';

import 'teacher_avatar_state.dart';

class TeacherAvatar extends StatefulWidget {
  const TeacherAvatar({
    super.key,
    required this.controller,
    required this.pose,
    required this.reaction,
    this.boardFocus,
    this.boardAbove = false,
  });

  final TeacherAvatarController controller;
  final TeacherPose pose;
  final TeacherReaction reaction;
  final String? boardFocus;
  final bool boardAbove;

  @override
  State<TeacherAvatar> createState() => _TeacherAvatarState();
}

class _TeacherAvatarState extends State<TeacherAvatar>
    with SingleTickerProviderStateMixin {
  late final _motion = AnimationController(
    vsync: this,
    duration: const Duration(seconds: 6),
  );

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (MediaQuery.disableAnimationsOf(context) ||
        !TickerMode.valuesOf(context).enabled) {
      _motion.stop();
      _motion.value = 0;
    } else if (!_motion.isAnimating) {
      _motion.repeat();
    }
  }

  @override
  void dispose() {
    _motion.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Semantics(
    image: true,
    label: widget.boardFocus == null
        ? 'Lessa, AI teacher'
        : 'Lessa directs attention to the highlighted whiteboard element',
    child: RepaintBoundary(
      child: ClipRRect(
        borderRadius: BorderRadius.circular(14),
        child: SizedBox(
          height: 158,
          width: double.infinity,
          child: CustomPaint(
            painter: _TeacherPortrait(
              widget,
              _motion,
              MediaQuery.disableAnimationsOf(context),
            ),
          ),
        ),
      ),
    ),
  );
}

class _TeacherPortrait extends CustomPainter {
  _TeacherPortrait(this.teacher, this.motion, this.reduced)
    : super(repaint: Listenable.merge([teacher.controller, motion]));

  final TeacherAvatar teacher;
  final Animation<double> motion;
  final bool reduced;

  static const _ink = Color(0xff29223b);
  static const _skin = Color(0xffd69573);
  static const _hair = Color(0xff322435);
  static const _jacket = Color(0xff493c77);

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()..color = const Color(0xffeeebf7);
    canvas.drawRect(Offset.zero & size, paint);
    canvas.save();
    canvas.translate(size.width / 2, 0);
    canvas.scale(size.height / 158);
    canvas.drawCircle(
      const Offset(0, 82),
      65,
      paint..color = const Color(0xffe2dcf2),
    );

    final phase = motion.value * 2 * math.pi;
    canvas.translate(0, reduced ? 0 : math.sin(phase * 2) * 1.1);
    void oval(double x, double y, double w, double h, Color color) {
      canvas.drawOval(
        Rect.fromCenter(center: Offset(x, y), width: w, height: h),
        paint..color = color,
      );
    }

    oval(0, 153, 122, 74, _jacket);
    oval(0, 119, 32, 32, const Color(0xfff7e8e4));
    oval(0, 108, 24, 28, const Color(0xffba775c));

    canvas.translate(0, 77);
    final focus = teacher.boardFocus == null
        ? Offset.zero
        : (teacher.boardAbove ? const Offset(0, -2) : const Offset(-3, 0));
    final tilt = switch (teacher.pose) {
      TeacherPose.listening => .07,
      TeacherPose.interrupted => .13,
      TeacherPose.thinking => -.06,
      _ => 0.0,
    };
    final mouth = teacher.pose == TeacherPose.speaking
        ? teacher.controller.value
        : 0.0;
    canvas.rotate(
      tilt +
          focus.dx * .027 +
          (reduced ? 0 : mouth * math.sin(phase * 4) * .045),
    );

    oval(0, -2, 77, 96, _hair);
    oval(-31, 4, 12, 17, _skin);
    oval(31, 4, 12, 17, _skin);
    oval(0, 0, 64, 76, _skin);
    final fringe = Path()
      ..moveTo(-33, -3)
      ..quadraticBezierTo(-40, -50, 5, -46)
      ..quadraticBezierTo(38, -45, 34, -4)
      ..quadraticBezierTo(24, -24, 10, -28)
      ..quadraticBezierTo(-3, -13, -33, -3)
      ..close();
    canvas.drawPath(fringe, paint..color = _hair);

    final blink = !reduced && motion.value > .72 && motion.value < .746;
    final thinking = teacher.pose == TeacherPose.thinking;
    final eyeHeight = blink ? 1.4 : 8.0;
    for (final x in [-13.0, 13.0]) {
      final brow = teacher.reaction == TeacherReaction.correction || thinking
          ? -11.0 - (x < 0 ? 2 : 0)
          : -10.0;
      oval(x, brow, 11, 2.1, _ink);
      oval(x, -1, 12, eyeHeight + (blink ? 0 : 2), const Color(0xfff8e6dc));
      oval(x + focus.dx, -1 + focus.dy, 5.8, eyeHeight, _ink);
    }
    oval(0, 9, 5, 3, const Color(0xffb87558));

    if (mouth > .055 && !reduced) {
      oval(0, 21, 13 + 5 * mouth, 3 + 17 * mouth, const Color(0xff623843));
    } else {
      final smile = teacher.reaction == TeacherReaction.encouraging
          ? 8.0
          : (thinking || teacher.pose == TeacherPose.error ? 0.0 : 4.0);
      final lip = Path()
        ..moveTo(-8, 20)
        ..quadraticBezierTo(0, 20 + smile, 8, 20);
      canvas.drawPath(
        lip,
        paint
          ..color = const Color(0xff723f49)
          ..style = PaintingStyle.stroke
          ..strokeWidth = 1.6
          ..strokeCap = StrokeCap.round,
      );
    }
    canvas.restore();
  }

  @override
  bool shouldRepaint(covariant _TeacherPortrait oldDelegate) =>
      teacher != oldDelegate.teacher ||
      motion != oldDelegate.motion ||
      reduced != oldDelegate.reduced;
}
