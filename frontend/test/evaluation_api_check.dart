import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:norm_align/evaluation_api.dart';

void check(bool ok, String label) {
  if (!ok) throw StateError(label);
}

class RecordingClient extends MockClient {
  RecordingClient(super.fn);
  bool closed = false;
  @override
  void close() {
    closed = true;
    super.close();
  }
}

Map<String, dynamic> analysis() => {
  'status': true,
  'code': 200,
  'data': <String, dynamic>{
    'model': 'test-model',
    'download_id': 'not-for-evaluation',
    'normalized': {
      'rows': [
        {'private': 'not-for-evaluation'},
      ],
    },
    'mappings': <Map<String, dynamic>>[
      {
        'source': 'Employee_ID',
        'target': 'employee_id',
        'confidence': 0.98,
        'reason': 'Väinö identifier',
        'dtype': 'string',
        'status': 'high_confidence',
      },
    ],
  },
};
Map<String, dynamic> result() => {
  'model': 'test-model',
  'mapping_metrics': <String, dynamic>{
    'mapping_accuracy': 1,
    'coverage': 1 / 7,
    'high_confidence_accuracy': 1,
    'human_review_rate': 0,
  },
  'category_accuracy': {},
  'mapping_results': <Map<String, dynamic>>[
    {
      'source': 'Employee_ID',
      'target': 'employee_id',
      'expected': ['employee_id', 'employee_number'],
      'correct': true,
      'confidence': 0.98,
      'needs_review': false,
      'difficulty_category': 'easy',
      'reason': 'Väinö identifier',
    },
  ],
  'unmapped_sources': ['Full_Name'],
  'schema_metrics': null,
};
Future<void> main() async {
  final url = Uri.parse('http://localhost:5000/evaluation-api/evaluate');
  final request = EvaluationRequest.fromAnalysis(analysis());
  var calls = 0;
  final client = RecordingClient((sent) async {
    calls++;
    check(sent.method == 'POST' && sent.url == url, 'POST route');
    check(
      sent.headers['content-type']!.contains('application/json'),
      'JSON content type',
    );
    final body = jsonDecode(sent.body) as Map;
    check(body.keys.length == 1 && body.containsKey('data'), 'data envelope');
    final data = body['data'] as Map;
    check(
      data.keys.length == 2 && data['model'] == 'test-model',
      'only needed data',
    );
    final map = data['mappings'][0] as Map;
    check(
      map.keys.length == 4 &&
          map['source'] == 'Employee_ID' &&
          map['target'] == 'employee_id' &&
          map['confidence'] == 0.98 &&
          map['reason'] == 'Väinö identifier',
      'mapping preserved and extras omitted',
    );
    return http.Response.bytes(
      utf8.encode(jsonEncode(result())),
      200,
      headers: {'content-type': 'application/json; charset=utf-8'},
    );
  });
  final api = EvaluationApi(evaluateUrl: url, clientFactory: () => client);
  final evaluated = await api.evaluate(request);
  check(calls == 1 && client.closed, 'one request and cleanup');
  check(
    evaluated.metrics.mappingAccuracy == 1 &&
        evaluated.metrics.humanReviewRate == 0,
    'metric keys',
  );
  check(
    evaluated.mappings.single.reason == 'Väinö identifier',
    'UTF8 response',
  );
  check(
    evaluated.mappings.single.expected!.length == 2,
    'accepted alternatives',
  );
  final changedCopy = request.toJson();
  changedCopy['data']['model'] = 'changed';
  check(request.toJson()['data']['model'] == 'test-model', 'request immutable');
  final nullable = result();
  nullable['mapping_metrics'] = {
    'mapping_accuracy': null,
    'coverage': 0,
    'high_confidence_accuracy': null,
    'human_review_rate': 0,
  };
  nullable['mapping_results'][0]['expected'] = null;
  nullable['mapping_results'][0]['correct'] = false;
  final parsed = EvaluationResult.fromJson(nullable);
  check(
    parsed.metrics.mappingAccuracy == null && parsed.metrics.coverage == 0,
    'null distinct from zero',
  );
  check(
    parsed.mappings.single.expected == null && !parsed.mappings.single.correct,
    'unknown source preserved',
  );
  final schema = analysis();
  schema['data']['proposed_schema'] = {
    'fields': [
      {
        'name': 'employee_id',
        'dtype': 'string',
        'description': 'Identifier',
        'sources': ['Employee_ID'],
        'ignored': 'extra',
      },
    ],
  };
  final schemaRequest = EvaluationRequest.fromAnalysis(schema).toJson();
  check(
    schemaRequest['data']['proposed_schema']['fields'][0].length == 4,
    'optional schema filtered',
  );
  for (final invalid in [double.nan, -0.1, 1.1, null]) {
    final bad = analysis();
    bad['data']['mappings'][0]['confidence'] = invalid;
    var rejected = false;
    try {
      EvaluationRequest.fromAnalysis(bad);
    } on FormatException {
      rejected = true;
    }
    check(rejected, 'invalid confidence rejected');
  }
  var badResponseRejected = false;
  final badResult = result();
  badResult['mapping_metrics']['coverage'] = 1.5;
  try {
    EvaluationResult.fromJson(badResult);
  } on FormatException {
    badResponseRejected = true;
  }
  check(badResponseRejected, 'invalid response score rejected');
  Future<void> expectError(
    http.Response response,
    int? status,
    String contains,
  ) async {
    var errorCalls = 0;
    final errorClient = RecordingClient((_) async {
      errorCalls++;
      return response;
    });
    try {
      await EvaluationApi(
        evaluateUrl: url,
        clientFactory: () => errorClient,
      ).evaluate(request);
      throw StateError('Error response accepted');
    } on EvaluationApiException catch (error) {
      check(
        error.statusCode == status && error.message.contains(contains),
        'error classified',
      );
      check(!error.message.contains('SECRET'), 'validation input redacted');
    }
    check(errorCalls == 1 && errorClient.closed, 'error no retry and cleanup');
  }

  await expectError(
    http.Response(
      jsonEncode({
        'detail': [
          {
            'loc': ['body', 'data', 'mappings', 0, 'confidence'],
            'msg': 'invalid SECRET',
            'input': 'SECRET',
          },
        ],
      }),
      422,
    ),
    422,
    'confidence',
  );
  await expectError(
    http.Response('<html>down</html>', 503),
    503,
    'unavailable',
  );
  await expectError(http.Response('', 200), null, 'unreadable');
  await expectError(http.Response('{}', 200), null, 'missing valid');
  await expectError(http.Response('{}', 404), 404, 'not found');
  final offline = RecordingClient(
    (_) async => throw http.ClientException('socket detail'),
  );
  try {
    await EvaluationApi(
      evaluateUrl: url,
      clientFactory: () => offline,
    ).evaluate(request);
    throw StateError('offline accepted');
  } on EvaluationApiException catch (error) {
    check(error.message.contains('Could not reach'), 'offline classified');
  }
  check(offline.closed, 'offline cleanup');
  final slow = RecordingClient((_) async {
    await Future<void>.delayed(const Duration(milliseconds: 30));
    return http.Response(jsonEncode(result()), 200);
  });
  try {
    await EvaluationApi(
      evaluateUrl: url,
      clientFactory: () => slow,
      timeout: const Duration(milliseconds: 1),
    ).evaluate(request);
    throw StateError('timeout accepted');
  } on EvaluationApiException catch (error) {
    check(error.message.contains('timed out'), 'timeout classified');
  }
  check(slow.closed, 'timeout cleanup');
  // Standalone offline check reports completion.
  // ignore: avoid_print
  print(
    'PASS: evaluation request, response, null metrics, UTF-8, schema, errors, timeouts and cleanup.',
  );
}
