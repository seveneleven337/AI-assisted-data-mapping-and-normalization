import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

/// Shows a size limit only after the backend supplies valid upload settings.
class UploadLimitNote extends StatefulWidget {
  const UploadLimitNote({super.key, required this.style, this.clientFactory});

  final TextStyle style;
  final http.Client Function()? clientFactory;

  @override
  State<UploadLimitNote> createState() => _UploadLimitNoteState();
}

class _UploadLimitNoteState extends State<UploadLimitNote> {
  static const _apiBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://localhost:8000',
  );
  static const _requestTimeout = Duration(seconds: 8);
  static const _baseText = 'One CSV file at a time.';

  http.Client? _client;
  int? _maxFileBytes;

  @override
  void initState() {
    super.initState();
    unawaited(_loadLimit());
  }

  Future<void> _loadLimit() async {
    http.Client? client;
    try {
      final base = Uri.parse(_apiBaseUrl.trim());
      if (!['http', 'https'].contains(base.scheme) ||
          base.host.isEmpty ||
          base.authority.contains('@') ||
          base.hasQuery ||
          base.hasFragment) {
        return;
      }
      final url = base.replace(
        path: '${base.path.replaceFirst(RegExp(r'/+$'), '')}/settings',
      );
      client = widget.clientFactory?.call() ?? http.Client();
      _client = client;
      final response = await client
          .get(url, headers: {'Accept': 'application/json'})
          .timeout(_requestTimeout);
      if (!mounted || response.statusCode != 200) return;

      final body = jsonDecode(utf8.decode(response.bodyBytes));
      if (body is! Map || body['status'] != true || body['code'] != 200) {
        return;
      }
      final data = body['data'];
      final limit = data is Map ? data['max_file_size_bytes'] : null;
      if (limit is! int || limit <= 0) return;

      setState(() => _maxFileBytes = limit);
    } catch (_) {
      // Leave the base note visible when settings are unavailable or invalid.
    } finally {
      if (client != null && identical(_client, client)) {
        _client = null;
        client.close();
      }
    }
  }

  @override
  void dispose() {
    final client = _client;
    _client = null;
    client?.close();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final limit = _maxFileBytes;
    if (limit == null) return Text(_baseText, style: widget.style);

    final label = limit % (1024 * 1024) == 0
        ? '${limit ~/ (1024 * 1024)} MB'
        : '$limit bytes';
    return Text('$_baseText\nUp to $label.', style: widget.style);
  }
}
