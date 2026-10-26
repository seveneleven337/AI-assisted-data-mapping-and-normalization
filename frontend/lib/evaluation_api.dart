import 'dart:async';
import 'dart:convert';
import 'package:http/http.dart' as http;

class EvaluationApiException implements Exception {
  const EvaluationApiException(this.message, {this.statusCode});
  final String message;
  final int? statusCode;
  @override
  String toString() => message;
}

class EvaluationRequest {
  EvaluationRequest._(this._json);
  final Map<String, dynamic> _json;

  factory EvaluationRequest.fromAnalysis(Map<String, dynamic> response) {
    if (response['status'] != true) {
      throw const FormatException('Analysis must succeed before evaluation.');
    }
    final data = _map(response['data']);
    final model = _text(data['model']);
    final rawMappings = data['mappings'];
    if (rawMappings is! List) throw const FormatException('Missing mappings.');
    final mappings = rawMappings.map((raw) {
      final item = _map(raw);
      final confidence = _ratio(item['confidence']);
      if (confidence == null) {
        throw const FormatException(
          'Evaluation needs a valid confidence for every mapping.',
        );
      }
      return <String, dynamic>{
        'source': _text(item['source']),
        'target': _text(item['target']),
        'confidence': confidence,
        if (item['reason'] is String) 'reason': item['reason'],
      };
    }).toList();
    final payload = <String, dynamic>{'model': model, 'mappings': mappings};
    final rawSchema = data['proposed_schema'];
    if (rawSchema != null) {
      final schema = _map(rawSchema);
      final rawFields = schema['fields'];
      if (rawFields is! List) {
        throw const FormatException('Invalid proposed schema.');
      }
      payload['proposed_schema'] = {
        'fields': rawFields.map((raw) {
          final field = _map(raw);
          return <String, dynamic>{
            'name': _text(field['name']),
            if (field['dtype'] is String) 'dtype': field['dtype'],
            if (field['description'] is String)
              'description': field['description'],
            'sources': _strings(field['sources'] ?? const []),
          };
        }).toList(),
      };
    }
    return EvaluationRequest._({'data': payload});
  }

  // Return a fresh JSON tree so callers cannot alter the saved request.
  Map<String, dynamic> toJson() =>
      jsonDecode(jsonEncode(_json)) as Map<String, dynamic>;
}

class EvaluationMetrics {
  const EvaluationMetrics({
    required this.mappingAccuracy,
    required this.coverage,
    required this.highConfidenceAccuracy,
    required this.humanReviewRate,
  });
  final double? mappingAccuracy,
      coverage,
      highConfidenceAccuracy,
      humanReviewRate;
  factory EvaluationMetrics.fromJson(Map<String, dynamic> json) {
    for (final key in [
      'mapping_accuracy',
      'coverage',
      'high_confidence_accuracy',
      'human_review_rate',
    ]) {
      if (!json.containsKey(key)) {
        throw const FormatException('An evaluation metric is missing.');
      }
    }
    return EvaluationMetrics(
      mappingAccuracy: _ratio(json['mapping_accuracy']),
      coverage: _ratio(json['coverage']),
      highConfidenceAccuracy: _ratio(json['high_confidence_accuracy']),
      humanReviewRate: _ratio(json['human_review_rate']),
    );
  }
}

class EvaluationMapping {
  const EvaluationMapping({
    required this.source,
    required this.target,
    required this.expected,
    required this.correct,
    required this.confidence,
    required this.needsReview,
    this.difficultyCategory,
    this.reason,
  });
  final String source, target;
  final List<String>? expected;
  final bool correct, needsReview;
  final double confidence;
  final String? difficultyCategory, reason;
  factory EvaluationMapping.fromJson(Map<String, dynamic> json) {
    final confidence = _ratio(json['confidence']);
    if (confidence == null ||
        json['correct'] is! bool ||
        json['needs_review'] is! bool) {
      throw const FormatException('Invalid mapping evaluation.');
    }
    if ((json['reason'] != null && json['reason'] is! String) ||
        (json['difficulty_category'] != null &&
            json['difficulty_category'] is! String)) {
      throw const FormatException('Invalid mapping details.');
    }
    return EvaluationMapping(
      source: _text(json['source']),
      target: _text(json['target']),
      expected: json['expected'] == null
          ? null
          : List.unmodifiable(_strings(json['expected'])),
      correct: json['correct'] as bool,
      confidence: confidence,
      needsReview: json['needs_review'] as bool,
      difficultyCategory: json['difficulty_category'] as String?,
      reason: json['reason'] as String?,
    );
  }
}

