import 'dart:convert';
import 'dart:typed_data';
import 'package:file_selector/file_selector.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:norm_align/analysis_flow.dart';
import 'package:norm_align/api_service.dart';
import 'package:norm_align/normalization_api.dart';
import 'package:norm_align/evaluation_api.dart';
import 'package:norm_align/evaluation_results_screen.dart';
import 'package:norm_align/review_screen.dart';
import 'package:norm_align/download_screen.dart';

Map<String, dynamic> analysisFixture() => {
  'status': true,
  'code': 200,
  'data': {
    'model': 'test-model',
    'download_id': 'ce478d9b2f174813a78b58a89fd202f0',
    'normalized': {
      'columns': ['employee_id'],
      'rows': [
        {'employee_id': 'A001'},
      ],
    },
    'mappings': [
      {
        'source': 'Employee_ID',
        'target': 'employee_id',
        'confidence': 0.98,
        'status': 'high_confidence',
        'dtype': 'string',
        'description': 'Identifier',
        'reason': 'Unique identifier',
      },
    ],
    'warnings': [],
  },
};
Map<String, dynamic> evaluationFixture({bool unavailable = false}) => {
  'model': 'test-model',
  'mapping_metrics': {
    'mapping_accuracy': unavailable ? null : 1,
    'coverage': 1,
    'high_confidence_accuracy': 1,
    'human_review_rate': 0,
  },
  'category_accuracy': {},
  'mapping_results': [
    {
      'source': 'Employee_ID',
      'target': 'employee_id',
      'expected': unavailable ? null : ['employee_id', 'employee_number'],
      'correct': !unavailable,
      'confidence': 0.98,
      'needs_review': false,
      'difficulty_category': unavailable ? null : 'easy',
      'reason': 'Unique identifier',
    },
  ],
  'unmapped_sources': [],
  'schema_metrics': null,
};
void viewport(WidgetTester tester, Size size) {
  tester.view.devicePixelRatio = 1;
  tester.view.physicalSize = size;
  addTearDown(tester.view.resetDevicePixelRatio);
  addTearDown(tester.view.resetPhysicalSize);
}

Future<void> tapText(WidgetTester tester, String label) async {
  expect(
    find.text(label),
    findsWidgets,
    reason: 'The expected action must be visible before tapping it.',
  );
  final finder = find.text(label).first;
  await tester.ensureVisible(finder);
  await tester.tap(finder);
  await tester.pumpAndSettle();
}

