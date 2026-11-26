import 'package:flutter/foundation.dart';

enum TeacherPose { idle, listening, thinking, speaking, interrupted, error }

enum TeacherReaction { neutral, encouraging, correction }

class TeacherAvatarController extends ValueNotifier<double> {
  TeacherAvatarController() : super(0);

  void amplitude(double level) => value = level.clamp(0.0, 1.0);
}
