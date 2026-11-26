import 'dart:collection';
import 'dart:math' as math;
import 'dart:typed_data';

class PlaybackCursor {
  Duration _previous = Duration.zero;
  bool _advanced = false;

  bool sample(Duration position, {required bool paused}) {
    final advanced = position > _previous;
    final playing = !paused && (advanced || _advanced && position == _previous);
    _previous = position;
    _advanced = !paused && advanced;
    return playing;
  }

  void reset() {
    _previous = Duration.zero;
    _advanced = false;
  }
}

/// PCM16 RMS windows sampled by the existing SoLoud playback cursor.
class PlaybackEnvelope {
  static const sampleRate = 24000;
  static const window = Duration(milliseconds: 20);
  static const _windowSamples = sampleRate ~/ 50;

  final _levels = Queue<double>();
  int _firstWindow = 0;
  int _count = 0;
  double _squares = 0;

  void append(Uint8List pcm) {
    final samples = ByteData.sublistView(pcm);
    for (var offset = 0; offset + 1 < pcm.length; offset += 2) {
      final signal = samples.getInt16(offset, Endian.little) / 32768;
      _squares += signal * signal;
      if (++_count == _windowSamples) {
        _levels.addLast(_level);
        _count = 0;
        _squares = 0;
      }
    }
  }

  double get _level =>
      _count == 0 ? 0 : (math.sqrt(_squares / _count) * 3.5).clamp(0.0, 1.0);

  double at(Duration position) {
    final index = position.inMicroseconds ~/ window.inMicroseconds;
    if (index < _firstWindow) return 0;
    while (_firstWindow < index && _levels.isNotEmpty) {
      _levels.removeFirst();
      _firstWindow++;
    }
    if (index != _firstWindow) return 0;
    return _levels.isEmpty ? _level : _levels.first;
  }
}
