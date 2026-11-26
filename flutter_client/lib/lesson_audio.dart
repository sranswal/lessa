import 'dart:async';
import 'dart:typed_data';

import 'package:flutter_soloud/flutter_soloud.dart';

import 'playback_envelope.dart';

class LessonAudio {
  LessonAudio({
    required this.onSpeaking,
    required this.onAmplitude,
    required this.onError,
  });

  final void Function(bool) onSpeaking;
  final void Function(double) onAmplitude;
  final void Function(String) onError;
  final _engine = SoLoud.instance;
  final _waiting = <AudioSource>[];
  final _envelopes = <AudioSource, PlaybackEnvelope>{};
  AudioSource? _writing;
  AudioSource? _playing;
  SoundHandle? _handle;
  Timer? _poll;
  bool _speaking = false;
  bool _dropTurn = false;
  final _cursor = PlaybackCursor();
  Future<void>? _initializing;

  Future<void> initialize() => _initializing ??= _initialize();

  Future<void> _initialize() async {
    try {
      await _engine.init();
    } catch (_) {
      _initializing = null;
      rethrow;
    }
  }

  void add(Uint8List pcm) {
    if (!_engine.isInitialized ||
        _dropTurn ||
        pcm.isEmpty ||
        pcm.length.isOdd) {
      return;
    }
    try {
      final sources = [_playing, ..._waiting].whereType<AudioSource>();
      final buffered = sources
          .where(_engine.isValidAudioSource)
          .fold(0, (total, source) => total + _engine.getBufferSize(source));
      // SoLoud stores 24 kHz mono samples as floats internally.
      if (buffered + pcm.length * 2 > 20 * 24000 * 4) {
        throw StateError('Playback exceeded the buffer limit');
      }
      if (_writing == null) {
        _writing = _engine.setBufferStream(
          bufferingType: BufferingType.released,
          sampleRate: 24000,
          channels: Channels.mono,
          format: BufferType.s16le,
          bufferingTimeNeeds: 0.12,
          autoDispose: true,
        );
        _waiting.add(_writing!);
        _envelopes[_writing!] = PlaybackEnvelope();
      }
      _engine.addAudioDataStream(_writing!, pcm);
      _envelopes[_writing!]!.append(pcm);
      if (_handle == null) _advance();
      _poll ??= Timer.periodic(PlaybackEnvelope.window, (_) {
        try {
          _advance();
        } catch (_) {
          cancel();
          _dropTurn = true;
          onError(
            'Audio playback stalled. You can ask for the explanation again.',
          );
        }
      });
    } catch (_) {
      cancel();
      _dropTurn = true;
      onError('Audio playback stalled. You can ask for the explanation again.');
    }
  }

  void finishTurn() {
    _dropTurn = false;
    final source = _writing;
    _writing = null;
    if (source != null && _engine.isValidAudioSource(source)) {
      _engine.setDataIsEnded(source);
    }
  }

  void _advance() {
    final handle = _handle;
    if (handle != null && !_engine.getIsValidVoiceHandle(handle)) {
      _envelopes.remove(_playing);
      _playing = null;
      _handle = null;
    }
    if (_handle == null && _waiting.isNotEmpty) {
      _playing = _waiting.removeAt(0);
      _handle = _engine.play(_playing!);
      _cursor.reset();
    }
    final active = _handle;
    final position = active == null
        ? Duration.zero
        : _engine.getPosition(active);
    // A queued or buffering handle does not mean audio is being rendered.
    final advancing =
        active != null &&
        _cursor.sample(position, paused: _engine.getPause(active));
    onAmplitude(advancing ? _envelopes[_playing]!.at(position) : 0);
    _setSpeaking(advancing);
    if (_handle == null) {
      _poll?.cancel();
      _poll = null;
    }
  }

  void _setSpeaking(bool value) {
    if (_speaking == value) return;
    _speaking = value;
    onSpeaking(value);
  }

  void cancel() {
    _poll?.cancel();
    _poll = null;
    if (_engine.isInitialized) {
      for (final source in [_playing, ..._waiting].whereType<AudioSource>()) {
        if (_engine.isValidAudioSource(source)) {
          unawaited(_engine.disposeSource(source));
        }
      }
    }
    _waiting.clear();
    _envelopes.clear();
    _writing = null;
    _playing = null;
    _handle = null;
    _dropTurn = false;
    _cursor.reset();
    onAmplitude(0);
    _setSpeaking(false);
  }

  Future<void> dispose() async {
    cancel();
    try {
      await _initializing;
    } catch (_) {
      return;
    }
    if (_engine.isInitialized) _engine.deinit();
  }
}
