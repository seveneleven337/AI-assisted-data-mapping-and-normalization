import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';
import 'package:http/http.dart' as http;

/// A message that the UI can show when analysis cannot complete.
class AnalysisApiException implements Exception {
  const AnalysisApiException(this.message, {this.statusCode});

  final String message;
  final int? statusCode;

  @override
  String toString() => message;
}

/// Sends the selected CSV to the Python backend.
///
/// Supply the complete analysis URL, including any router prefix.
/// Gemini credentials are configured by the backend, never by this service.
/// Requires a direct dependency on http ^1.6.0.
class AnalysisApi {
  AnalysisApi({
    required this.analyzeUrl,
    this.timeout = const Duration(minutes: 30),
    http.Client Function()? clientFactory,
  }) : _clientFactory = clientFactory ?? http.Client.new {
    if (!['http', 'https'].contains(analyzeUrl.scheme) ||
        analyzeUrl.host.isEmpty ||
        analyzeUrl.userInfo.isNotEmpty ||
        analyzeUrl.hasFragment) {
      throw ArgumentError('Provide the complete HTTP or HTTPS analysis URL.');
    }
    if (timeout <= Duration.zero) {
      throw ArgumentError('The request timeout must be greater than zero.');
    }
  }

  final Uri analyzeUrl;
  final Duration timeout;
  final http.Client Function() _clientFactory;

  Future<Map<String, dynamic>> analyze({
    required String fileName,
    required Uint8List fileBytes,
    String? domain,
    String? context,
  }) async {
    if (!fileName.toLowerCase().endsWith('.csv')) {
      throw const AnalysisApiException('Please select a CSV file.');
    }
    if (fileBytes.isEmpty) {
      throw const AnalysisApiException('The selected file is empty.');
    }
    // The backend enforces its configured upload limit. The upload screen
    // should read /settings rather than assume a fixed maximum file size.

    final request = http.MultipartRequest('POST', analyzeUrl)
      ..headers['Accept'] = 'application/json'
      ..files.add(
        http.MultipartFile.fromBytes(
          'file',
          fileBytes,
          filename: fileName,
          contentType: http.MediaType('text', 'csv'),
        ),
      );
    if (domain != null && domain.trim().isNotEmpty) {
      request.fields['domain'] = domain.trim();
    }
    if (context != null && context.trim().isNotEmpty) {
      request.fields['context'] = context.trim();
    }
    // MultipartRequest sets Content-Type together with its required boundary.
    // Do not set it to application/json or send a browser file path.
    final client = _clientFactory();
    try {
      final response = await client
          .send(request)
          .then(http.Response.fromStream)
          .timeout(timeout);
      Map<String, dynamic>? body;
      try {
        final decoded = jsonDecode(utf8.decode(response.bodyBytes));
        if (decoded is Map<String, dynamic>) body = decoded;
      } on FormatException {
        // A proxy or failed service can return HTML instead of JSON.
      }

      if (response.statusCode < 200 || response.statusCode >= 300) {
        throw AnalysisApiException(
          _errorMessage(body) ??
              'The backend returned an error (HTTP ${response.statusCode}).',
          statusCode: response.statusCode,
        );
      }
      if (body == null) {
        throw const AnalysisApiException(
          'The backend returned an unreadable response. Expected JSON.',
        );
      }
      if (body['status'] != true) {
        throw AnalysisApiException(
          _errorMessage(body) ?? 'Analysis did not succeed.',
          statusCode: response.statusCode,
        );
      }
      final code = body['code'];
      final data = body['data'];
      if (code is! num ||
          code < 200 ||
          code >= 300 ||
          data is! Map ||
          data['mappings'] is! List) {
        throw const AnalysisApiException(
          'The analysis response is missing the expected mapping information.',
        );
      }
      // Keep the complete response, including warnings and completed timings.
      // The review screen will read its field suggestions.
      return body;
    } on TimeoutException {
      throw const AnalysisApiException(
        'The request timed out. The backend may still be processing your file.',
      );
    } on http.ClientException {
      throw const AnalysisApiException(
        'Could not reach the backend. Check that it is running and that '
        'the address and browser access settings are correct.',
      );
    } finally {
      client.close();
    }
    // No automatic retries: repeating a request can repeat Gemini work.
  }

  static String? _errorMessage(Map<String, dynamic>? body) {
    if (body == null) return null;
    final detail = body['detail'];
    if (detail is String && detail.trim().isNotEmpty) return detail;
    // This project's error handler puts validation details in `data`.
    // Also accept FastAPI's default `detail` list for compatibility.
    final validation = detail is List ? detail : body['data'];
    if (validation is List) {
      final messages = <String>[];
      for (final item in validation) {
        if (item is! Map || item['msg'] is! String) continue;
        final message = item['msg'] as String;
        final location = item['loc'];
        final field = location is List
            ? location.where((part) => part != 'body').join('.')
            : '';
        messages.add(field.isEmpty ? message : '$field: $message');
      }
      if (messages.isNotEmpty) return messages.join('\n');
    }
    final message = body['message'];
    return message is String && message.trim().isNotEmpty ? message : null;
  }
}