class EvaluationResult {
  const EvaluationResult({
    required this.model,
    required this.metrics,
    required this.mappings,
    required this.unmappedSources,
  });
  final String model;
  final EvaluationMetrics metrics;
  final List<EvaluationMapping> mappings;
  final List<String> unmappedSources;
  factory EvaluationResult.fromJson(Map<String, dynamic> json) {
    final rawMappings = json['mapping_results'];
    if (rawMappings is! List) {
      throw const FormatException('Missing mapping results.');
    }
    return EvaluationResult(
      model: _text(json['model']),
      metrics: EvaluationMetrics.fromJson(_map(json['mapping_metrics'])),
      mappings: List.unmodifiable(
        rawMappings.map((raw) => EvaluationMapping.fromJson(_map(raw))),
      ),
      unmappedSources: List.unmodifiable(_strings(json['unmapped_sources'])),
    );
  }
}

class EvaluationApi {
  EvaluationApi({
    required this.evaluateUrl,
    this.timeout = const Duration(seconds: 30),
    http.Client Function()? clientFactory,
  }) : _clientFactory = clientFactory ?? http.Client.new {
    if (!['http', 'https'].contains(evaluateUrl.scheme) ||
        evaluateUrl.host.isEmpty ||
        evaluateUrl.userInfo.isNotEmpty ||
        evaluateUrl.hasQuery ||
        evaluateUrl.hasFragment ||
        timeout <= Duration.zero) {
      throw ArgumentError('Provide a valid evaluation URL and timeout.');
    }
  }
  final Uri evaluateUrl;
  final Duration timeout;
  final http.Client Function() _clientFactory;

  Future<EvaluationResult> evaluate(EvaluationRequest request) async {
    final client = _clientFactory();
    try {
      final response = await client
          .post(
            evaluateUrl,
            headers: {
              'Content-Type': 'application/json; charset=utf-8',
              'Accept': 'application/json',
            },
            body: utf8.encode(jsonEncode(request.toJson())),
          )
          .timeout(timeout);
      Map<String, dynamic>? body;
      try {
        final value = jsonDecode(utf8.decode(response.bodyBytes));
        if (value is Map<String, dynamic>) body = value;
      } on FormatException {
        /* A failed proxy can return an HTML response. */
      }
      if (response.statusCode < 200 || response.statusCode >= 300) {
        throw EvaluationApiException(
          _error(body, response.statusCode),
          statusCode: response.statusCode,
        );
      }
      if (body == null) {
        throw const EvaluationApiException(
          'The evaluation service returned an unreadable response.',
        );
      }
      try {
        return EvaluationResult.fromJson(body);
      } on FormatException {
        throw const EvaluationApiException(
          'The evaluation response is missing valid results.',
        );
      }
    } on TimeoutException {
      throw const EvaluationApiException(
        'Evaluation timed out. You can try again; your analysis result is still available.',
      );
    } on http.ClientException {
      throw const EvaluationApiException(
        'Could not reach the evaluation service. Check that it is running and the frontend has been rebuilt.',
      );
    } finally {
      client.close();
    }
  }

  static String _error(Map<String, dynamic>? body, int status) {
    final detail = body?['detail'];
    if (detail is List) {
      final fields = detail
          .whereType<Map>()
          .map((item) {
            final location = item['loc'];
            return location is List
                ? location.where((p) => p != 'body').join('.')
                : '';
          })
          .where((p) => p.isNotEmpty)
          .toSet();
      return fields.isEmpty
          ? 'The evaluation request was not accepted.'
          : 'The evaluation request needs valid values for: ${fields.join(', ')}.';
    }
    if (detail is String && detail.trim().isNotEmpty && detail.length <= 500) {
      return detail;
    }
    final message = body?['message'];
    if (message is String &&
        message.trim().isNotEmpty &&
        message.length <= 500) {
      return message;
    }
    if (status == 404) {
      return 'The evaluation endpoint was not found. Check that the updated evaluation service is running.';
    }
    if (status == 502 || status == 503 || status == 504) {
      return 'The evaluation service is unavailable. Please try again shortly.';
    }
    return 'Evaluation failed (HTTP $status). Your analysis result is still available.';
  }
}

Map<String, dynamic> _map(Object? value) {
  if (value is! Map<String, dynamic>) {
    throw const FormatException('Expected a JSON object.');
  }
  return value;
}

String _text(Object? value) {
  if (value is! String || value.trim().isEmpty) {
    throw const FormatException('Expected non-empty text.');
  }
  return value;
}

List<String> _strings(Object? value) {
  if (value is! List || value.any((item) => item is! String)) {
    throw const FormatException('Expected a list of text values.');
  }
  return value.cast<String>();
}

double? _ratio(Object? value) {
  if (value == null) return null;
  if (value is! num || !value.isFinite || value < 0 || value > 1) {
    throw const FormatException('Expected a score between zero and one.');
  }
  return value.toDouble();
}
