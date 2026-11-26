import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import 'lessa_theme.dart';

class ProductTour extends StatefulWidget {
  const ProductTour({
    super.key,
    required this.firstName,
    required this.hasHistory,
    required this.targets,
  });

  final String firstName;
  final bool hasHistory;
  final List<GlobalKey?> targets;

  @override
  State<ProductTour> createState() => _ProductTourState();
}

class _ProductTourState extends State<ProductTour> with WidgetsBindingObserver {
  final _surface = GlobalKey();
  final _headingFocus = FocusNode(debugLabel: 'Tour step title');
  int _step = 0;
  Rect? _spotlight;

  List<({IconData icon, String title, String message})> get _steps => [
    (
      icon: Icons.auto_awesome_rounded,
      title: 'Welcome to Lessa',
      message:
          'Lessa is your voice-first AI learning companion. It remembers your progress and adapts each explanation to what you understand.',
    ),
    (
      icon: Icons.menu_book_outlined,
      title: 'Your subjects',
      message:
          'Open Mathematics or Physics to browse your enrolled topics, start a lesson, or revisit a conversation.',
    ),
    (
      icon: Icons.bookmark_outline_rounded,
      title: 'Continue Learning',
      message: widget.hasHistory
          ? 'Pick up your previous lesson where you left off. Lessa saves the conversation and the whiteboard for you.'
          : 'After your first lesson, its saved conversation and whiteboard will be ready to resume here. Until then, this card suggests a next step.',
    ),
    (
      icon: Icons.insights_outlined,
      title: 'Learning Intelligence',
      message:
          'A short diagnostic helps Lessa spot gaps. The Mathematics concept graph shows what builds on what. Understanding scores and recommendations update as you answer questions.',
    ),
    (
      icon: Icons.draw_outlined,
      title: 'Live Teaching',
      message:
          'Choose a topic to learn by voice. Gemini explains ideas while drawing on a whiteboard you can explore. You decide when to enable your microphone.',
    ),
    (
      icon: Icons.edit_note_rounded,
      title: 'Adaptive Practice',
      message:
          'Practice questions focus on the concepts you need next. Your answers also help Lessa decide when to schedule a review.',
    ),
  ];

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _reveal();
  }

  @override
  void didChangeMetrics() => _reveal();

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _headingFocus.dispose();
    super.dispose();
  }

  void _reveal() {
    final step = _step;
    WidgetsBinding.instance.addPostFrameCallback((_) async {
      if (!mounted || step != _step) return;
      final target = widget.targets[step]?.currentContext;
      if (target == null) return;
      final reducedMotion = MediaQuery.disableAnimationsOf(context);
      await Scrollable.ensureVisible(
        target,
        alignment: .08,
        duration: reducedMotion
            ? Duration.zero
            : const Duration(milliseconds: 240),
        curve: Curves.easeOutCubic,
      );
      if (!mounted || step != _step || !target.mounted) return;
      final item = target.findRenderObject();
      final surface = _surface.currentContext?.findRenderObject();
      if (item is! RenderBox ||
          surface is! RenderBox ||
          !item.hasSize ||
          !surface.hasSize) {
        return;
      }
      final origin = surface.globalToLocal(item.localToGlobal(Offset.zero));
      final rect = (origin & item.size)
          .inflate(5)
          .intersect(Offset.zero & surface.size);
      setState(() => _spotlight = rect.isEmpty ? null : rect);
    });
  }

  void _move(int direction) {
    final next = _step + direction;
    if (next < 0) return;
    if (next == _steps.length) {
      Navigator.of(context).pop();
      return;
    }
    setState(() {
      _step = next;
      _spotlight = null;
    });
    _headingFocus.requestFocus();
    _reveal();
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final step = _steps[_step];
    final last = _step == _steps.length - 1;
    final reduceMotion = MediaQuery.disableAnimationsOf(context);
    final duration = reduceMotion
        ? Duration.zero
        : const Duration(milliseconds: 180);
    return CallbackShortcuts(
      bindings: {
        const SingleActivator(LogicalKeyboardKey.arrowRight): () {
          if (!last) _move(1);
        },
        const SingleActivator(LogicalKeyboardKey.arrowLeft): () => _move(-1),
        const SingleActivator(LogicalKeyboardKey.escape): () =>
            Navigator.of(context).pop(),
      },
      child: Stack(
        fit: StackFit.expand,
        children: [
          IgnorePointer(
            child: CustomPaint(key: _surface, painter: _TourShade(_spotlight)),
          ),
          SafeArea(
            minimum: const EdgeInsets.all(spaceMedium),
            child: LayoutBuilder(
              builder: (context, constraints) {
                final compact = constraints.maxWidth < 560;
                final target = _spotlight;
                final showAbove =
                    !compact &&
                    target != null &&
                    target.center.dy > constraints.maxHeight * .65;
                return Align(
                  alignment: _step == 0
                      ? Alignment.center
                      : showAbove
                      ? Alignment.topCenter
                      : Alignment.bottomCenter,
                  child: ConstrainedBox(
                    constraints: BoxConstraints(
                      maxWidth: _step == 0 ? 560 : 520,
                      maxHeight: constraints.maxHeight * (_step == 0 ? 1 : .65),
                    ),
                    child: Material(
                      color: Colors.white,
                      elevation: 18,
                      shadowColor: brandInk.withValues(alpha: .5),
                      shape: const RoundedRectangleBorder(
                        borderRadius: BorderRadius.all(
                          Radius.circular(panelRadius),
                        ),
                        side: BorderSide(color: brandBorder),
                      ),
                      clipBehavior: Clip.antiAlias,
                      child: SingleChildScrollView(
                        child: Padding(
                          padding: EdgeInsets.all(
                            compact ? spaceMedium : spaceLarge,
                          ),
                          child: Column(
                            mainAxisSize: MainAxisSize.min,
                            crossAxisAlignment: CrossAxisAlignment.stretch,
                            spacing: 12,
                            children: [
                              Row(
                                children: [
                                  if (_step == 0)
                                    Image.asset(
                                      'assets/lessa-logo.png',
                                      width: compact ? 105 : 145,
                                      semanticLabel: 'Lessa',
                                    )
                                  else
                                    LessaBadge(step.icon),
                                  const Spacer(),
                                  Text(
                                    'Step ${_step + 1} of ${_steps.length}',
                                    style: theme.textTheme.labelLarge,
                                  ),
                                  const SizedBox(width: spaceSmall),
                                  IconButton(
                                    tooltip: 'Close tour',
                                    onPressed: () =>
                                        Navigator.of(context).pop(),
                                    icon: const Icon(Icons.close_rounded),
                                  ),
                                ],
                              ),
                              LinearProgressIndicator(
                                value: (_step + 1) / _steps.length,
                                semanticsLabel: 'Tour progress',
                                semanticsValue:
                                    'Step ${_step + 1} of ${_steps.length}',
                              ),
                              Focus(
                                focusNode: _headingFocus,
                                autofocus: true,
                                child: Semantics(
                                  header: true,
                                  liveRegion: true,
                                  child: Text(
                                    step.title,
                                    style: theme.textTheme.headlineSmall,
                                  ),
                                ),
                              ),
                              AnimatedSwitcher(
                                duration: duration,
                                layoutBuilder: (current, previous) =>
                                    current ?? const SizedBox.shrink(),
                                child: Column(
                                  key: ValueKey(_step),
                                  crossAxisAlignment:
                                      CrossAxisAlignment.stretch,
                                  spacing: 8,
                                  children: [
                                    if (_step == 0)
                                      Text(
                                        'Welcome back, ${widget.firstName}! Your learning journey starts here.',
                                        style: theme.textTheme.headlineMedium,
                                      ),
                                    Text(step.message),
                                  ],
                                ),
                              ),
                              Wrap(
                                alignment: WrapAlignment.spaceBetween,
                                crossAxisAlignment: WrapCrossAlignment.center,
                                spacing: 8,
                                runSpacing: 4,
                                children: [
                                  TextButton(
                                    onPressed: () =>
                                        Navigator.of(context).pop(),
                                    child: const Text('Skip Tour'),
                                  ),
                                  Row(
                                    mainAxisSize: MainAxisSize.min,
                                    children: [
                                      if (_step > 0) ...[
                                        OutlinedButton(
                                          onPressed: () => _move(-1),
                                          child: const Text('Back'),
                                        ),
                                        const SizedBox(width: spaceSmall),
                                      ],
                                      FilledButton(
                                        onPressed: () => _move(1),
                                        child: Text(
                                          last ? 'Start Learning' : 'Next',
                                        ),
                                      ),
                                    ],
                                  ),
                                ],
                              ),
                            ],
                          ),
                        ),
                      ),
                    ),
                  ),
                );
              },
            ),
          ),
        ],
      ),
    );
  }
}

class _TourShade extends CustomPainter {
  const _TourShade(this.target);

  final Rect? target;

  @override
  void paint(Canvas canvas, Size size) {
    final shape = target == null
        ? null
        : RRect.fromRectAndRadius(target!, const Radius.circular(15));
    final shade = Path()
      ..fillType = PathFillType.evenOdd
      ..addRect(Offset.zero & size);
    if (shape != null) shade.addRRect(shape);
    canvas.drawPath(shade, Paint()..color = const Color(0xb019112c));
    if (shape != null) {
      canvas.drawRRect(
        shape,
        Paint()
          ..color = const Color(0xffcdbbff)
          ..style = PaintingStyle.stroke
          ..strokeWidth = 3,
      );
    }
  }

  @override
  bool shouldRepaint(_TourShade oldDelegate) => oldDelegate.target != target;
}
