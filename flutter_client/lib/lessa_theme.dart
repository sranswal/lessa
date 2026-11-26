import 'package:flutter/material.dart';

const brandPurple = Color(0xff5b32c5);
const brandInk = Color(0xff24143e);
const brandBackground = Color(0xfff7f7fc);
const brandMist = Color(0xffeee8ff);
const brandBlue = Color(0xff2357a6);
const brandSky = Color(0xffe9f3ff);
const brandBorder = Color(0xffe5e0ef);
const brandMuted = Color(0xff5e5770);
const brandSuccess = Color(0xff17664f);
const brandWarning = Color(0xff963a24);
const bodyFont = 'Inter';
const headingFont = 'PlusJakartaSans';
const mathFont = 'NotoSansMath';
const spaceSmall = 8.0;
const spaceMedium = 16.0;
const spaceLarge = 24.0;
const panelRadius = 20.0;

const brandGradient = LinearGradient(
  begin: Alignment.topLeft,
  end: Alignment.bottomRight,
  colors: [Color(0xfff2e8ff), Color(0xffe4edfd)],
);

ThemeData lessaTheme() {
  final scheme = ColorScheme.fromSeed(
    seedColor: brandPurple,
    primary: brandPurple,
    onPrimary: Colors.white,
    primaryContainer: brandMist,
    onPrimaryContainer: brandInk,
    secondary: brandBlue,
    surface: Colors.white,
    onSurface: brandInk,
    onSurfaceVariant: brandMuted,
    outlineVariant: brandBorder,
  );
  final base = ThemeData(
    colorScheme: scheme,
    useMaterial3: true,
    fontFamily: bodyFont,
    fontFamilyFallback: const [mathFont],
  );
  final field = OutlineInputBorder(
    borderRadius: BorderRadius.circular(12),
    borderSide: const BorderSide(color: brandBorder),
  );
  const buttonShape = RoundedRectangleBorder(
    borderRadius: BorderRadius.all(Radius.circular(12)),
  );
  const buttonSize = Size(48, 48);
  return base.copyWith(
    scaffoldBackgroundColor: brandBackground,
    textTheme: base.textTheme
        .apply(bodyColor: brandInk, displayColor: brandInk)
        .copyWith(
          displaySmall: const TextStyle(
            fontFamily: headingFont,
            fontSize: 49,
            height: 1.07,
            fontWeight: FontWeight.w800,
            letterSpacing: -1.8,
          ),
          headlineMedium: const TextStyle(
            fontFamily: headingFont,
            fontSize: 34,
            height: 1.12,
            fontWeight: FontWeight.w800,
            letterSpacing: -0.8,
          ),
          headlineSmall: const TextStyle(
            fontFamily: headingFont,
            fontSize: 24,
            height: 1.3,
            fontWeight: FontWeight.w700,
          ),
          titleLarge: const TextStyle(
            fontFamily: headingFont,
            fontSize: 20,
            height: 1.3,
            fontWeight: FontWeight.w700,
          ),
          titleMedium: const TextStyle(
            fontFamily: headingFont,
            fontSize: 16,
            height: 1.35,
            fontWeight: FontWeight.w700,
          ),
          titleSmall: const TextStyle(
            fontFamily: headingFont,
            fontSize: 15,
            height: 1.35,
            fontWeight: FontWeight.w700,
          ),
          bodyLarge: const TextStyle(
            fontFamily: bodyFont,
            fontFamilyFallback: [mathFont],
            fontSize: 16,
            height: 1.5,
          ),
          labelLarge: const TextStyle(
            fontFamily: bodyFont,
            fontFamilyFallback: [mathFont],
            fontSize: 14,
            height: 1.3,
            fontWeight: FontWeight.w600,
          ),
          bodyMedium: const TextStyle(
            fontFamily: bodyFont,
            fontFamilyFallback: [mathFont],
            fontSize: 15,
            height: 1.45,
            color: brandMuted,
          ),
          bodySmall: const TextStyle(
            fontFamily: bodyFont,
            fontFamilyFallback: [mathFont],
            fontSize: 13,
            height: 1.45,
            color: brandMuted,
          ),
        ),
    listTileTheme: const ListTileThemeData(
      iconColor: brandMuted,
      selectedColor: brandPurple,
      titleTextStyle: TextStyle(
        fontFamily: bodyFont,
        fontWeight: FontWeight.w600,
        fontSize: 14,
      ),
    ),
    appBarTheme: const AppBarTheme(
      backgroundColor: Colors.white,
      foregroundColor: brandInk,
      surfaceTintColor: Colors.transparent,
      scrolledUnderElevation: 0,
      toolbarHeight: 64,
    ),
    cardTheme: const CardThemeData(
      color: Colors.white,
      surfaceTintColor: Colors.transparent,
      shadowColor: Color(0x191f084c),
      elevation: 2,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.all(Radius.circular(panelRadius)),
        side: BorderSide(color: brandBorder),
      ),
    ),
    dividerTheme: const DividerThemeData(color: brandBorder),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: const Color(0xfffbfaff),
      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 16),
      border: field,
      enabledBorder: field,
      focusedBorder: field.copyWith(
        borderSide: const BorderSide(color: brandPurple, width: 2),
      ),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        minimumSize: buttonSize,
        shape: buttonShape,
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        minimumSize: buttonSize,
        shape: buttonShape,
        side: const BorderSide(color: brandBorder),
      ),
    ),
    textButtonTheme: TextButtonThemeData(
      style: TextButton.styleFrom(minimumSize: buttonSize, shape: buttonShape),
    ),
    progressIndicatorTheme: const ProgressIndicatorThemeData(
      linearMinHeight: 8,
      borderRadius: BorderRadius.all(Radius.circular(8)),
      linearTrackColor: brandMist,
    ),
  );
}

