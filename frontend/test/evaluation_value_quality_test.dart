import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:norm_align/evaluation_api.dart';
import 'package:norm_align/evaluation_value_quality.dart';

EvaluationResult result(Map<String, dynamic> values) => EvaluationResult(
  model: 'test',
  metrics: const EvaluationMetrics(
    mappingAccuracy: 1,
    coverage: 1,
    highConfidenceAccuracy: 1,
    humanReviewRate: 0,
  ),
  mappings: const [],
  unmappedSources: const [],
  valueMetrics: values,
);

void main() {
  for (final width in [1280.0, 390.0]) {
    testWidgets(
      'value quality displays service metrics and column checks at $width',
      (tester) async {
        tester.view.devicePixelRatio = 1;
        tester.view.physicalSize = Size(width, 900);
        addTearDown(tester.view.resetDevicePixelRatio);
        addTearDown(tester.view.resetPhysicalSize);
        await tester.pumpWidget(
          MaterialApp(
            home: Scaffold(
              body: SingleChildScrollView(
                child: EvaluationValueQuality(
                  data: result({
                    'mean_column_conformance': 0.75,
                    'weakest_column_conformance': 0.30,
                    'fully_conformant_rows': 0.0,
                    'rows_evaluated': 100,
                    'rows_expected': 100,
                    'columns_evaluated': 1,
                    'per_column': [
                      {
                        'source': 'Salary',
                        'target': 'salary',
                        'format': 'integer',
                        'conformance': 0.67,
                        'conforming': 67,
                        'total': 100,
                        'status': 'evaluated',
                        'examples': [
                          {'row': 4, 'value': '12.50', 'error': 'not_integer'},
                          {'row': 7, 'value': '', 'error': 'empty'},
                        ],
                      },
                    ],
                    'columns_unprofiled': ['Name'],
                    'extra_columns': ['currency'],
                    'notes': [
                      {'message': 'Only configured format rules are checked.'},
                    ],
                  }),
                ),
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();
        expect(find.text('Value quality'), findsOneWidget);
        expect(find.text('75.0%'), findsOneWidget);
        expect(find.text('30.0%'), findsOneWidget);
        expect(find.text('0.0%'), findsOneWidget);
        expect(find.text('67.0%'), findsOneWidget);
        expect(
          find.descendant(
            of: find.byType(DataTable),
            matching: find.text('Salary → salary'),
          ),
          findsOneWidget,
        );
        expect(
          find.descendant(
            of: find.byType(ExpansionTile),
            matching: find.text('Salary → salary'),
          ),
          findsOneWidget,
        );
        expect(find.text('Without format rules: Name'), findsOneWidget);
        expect(find.text('Extra normalized columns: currency'), findsOneWidget);
        expect(find.text('Expected an integer'), findsNothing);
        await tester.ensureVisible(find.text('View failed values'));
        await tester.tap(find.text('View failed values'));
        await tester.pumpAndSettle();
        expect(find.text('Row 4'), findsOneWidget);
        expect(find.text('“12.50”'), findsOneWidget);
        expect(find.text('Expected an integer'), findsOneWidget);
        expect(find.text('(empty value)'), findsOneWidget);
        expect(find.text('Empty value'), findsOneWidget);
        expect(find.textContaining('up to 5 per column'), findsOneWidget);
        await tester.ensureVisible(find.text('View failed values'));
        await tester.tap(find.text('View failed values'));
        await tester.pumpAndSettle();
        expect(find.text('Expected an integer'), findsNothing);
        expect(tester.takeException(), isNull);
      },
    );
  }
  testWidgets('missing value metrics are unavailable rather than zero', (
    tester,
  ) async {
    await tester.pumpWidget(
      MaterialApp(
        home: Scaffold(body: EvaluationValueQuality(data: result({}))),
      ),
    );
    expect(find.textContaining('Value checks are unavailable'), findsOneWidget);
    expect(find.text('0.0%'), findsNothing);
    expect(find.byType(DataTable), findsNothing);
  });
}
