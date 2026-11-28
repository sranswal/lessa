import 'dart:convert';
import 'dart:js_interop';

typedef Json = Map<String, dynamic>;

@JS('localStorage')
external _BrowserStorage get _storage;

extension type _BrowserStorage(JSObject _) implements JSObject {
  external String? getItem(String key);
  external void setItem(String key, String value);
  external void removeItem(String key);
}

@JS('fetch')
external JSPromise<_BrowserResponse> _fetch(
  String url,
  _RequestOptions options,
);

@JS('location.assign')
external void _navigate(String path);

extension type _RequestOptions._(JSObject _) implements JSObject {
  external factory _RequestOptions({
    String method,
    JSObject headers,
    String? body,
  });
}

extension type _BrowserResponse(JSObject _) implements JSObject {
  external int get status;
  external JSPromise<JSString> text();
}

class WorkspaceException implements Exception {
  const WorkspaceException(this.message, [this.status]);
  final String message;
  final int? status;
  @override
  String toString() => message;
}

class WorkspaceApi {
  WorkspaceApi(String socketUrl)
    : _base = Uri.parse(socketUrl)
          .replace(scheme: socketUrl.startsWith('wss:') ? 'https' : 'http')
          .resolve('/api/');

  final Uri _base;
  static const _sessionKey = 'lessa.demo.session.v1';
  String? token;
  bool managed = false;

  void openAccountPage(String path) => _navigate(path);

  Future<void> configureIdentity() async {
    // Older standalone API builds can still serve the seeded demo.
    try {
      final config = await _request('auth/configuration') as Json;
      managed = config['managed'] == true;
      if (managed) forget();
    } on WorkspaceException catch (error) {
      if (error.status != 404) rethrow;
    }
  }

  void restore() => token = _storage.getItem(_sessionKey);

  void forget() {
    token = null;
    _storage.removeItem(_sessionKey);
  }

  Future<dynamic> _request(
    String path, {
    String method = 'GET',
    Json? data,
  }) async {
    final read = method == 'GET';
    try {
      return await _requestOnce(
        path,
        method,
        data,
        Duration(seconds: read ? 12 : 35),
      );
    } on WorkspaceException catch (error) {
      if (!read || !<int?>{null, 502, 503, 504}.contains(error.status)) rethrow;
      await Future<void>.delayed(const Duration(milliseconds: 600));
      return _requestOnce(path, method, data, const Duration(seconds: 25));
    }
  }

  Future<dynamic> _requestOnce(
    String path,
    String method,
    Json? data,
    Duration timeout,
  ) async {
    late final int status;
    late final String raw;
    try {
      (status, raw) = await (() async {
        final response = await _fetch(
          _base.resolve(path).toString(),
          _RequestOptions(
            method: method,
            headers:
                <String, String>{
                      if (token != null) 'Authorization': 'Bearer $token',
                      if (data != null) 'Content-Type': 'application/json',
                    }.jsify()!
                    as JSObject,
            body: data == null ? null : jsonEncode(data),
          ),
        ).toDart;
        return (response.status, (await response.text().toDart).toDart);
      })().timeout(timeout);
    } catch (_) {
      throw const WorkspaceException(
        'Lessa is taking longer to connect. Please try again.',
      );
    }
    if (status >= 500) {
      throw WorkspaceException(
        'Lessa is temporarily unavailable. Please try again shortly.',
        status,
      );
    }
    final decoded = raw.isEmpty ? null : jsonDecode(raw);
    if (status >= 400) {
      final detail = decoded is Map ? decoded['detail'] : null;
      throw WorkspaceException(
        detail is String ? detail : 'Check the entered values and retry.',
        status,
      );
    }
    return decoded;
  }

  Future<Json> signIn(String email, String password) async {
    final response =
        await _request(
              'demo/sign-in',
              method: 'POST',
              data: {'email': email, 'password': password},
            )
            as Json;
    token = response['token'] as String;
    _storage.setItem(_sessionKey, token!);
    return response['student'] as Json;
  }

  Future<void> signOut() async {
    if (managed) {
      await _request('auth/logout', method: 'POST');
    } else {
      await _request('me/session', method: 'DELETE');
    }
    forget();
  }

  Future<Json> me() async => await _request('me') as Json;

  Future<List<Json>> catalog() async =>
      (await _request('catalog') as List).cast<Json>();

  Future<List<Json>> threads({bool archived = false}) async =>
      (await _request(archived ? 'threads?archived=true' : 'threads') as List)
          .cast<Json>();

  Future<Json> thread(String id) async => await _request('threads/$id') as Json;

  Future<Json> startTeacherVideo(String id, int revision) async =>
      await _request('threads/$id/avatar?revision=$revision', method: 'POST')
          as Json;

  Future<void> stopTeacherVideo(String id, String session) async {
    await _request('threads/$id/avatar/$session', method: 'DELETE');
  }

  Future<Json> learner() async => await _request('learner') as Json;

  Future<Json> teacherInsights() async =>
      await _request('learner/teacher-insights') as Json;

  Future<Json> teacherStudio() async =>
      await _request('teacher-studio') as Json;

  Future<Json> studioAvatars() async =>
      await _request('teacher-studio/avatars') as Json;

  Future<Json> saveTeacher(String subject, Json profile) async =>
      await _request(
            'teacher-studio/teachers/$subject',
            method: 'PUT',
            data: profile,
          )
          as Json;

  Future<Json> auditionVoice(
    String voice,
    String language, {
    required bool authorizeCost,
  }) async =>
      await _request(
            'teacher-studio/voice-audition',
            method: 'POST',
            data: {
              'voice': voice,
              'language': language,
              'authorize_cost': authorizeCost,
            },
          )
          as Json;

  Future<Json> auditionAvatar(
    String avatar, {
    required bool authorizeCost,
  }) async =>
      await _request(
            'teacher-studio/avatar-audition',
            method: 'POST',
            data: {'avatar_id': avatar, 'authorize_cost': authorizeCost},
          )
          as Json;

  Future<void> stopAudition(String session) async {
    await _request('teacher-studio/avatar-audition/$session', method: 'DELETE');
  }

  Future<Json> targetedPractice([String? concept]) async =>
      await _request(
            'learner/targeted-practice',
            method: 'POST',
            data: concept == null ? null : {'concept_id': concept},
          )
          as Json;

  Future<Json> startAssessment(
    String kind, [
    String? concept,
    String? chapter,
  ]) async =>
      await _request(
            'learner/assessments',
            method: 'POST',
            data: {
              'kind': kind,
              'concept_id': ?concept,
              'chapter_id': ?chapter,
            },
          )
          as Json;

  Future<Json> submitAssessment(String id, List<Json> answers) async =>
      await _request(
            'learner/assessments/$id/submit',
            method: 'POST',
            data: {'answers': answers},
          )
          as Json;

  Future<void> skipAssessment(String id) async {
    await _request('learner/assessments/$id/skip', method: 'POST');
  }

  Future<Json> createThread([
    String? topicId,
    String? chapterId,
    String? conceptId,
  ]) async =>
      await _request(
            'threads',
            method: 'POST',
            data: {
              'topic_id': ?topicId,
              'chapter_id': ?chapterId,
              'concept_id': ?conceptId,
            },
          )
          as Json;

  Future<Json> startSubject(String subjectId) async =>
      await _request('threads', method: 'POST', data: {'subject_id': subjectId})
          as Json;

  Future<void> updateThread(String id, Json changes) async {
    await _request('threads/$id', method: 'PATCH', data: changes);
  }
}