class LessaBadge extends StatelessWidget {
  const LessaBadge(
    this.icon, {
    super.key,
    this.color = brandPurple,
    this.fill = brandMist,
  });
  final IconData icon;
  final Color color;
  final Color fill;

  @override
  Widget build(BuildContext context) => DecoratedBox(
    decoration: BoxDecoration(
      color: fill,
      borderRadius: BorderRadius.circular(12),
    ),
    child: SizedBox.square(dimension: 46, child: Icon(icon, color: color)),
  );
}

class SubjectSketch extends StatelessWidget {
  const SubjectSketch({super.key, this.physics = false});
  final bool physics;

  @override
  Widget build(BuildContext context) =>
      CustomPaint(painter: _SubjectSketchPainter(physics));
}

class _SubjectSketchPainter extends CustomPainter {
  const _SubjectSketchPainter(this.physics);
  final bool physics;

  @override
  void paint(Canvas canvas, Size size) {
    canvas.save();
    final scale = size.shortestSide / 100;
    canvas.translate(size.width / 2, size.height / 2);
    canvas.scale(scale);
    final accent = physics ? brandBlue : brandPurple;
    final backdrop = Paint()..color = Colors.white.withValues(alpha: .66);
    canvas.drawCircle(Offset.zero, 43, backdrop);
    final stroke = Paint()
      ..color = accent
      ..strokeWidth = 2.7
      ..strokeJoin = StrokeJoin.round
      ..style = PaintingStyle.stroke;
    if (physics) {
      for (final rotation in [0.0, 1.05, 2.1]) {
        canvas.save();
        canvas.rotate(rotation);
        canvas.drawOval(const Rect.fromLTWH(-36, -13, 72, 26), stroke);
        canvas.restore();
      }
      canvas.drawCircle(Offset.zero, 5, Paint()..color = accent);
    } else {
      final triangle = Path()
        ..moveTo(-27, 23)
        ..lineTo(-27, -23)
        ..lineTo(31, 23)
        ..close();
      canvas.drawPath(triangle, Paint()..color = brandMist);
      canvas.drawPath(triangle, stroke);
      canvas.drawPath(
        Path()
          ..moveTo(-27, 13)
          ..lineTo(-17, 13)
          ..lineTo(-17, 23),
        stroke,
      );
      for (final point in [
        const Offset(-27, -23),
        const Offset(-27, 23),
        const Offset(31, 23),
      ]) {
        canvas.drawCircle(point, 3.5, Paint()..color = brandBlue);
      }
    }
    canvas.restore();
  }

  @override
  bool shouldRepaint(_SubjectSketchPainter oldDelegate) =>
      oldDelegate.physics != physics;
}
