import 'dart:async';
import 'dart:convert';
import 'package:web_socket_channel/web_socket_channel.dart';

class LessonSocket {
  WebSocketChannel? _channel;
  StreamSubscription<dynamic>? _subscription;
  int _generation = 0;
  bool get isOpen => _channel != null;
  final void Function(Map<String, dynamic>) onEvent;
  final void Function(String) onError;
  final void Function(String) onDisconnect;

  LessonSocket({
    required this.onEvent,
    required this.onError,
    required this.onDisconnect,
  });

  Future<void> connect({
    required String baseUrl,
    required String topic,
    required String mode,
    required String level,
    required String threadId,
    required String? token,
    required String interaction,
  }) async {
    final closing = close();
    final generation = _generation;
    await closing;
    if (generation != _generation) return;
    final base = Uri.parse(baseUrl);
    final uri = base.replace(
      queryParameters: {
        ...base.queryParameters,
        'topic': topic,
        'mode': mode,
        'level': level,
        'thread_id': threadId,
        'interaction': interaction,
      },
    );
    final channel = WebSocketChannel.connect(
      uri,
      protocols: ['lessa.v1', if (token != null) 'session.$token'],
    );
    _channel = channel;
    var reported = false;
    void disconnected() {
      if (reported || _channel != channel) return;
      reported = true;
      onDisconnect('The lesson connection closed. Check FastAPI and retry.');
    }

    _subscription = channel.stream.listen(
      (raw) {
        if (_channel != channel || reported) return;
        try {
          final data = jsonDecode(raw as String);
          if (data is Map<String, dynamic>) onEvent(data);
        } on FormatException {
          onError('The backend returned an invalid lesson message.');
        }
      },
      onError: (Object _) => disconnected(),
      onDone: disconnected,
    );
    try {
      await channel.ready.timeout(const Duration(seconds: 10));
    } catch (_) {
      if (generation != _generation) return;
      unawaited(close());
      rethrow;
    }
  }

  void send(Map<String, dynamic> event) =>
      _channel?.sink.add(jsonEncode(event));

  Future<void> close() async {
    _generation++;
    final subscription = _subscription;
    _subscription = null;
    final channel = _channel;
    _channel = null;
    await subscription?.cancel();
    if (channel != null) {
      // A failed handshake or unresponsive peer must not block lesson cleanup.
      await channel.sink
          .close()
          .timeout(const Duration(seconds: 2), onTimeout: () {})
          .catchError((Object _) {});
    }
  }
}
