import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:norm_align/normalization_run_metrics.dart';

void main() {
  testWidgets('normalization displays run totals and token breakdown', (
    tester,
  ) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: SingleChildScrollView(
            child: NormalizationRunMetrics(
              data: {
                'time': {
                  'preprocessing_ms': 135,
                  'gemini_ms': 17594,
                  'postprocessing_ms': 116,
                },
                'tokens': {
                  'prompt': 1636,
                  'response': 1819,
                  'thinking': 1000,
                  'total': 4455,
                },
              },
            ),
          ),
        ),
      ),
    );
    expect(find.text('17.85 s'), findsOneWidget);
    expect(find.text('4,455'), findsOneWidget);
    await tester.tap(find.text('View breakdown'));
    await tester.pumpAndSettle();
    expect(find.text('135 ms'), findsOneWidget);
    expect(find.text('17.59 s'), findsOneWidget);
    expect(find.text('116 ms'), findsOneWidget);
    expect(find.text('1,636'), findsOneWidget);
    expect(find.text('1,819'), findsOneWidget);
    expect(find.text('1,000'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
  testWidgets('missing stages do not produce a misleading total', (
    tester,
  ) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: NormalizationRunMetrics(
            data: {
              'time': {'gemini_ms': 1000},
              'tokens': {'total': 0},
            },
          ),
        ),
      ),
    );
    expect(find.text('Unavailable'), findsOneWidget);
    expect(find.text('0'), findsOneWidget);
    expect(find.text('1.00 s'), findsNothing);
  });
}
