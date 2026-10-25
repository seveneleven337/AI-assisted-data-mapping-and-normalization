import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:norm_align/upload_limit_note.dart';

const _baseText = 'One CSV file at a time.';
const _style = TextStyle(fontSize: 12, color: Colors.grey);

http.Response _settings(Object? bytes, {Object? megabytes = 50}) {
  return http.Response(
    jsonEncode({
      'status': true,
      'code': 200,
      'data': {'max_file_size_bytes': bytes, 'max_file_size_mb': megabytes},
    }),
    200,
  );
}

Widget _host(http.Client Function() clientFactory, {TextStyle style = _style}) {
  return MaterialApp(
    home: UploadLimitNote(style: style, clientFactory: clientFactory),
  );
}

class _TrackingClient extends MockClient {
  _TrackingClient(super.fn);

  int closeCount = 0;

  @override
  void close() {
    closeCount++;
    super.close();
  }
}

void main() {
  for (final megabytes in [10, 25]) {
    testWidgets('shows the backend byte limit of $megabytes MB', (
      tester,
    ) async {
      final client = _TrackingClient((request) async {
        expect(request.method, 'GET');
        expect(request.url.path.endsWith('/settings'), isTrue);
        return _settings(megabytes * 1024 * 1024, megabytes: 999);
      });
      await tester.pumpWidget(_host(() => client));
      await tester.pumpAndSettle();

      expect(find.text('$_baseText\nUp to $megabytes MB.'), findsOneWidget);
      expect(find.textContaining('999 MB'), findsNothing);
      expect(find.textContaining('50 MB'), findsNothing);
      expect(tester.widget<Text>(find.byType(Text)).style, _style);
      expect(client.closeCount, 1);
    });
  }

  testWidgets('preserves exact bytes for non-whole MB limits', (tester) async {
    await tester.pumpWidget(
      _host(() => MockClient((_) async => _settings(10485761))),
    );
    await tester.pumpAndSettle();
    expect(find.text('$_baseText\nUp to 10485761 bytes.'), findsOneWidget);
  });

  testWidgets('loading and timeout show no guessed limit', (tester) async {
    final pending = Completer<http.Response>();
    final client = _TrackingClient((_) => pending.future);
    await tester.pumpWidget(_host(() => client));
    expect(find.text(_baseText), findsOneWidget);
    expect(find.textContaining('Up to'), findsNothing);

    await tester.pump(const Duration(seconds: 9));
    expect(find.text(_baseText), findsOneWidget);
    expect(find.textContaining('Up to'), findsNothing);
    expect(client.closeCount, 1);

    pending.complete(_settings(10 * 1024 * 1024));
    await tester.pumpAndSettle();
    expect(find.text(_baseText), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('an unavailable backend leaves the base note', (tester) async {
    final client = _TrackingClient((_) async {
      throw http.ClientException('Backend unavailable');
    });
    await tester.pumpWidget(_host(() => client));
    await tester.pumpAndSettle();
    expect(find.text(_baseText), findsOneWidget);
    expect(find.textContaining('Up to'), findsNothing);
    expect(client.closeCount, 1);
    expect(tester.takeException(), isNull);
  });

  final invalidResponses = <String, http.Response>{
    'HTTP failure': http.Response(_settings(10485760).body, 503),
    'invalid JSON': http.Response('not JSON', 200),
    'wrong shape': http.Response('[]', 200),
    'unsuccessful status': http.Response(
      '{"status":false,"code":200,"data":{"max_file_size_bytes":10485760}}',
      200,
    ),
    'unsuccessful code': http.Response(
      '{"status":true,"code":400,"data":{"max_file_size_bytes":10485760}}',
      200,
    ),
    'missing data': http.Response('{"status":true,"code":200}', 200),
    'missing byte count': _settings(null),
    'string byte count': _settings('10485760'),
    'fractional byte count': _settings(10485760.5),
    'zero byte count': _settings(0),
    'negative byte count': _settings(-1),
  };
  for (final entry in invalidResponses.entries) {
    testWidgets('${entry.key} never displays a guessed limit', (tester) async {
      final client = _TrackingClient((_) async => entry.value);
      await tester.pumpWidget(_host(() => client));
      await tester.pumpAndSettle();
      expect(find.text(_baseText), findsOneWidget);
      expect(find.textContaining('Up to'), findsNothing);
      expect(client.closeCount, 1);
      expect(tester.takeException(), isNull);
    });
  }

  testWidgets('rebuilds update style without fetching again', (tester) async {
    var requests = 0;
    var clients = 0;
    http.Client factory() {
      clients++;
      return MockClient((_) async {
        requests++;
        return _settings(25 * 1024 * 1024);
      });
    }

    await tester.pumpWidget(_host(factory));
    await tester.pumpAndSettle();
    const updatedStyle = TextStyle(fontSize: 14, color: Colors.blue);
    await tester.pumpWidget(_host(factory, style: updatedStyle));
    await tester.pumpAndSettle();
    expect(requests, 1);
    expect(clients, 1);
    expect(find.text('$_baseText\nUp to 25 MB.'), findsOneWidget);
    expect(tester.widget<Text>(find.byType(Text)).style, updatedStyle);
  });

  testWidgets('disposal closes the client and ignores late response', (
    tester,
  ) async {
    final pending = Completer<http.Response>();
    final client = _TrackingClient((_) => pending.future);
    await tester.pumpWidget(_host(() => client));
    await tester.pumpWidget(const SizedBox.shrink());
    expect(client.closeCount, 1);

    pending.complete(_settings(25 * 1024 * 1024));
    await tester.pumpAndSettle();
    expect(client.closeCount, 1);
    expect(tester.takeException(), isNull);
  });
}