void main() {
  testWidgets(
    'Evaluate reuses analysis, caches results, and preserves Excel download',
    (tester) async {
      viewport(tester, const Size(1440, 900));
      var analysisCalls = 0, evaluationCalls = 0, downloadCalls = 0;
      final analysisApi = AnalysisApi(
        analyzeUrl: Uri.parse('http://test/analyze'),
        clientFactory: () => MockClient((_) async {
          analysisCalls++;
          return http.Response(jsonEncode(analysisFixture()), 200);
        }),
      );
      final evaluationApi = EvaluationApi(
        evaluateUrl: Uri.parse('http://test/evaluate'),
        clientFactory: () => MockClient((request) async {
          if (request.url.path == '/ground-truth') {
            return http.Response('{"ground_truth_id":"gt-test"}', 201);
          }
          expect(request.url.queryParameters['ground_truth_id'], 'gt-test');
          evaluationCalls++;
          expect(request.method, 'POST');
          expect(jsonDecode(request.body), {
            'data': {
              'normalized': analysisFixture()['data']['normalized'],
              'model': 'test-model',
              'mappings': [
                {
                  'source': 'Employee_ID',
                  'target': 'employee_id',
                  'confidence': 0.98,
                  'reason': 'Unique identifier',
                },
              ],
            },
          });
          return http.Response(jsonEncode(evaluationFixture()), 200);
        }),
      );
      final excelApi = NormalizationApi(
        normalizeUrl: Uri.parse('http://test/normalize'),
        clientFactory: () => MockClient((request) async {
          downloadCalls++;
          expect(request.method, 'GET');
          expect(
            request.url.path,
            '/normalize/ce478d9b2f174813a78b58a89fd202f0',
          );
          return http.Response.bytes(
            [80, 75, 3, 4, 0, 255, 128],
            200,
            headers: {'content-type': normalizedExcelMimeType},
          );
        }),
      );
      await tester.pumpWidget(
        MaterialApp(
          home: AnalysisFlowScreen(
            file: XFile.fromData(
              Uint8List.fromList(utf8.encode('Employee_ID\nA001\n')),
              name: 'hr.csv',
              path: 'hr.csv',
            ),
            fileSize: 17,
            api: analysisApi,
            evaluationApi: evaluationApi,
            pickEvaluationFile: (_) async => XFile.fromData(
              Uint8List.fromList(
                utf8.encode(
                  'source,Employee_ID\naccepted_names,employee_id\ncategory,easy',
                ),
              ),
              name: 'truth.csv',
              path: 'truth.csv',
            ),
            normalizationApi: excelApi,
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tapText(tester, 'Continue to results');
      await tapText(tester, 'Evaluate');
      await tapText(tester, 'Choose ground truth');
      await tapText(tester, 'Run evaluation');
      expect(find.byType(EvaluationResultsScreen), findsOneWidget);
      expect(find.text('100%'), findsNWidgets(3));
      expect(find.text('0%'), findsOneWidget);
      expect(analysisCalls, 1);
      expect(evaluationCalls, 1);
      expect(downloadCalls, 0);
      expect(find.text('Evaluate results'), findsOneWidget);
      final searchField = find.byKey(
        const ValueKey('evaluation-mapping-search'),
      );
      await tester.ensureVisible(searchField);
      await tester.enterText(searchField, '  EMPLOYEE  ');
      await tester.pumpAndSettle();
      expect(find.text('Showing 1 of 1 mappings'), findsOneWidget);

      final incorrect = find.byKey(
        const ValueKey('evaluation-filter-incorrect'),
      );
      await tester.ensureVisible(incorrect);
      await tester.tap(incorrect);
      await tester.pumpAndSettle();
      expect(
        find.text('No mappings match your search and filter.'),
        findsOneWidget,
      );
      // Filtering changes the detail rows, never the returned summary metrics.
      expect(find.text('100%'), findsNWidgets(3));
      expect(find.text('0%'), findsOneWidget);

      final correct = find.byKey(const ValueKey('evaluation-filter-correct'));
      await tester.ensureVisible(correct);
      await tester.tap(correct);
      await tester.pumpAndSettle();
      expect(find.text('Showing 1 of 1 mappings'), findsOneWidget);
      await tapText(tester, 'Clear search and filters');
      expect(analysisCalls, 1);
      expect(evaluationCalls, 1);
      expect(downloadCalls, 0);
      await tapText(tester, 'Back to review');
      expect(find.byType(ReviewScreen), findsOneWidget);
      await tapText(tester, 'Evaluate');
      expect(evaluationCalls, 1);
      await tapText(tester, 'Continue to download');
      expect(find.byType(DownloadScreen), findsOneWidget);
      expect(
        tester
            .widget<DownloadScreen>(find.byType(DownloadScreen))
            .outputFileName,
        'hr_normalized.xlsx',
      );
      expect(downloadCalls, 1);
      expect(analysisCalls, 1);
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets(
    'Evaluation failure keeps analysis and retries only when requested',
    (tester) async {
      viewport(tester, const Size(1440, 900));
      var analysisCalls = 0, evaluationCalls = 0;
      final analysisApi = AnalysisApi(
        analyzeUrl: Uri.parse('http://test/analyze'),
        clientFactory: () => MockClient((_) async {
          analysisCalls++;
          return http.Response(jsonEncode(analysisFixture()), 200);
        }),
      );
      final evaluationApi = EvaluationApi(
        evaluateUrl: Uri.parse('http://test/evaluate'),
        clientFactory: () => MockClient((request) async {
          if (request.url.path == '/ground-truth') {
            return http.Response('{"ground_truth_id":"gt-test"}', 201);
          }
          expect(request.url.queryParameters['ground_truth_id'], 'gt-test');
          evaluationCalls++;
          return evaluationCalls == 1
              ? http.Response('unavailable', 503)
              : http.Response(jsonEncode(evaluationFixture()), 200);
        }),
      );
      await tester.pumpWidget(
        MaterialApp(
          home: AnalysisFlowScreen(
            file: XFile.fromData(
              Uint8List.fromList([65]),
              name: 'hr.csv',
              path: 'hr.csv',
            ),
            fileSize: 1,
            api: analysisApi,
            evaluationApi: evaluationApi,
            pickEvaluationFile: (_) async => XFile.fromData(
              Uint8List.fromList(
                utf8.encode(
                  'source,Employee_ID\naccepted_names,employee_id\ncategory,easy',
                ),
              ),
              name: 'truth.csv',
              path: 'truth.csv',
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tapText(tester, 'Continue to results');
      await tapText(tester, 'Evaluate');
      await tapText(tester, 'Choose ground truth');
      await tapText(tester, 'Run evaluation');
      expect(find.text('Evaluation could not finish'), findsOneWidget);
      expect(evaluationCalls, 1);
      await tapText(tester, 'Try again');
      expect(find.text('100%'), findsNWidgets(3));
      expect(evaluationCalls, 2);
      expect(analysisCalls, 1);
      await tapText(tester, 'Back to review');
      expect(find.byType(ReviewScreen), findsOneWidget);
      expect(tester.takeException(), isNull);
    },
  );

  for (final size in [const Size(1280, 800), const Size(390, 844)]) {
    testWidgets(
      'Dashboard handles unavailable metrics and unknown reference at $size',
      (tester) async {
        viewport(tester, size);
        await tester.pumpWidget(
          MaterialApp(
            home: EvaluationResultsScreen(
              fileName: 'hr.csv',
              result: EvaluationResult.fromJson(
                evaluationFixture(unavailable: true),
              ),
              onBackToReview: () {},
              onDownload: () {},
            ),
          ),
        );
        await tester.pumpAndSettle();
        final mappingAccuracyCard = find.byWidgetPredicate(
          (widget) =>
              widget is Tooltip &&
              widget.message == 'Correct mappings among the returned mappings.',
        );
        expect(mappingAccuracyCard, findsOneWidget);
        expect(
          find.descendant(
            of: mappingAccuracyCard,
            matching: find.text('Unavailable'),
          ),
          findsOneWidget,
        );
        expect(find.text('0%'), findsOneWidget);
        await tester.ensureVisible(find.text('Not in reference'));
        expect(find.text('Not in reference'), findsOneWidget);
        expect(tester.takeException(), isNull);
      },
    );
  }
}
