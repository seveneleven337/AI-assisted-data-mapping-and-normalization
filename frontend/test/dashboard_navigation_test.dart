import 'package:file_selector/file_selector.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:norm_align/evaluation_api.dart';
import 'package:norm_align/evaluation_upload_screen.dart';

void main() {
  for (final size in [const Size(1280, 850), const Size(390, 844)]) {
    testWidgets(
      'dashboard preserves results when leaving is cancelled at $size',
      (tester) async {
        tester.view.devicePixelRatio = 1;
        tester.view.physicalSize = size;
        addTearDown(tester.view.resetDevicePixelRatio);
        addTearDown(tester.view.resetPhysicalSize);
        final session = EvaluationSession()
          ..backendResponse = XFile('normalized.xlsx')
          ..groundTruth = XFile('reference.csv')
          ..result = const EvaluationResult(
            model: 'test-model',
            metrics: EvaluationMetrics(
              mappingAccuracy: 1,
              coverage: 1,
              highConfidenceAccuracy: 1,
              humanReviewRate: 0.571,
            ),
            mappings: [],
            unmappedSources: [],
            evaluationMs: 67.533,
            processing: {
              'total_ms': 17845,
              'preprocessing_ms': 135,
              'ai_ms': 17594,
              'postprocessing_ms': 116,
              'tokens': {'total': 4455},
            },
          );
        await tester.pumpWidget(
          MaterialApp(
            home: Builder(
              builder: (context) => Scaffold(
                body: TextButton(
                  onPressed: () => Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => EvaluationUploadScreen(session: session),
                    ),
                  ),
                  child: const Text('Open evaluation'),
                ),
              ),
            ),
          ),
        );
        await tester.tap(find.text('Open evaluation'));
        await tester.pumpAndSettle();
        expect(find.text('WORKSPACE'), findsNothing);
        expect(find.text('17.85 s'), findsOneWidget);
        expect(find.text('4,455'), findsOneWidget);
        await tester.tap(find.byKey(const ValueKey('nav-normalize')));
        await tester.pumpAndSettle();
        expect(find.text('Switch to normalization?'), findsOneWidget);
        await tester.tap(find.text('Stay'));
        await tester.pumpAndSettle();
        expect(find.text('normalized.xlsx'), findsOneWidget);
        expect(find.text('Evaluation results'), findsOneWidget);
        await tester.tap(find.byKey(const ValueKey('home-logo')));
        await tester.pumpAndSettle();
        expect(find.text('Return to home?'), findsOneWidget);
        await tester.tap(find.widgetWithText(FilledButton, 'Return to home'));
        await tester.pumpAndSettle();
        expect(find.text('Open evaluation'), findsOneWidget);
        expect(tester.takeException(), isNull);
      },
    );
  }
}
