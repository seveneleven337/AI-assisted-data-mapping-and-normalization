import 'dart:async';
import 'dart:convert';
import 'dart:typed_data';
import 'package:http/http.dart' as http;

class NormalizationApiException implements Exception {
  const NormalizationApiException(this.message, {this.statusCode});

  final String message;
  final int? statusCode;

  @override
  String toString() => message;
}

/// The actual CSV returned by the backend, ready for the download screen.
class NormalizedCsv {
  const NormalizedCsv({required this.fileName, required this.bytes});

  final String fileName;
  final Uint8List bytes;
}

/// Sends the original CSV and the reviewed mappings to POST /normalize.
/// This endpoint returns CSV bytes rather than the JSON used by /analyze.
class NormalizationApi {
  NormalizationApi({
    required this.normalizeUrl,
    this.timeout = const Duration(minutes: 2),
    http.Client Function()? clientFactory,
  }) : _clientFactory = clientFactory ?? http.Client.new {
    if (!['http', 'https'].contains(normalizeUrl.scheme) ||
        normalizeUrl.host.isEmpty ||
        normalizeUrl.userInfo.isNotEmpty ||
        normalizeUrl.hasFragment) {
      throw ArgumentError('Provide the complete HTTP or HTTPS normalize URL.');
    }
    if (timeout <= Duration.zero) {
      throw ArgumentError('The request timeout must be greater than zero.');
    }
  }

  final Uri normalizeUrl;
  final Duration timeout;
  final http.Client Function() _clientFactory;

  Future<NormalizedCsv> normalize({
    required String fileName,
    required Uint8List fileBytes,
    required List<Map<String, String>> mappings,
  }) async {
    if (!fileName.toLowerCase().endsWith('.csv')) {
      throw const NormalizationApiException('Please select a CSV file.');
    }
    if (fileBytes.isEmpty) {
      throw const NormalizationApiException('The selected file is empty.');
    }
    if (mappings.any(
      (mapping) =>
          mapping['source']?.trim().isNotEmpty != true ||
          mapping['target']?.trim().isNotEmpty != true,
    )) {
      throw const NormalizationApiException(
        'A mapping is missing its original or proposed field name.',
      );
    }

    final request = http.MultipartRequest('POST', normalizeUrl)
      ..headers['Accept'] = 'text/csv, application/json'
      ..fields['mappings'] = jsonEncode(mappings)
      ..files.add(
        http.MultipartFile.fromBytes(
          'file',
          fileBytes,
          filename: fileName,
          contentType: http.MediaType('text', 'csv'),
        ),
      );

    // MultipartRequest supplies the Content-Type boundary automatically.
    final client = _clientFactory();
    try {
      final response = await client
          .send(request)
          .then(http.Response.fromStream)
          .timeout(timeout);

      if (response.statusCode < 200 || response.statusCode >= 300) {
        throw NormalizationApiException(
          _errorMessage(response.bodyBytes) ??
              'The backend could not create the CSV '
                  '(HTTP ${response.statusCode}).',
          statusCode: response.statusCode,
        );
      }

      final mediaType = response.headers['content-type']
          ?.split(';')
          .first
          .trim()
          .toLowerCase();
      if (mediaType != 'text/csv') {
        throw NormalizationApiException(
          _errorMessage(response.bodyBytes) ??
              'The backend did not return a CSV file. Please try again.',
          statusCode: response.statusCode,
        );
      }
      if (response.bodyBytes.isEmpty) {
        throw const NormalizationApiException(
          'The backend returned an empty CSV file.',
        );
      }

      return NormalizedCsv(
        fileName: _outputFileName(
          response.headers['content-disposition'],
          fileName,
        ),
        bytes: response.bodyBytes,
      );
    } on TimeoutException {
      throw const NormalizationApiException(
        'Creating the CSV took too long. Your analysis results are still available.',
      );
    } on http.ClientException {
      throw const NormalizationApiException(
        'Could not reach the backend to create the CSV. '
        'Check that it is running, then try again.',
      );
    } finally {
      client.close();
    }
  }

  static String _outputFileName(String? disposition, String sourceName) {
    // The current backend returns a plain ASCII filename in this header.
    final match = RegExp(
      r'(?:^|;)\s*filename\s*=\s*"?([^";]+)"?',
      caseSensitive: false,
    ).firstMatch(disposition ?? '');
    final name = match?.group(1)?.trim();
    if (name != null &&
        RegExp(
          r'^[A-Za-z0-9_.-]+\.csv$',
          caseSensitive: false,
        ).hasMatch(name)) {
      return name;
    }

    // Browsers cannot read Content-Disposition unless CORS exposes it.
    // Use the backend's naming rule when that header is unavailable.
    final baseName = sourceName.replaceAll('\\', '/').split('/').last;
    final stem = baseName.substring(0, baseName.length - 4);
    final safeStem = stem.replaceAll(RegExp(r'[^A-Za-z0-9_.-]'), '_');
    return '${safeStem.isEmpty ? 'data' : safeStem}_normalized.csv';
  }

  static String? _errorMessage(Uint8List bytes) {
    dynamic body;
    try {
      body = jsonDecode(utf8.decode(bytes));
    } on FormatException {
      return null;
    }
    if (body is! Map) return null;
    final detail = body['detail'];
    if (detail is String && detail.trim().isNotEmpty) return detail;
    final validation = detail is List ? detail : body['data'];
    if (validation is List) {
      final messages = <String>[];
      for (final item in validation) {
        if (item is! Map || item['msg'] is! String) continue;
        final location = item['loc'];
        final field = location is List
            ? location.where((part) => part != 'body').join('.')
            : '';
        final message = item['msg'] as String;
        messages.add(field.isEmpty ? message : '$field: $message');
      }
      if (messages.isNotEmpty) return messages.join('\n');
    }
    final message = body['message'];
    return message is String && message.trim().isNotEmpty ? message : null;
  }
}
