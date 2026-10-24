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

class NormalizedCsv {
  const NormalizedCsv({required this.fileName, required this.bytes});

  final String fileName;
  final Uint8List bytes;
}

/// Downloads the CSV already created by /analyze.
class NormalizationApi {
  NormalizationApi({
    required this.normalizeUrl,
    this.timeout = const Duration(minutes: 2),
    http.Client Function()? clientFactory,
  }) : _clientFactory = clientFactory ?? http.Client.new {
    if (!['http', 'https'].contains(normalizeUrl.scheme) ||
        normalizeUrl.host.isEmpty ||
        normalizeUrl.userInfo.isNotEmpty ||
        normalizeUrl.hasQuery ||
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
    required String downloadId,
    required String fileName,
  }) async {
    final id = downloadId.trim();
    if (id.isEmpty) {
      throw const NormalizationApiException(
        'No download ID was returned. Start a new run to generate your file.',
      );
    }

    final segments = List<String>.of(normalizeUrl.pathSegments);
    while (segments.isNotEmpty && segments.last.isEmpty) {
      segments.removeLast();
    }
    final url = normalizeUrl.replace(pathSegments: [...segments, id]);
    final client = _clientFactory();

    try {
      final response = await client
          .get(url, headers: {'Accept': 'text/csv, application/json'})
          .timeout(timeout);

      if (response.statusCode == 404) {
        throw const NormalizationApiException(
          'This download has expired or is no longer available. '
          'Start a new run to generate it again.',
          statusCode: 404,
        );
      }
      if (response.statusCode < 200 || response.statusCode >= 300) {
        throw NormalizationApiException(
          _errorMessage(response.bodyBytes) ??
              'The backend could not download the CSV '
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
        'Downloading the CSV took too long. Please try again.',
      );
    } on http.ClientException {
      throw const NormalizationApiException(
        'Could not reach the backend to download the CSV. '
        'Check that it is running, then try again.',
      );
    } finally {
      client.close();
    }
  }

  static String _outputFileName(String? disposition, String sourceName) {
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

    // Fall back to the original filename when the browser hides the header.
    final baseName = sourceName.replaceAll('\\', '/').split('/').last;
    final stem = baseName.toLowerCase().endsWith('.csv')
        ? baseName.substring(0, baseName.length - 4)
        : baseName;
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
