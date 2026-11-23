import 'dart:convert';
import 'dart:typed_data';
import 'package:file_selector/file_selector.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:norm_align/evaluation_api.dart';
import 'package:norm_align/evaluation_upload_screen.dart';
import 'package:norm_align/welcome.dart';
import 'evaluation_flow_test.dart' show evaluationFixture, viewport, tapText;

XFile file(String name) => XFile.fromData(
  Uint8List.fromList(utf8.encode('example')),
  name: name,
  path: name,
);

void main() {
  for (final size in [const Size(1440, 900), const Size(390, 844)]) {
    testWidgets(
      'Standalone uploads both files, caches IDs, and resets result for a new reference at $size',
      (tester) async {
        viewport(tester, size);
        final calls = <String>[];
        var truthNumber = 0;
        final api = EvaluationApi(
          evaluateUrl: Uri.parse('http://test/evaluation-api/evaluate'),
          clientFactory: () => MockClient((request) async {
            calls.add(request.url.path);
            switch (request.url.path) {
              case '/evaluation-api/ground-truth':
                return http.Response(
                  '{"ground_truth_id":"truth-${++truthNumber}"}',
                  201,
                );
              case '/evaluation-api/backend-responses':
                return http.Response('{"response_id":"response-1"}', 201);
              case '/evaluation-api/evaluate-offline':
                expect(
                  request.url.queryParameters['ground_truth_id'],
                  'truth-$truthNumber',
                );
                expect(
                  request.url.queryParameters['response_id'],
                  'response-1',
                );
                expect(request.body, isEmpty);
                return http.Response(jsonEncode(evaluationFixture()), 200);
              default:
                throw StateError('Unexpected request: ${request.url}');
            }
          }),
        );
        await tester.pumpWidget(
          MaterialApp(
            home: EvaluationUploadScreen(
              api: api,
              pickFile: (truth) async =>
                  file(truth ? 'truth.csv' : 'analysis.json'),
            ),
          ),
        );
        expect(
          tester
              .widget<FilledButton>(
                find.widgetWithText(FilledButton, 'Run evaluation'),
              )
              .onPressed,
          isNull,
        );
        await tapText(tester, 'Choose ground truth');
        expect(
          tester
              .widget<FilledButton>(
                find.widgetWithText(FilledButton, 'Run evaluation'),
              )
              .onPressed,
          isNull,
        );
        await tapText(tester, 'Choose normalized file');
        await tapText(tester, 'Run evaluation');
        expect(find.text('Evaluation results'), findsOneWidget);
        expect(find.text('Continue to download'), findsNothing);
        expect(calls.length, 3);
        await tapText(tester, 'Back to files');
        await tapText(tester, 'Choose ground truth');
        await tapText(tester, 'Run evaluation');
        expect(
          calls.length,
          5,
        ); // New truth + evaluation; JSON is not re-uploaded.
        expect(truthNumber, 2);
        expect(tester.takeException(), isNull);
      },
    );
  }

  testWidgets('Expired uploads are re-uploaded only after explicit retry', (
    tester,
  ) async {
    viewport(tester, const Size(1280, 900));
    var uploads = 0, evaluations = 0;
    final api = EvaluationApi(
      evaluateUrl: Uri.parse('http://test/evaluate'),
      clientFactory: () => MockClient((request) async {
        if (request.url.path == '/ground-truth') {
          uploads++;
          return http.Response('{"ground_truth_id":"gt"}', 201);
        }
        if (request.url.path == '/backend-responses') {
          uploads++;
          return http.Response('{"response_id":"response"}', 201);
        }
        evaluations++;
        return evaluations == 1
            ? http.Response(
                '{"detail":"Ground truth not found or expired"}',
                404,
              )
            : http.Response(jsonEncode(evaluationFixture()), 200);
      }),
    );
    await tester.pumpWidget(
      MaterialApp(
        home: EvaluationUploadScreen(
          api: api,
          pickFile: (truth) async =>
              file(truth ? 'truth.csv' : 'analysis.json'),
        ),
      ),
    );
    await tapText(tester, 'Choose ground truth');
    await tapText(tester, 'Choose normalized file');
    await tapText(tester, 'Run evaluation');
    expect(uploads, 2);
    expect(evaluations, 1);
    expect(find.textContaining('expired or is unavailable'), findsOneWidget);
    await tapText(tester, 'Try again');
    expect(uploads, 4);
    expect(evaluations, 2);
    expect(find.text('Evaluation results'), findsOneWidget);
  });

  testWidgets('Welcome exposes standalone evaluation when connected', (
    tester,
  ) async {
    viewport(tester, const Size(1280, 900));
    var opened = false;
    await tester.pumpWidget(
      MaterialApp(home: WelcomeScreen(onEvaluate: () => opened = true)),
    );
    await tester.pumpAndSettle();
    await tapText(tester, 'Evaluate results');
    expect(opened, isTrue);
  });

  testWidgets(
    'Standalone leaving a selected upload warns and Stay preserves selection',
    (tester) async {
      viewport(tester, const Size(1280, 900));
      await tester.pumpWidget(
        MaterialApp(
          home: Builder(
            builder: (context) => TextButton(
              onPressed: () => Navigator.of(context).push(
                MaterialPageRoute(
                  builder: (_) => EvaluationUploadScreen(
                    pickFile: (_) async => file('truth.csv'),
                  ),
                ),
              ),
              child: const Text('Open'),
            ),
          ),
        ),
      );
      await tapText(tester, 'Open');
      await tapText(tester, 'Choose ground truth');
      await tapText(tester, 'Back to home');
      expect(find.text('Return to home?'), findsOneWidget);
      await tapText(tester, 'Stay');
      expect(find.text('truth.csv'), findsOneWidget);
      await tapText(tester, 'Back to home');
      await tapText(tester, 'Return to home');
      expect(find.text('Open'), findsOneWidget);
    },
  );
}
