import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:norm_align/evaluation_api.dart';
import 'package:norm_align/evaluation_dashboard_charts.dart';
import 'evaluation_flow_test.dart'
    show analysisFixture, evaluationFixture, viewport;

void main() {
  test('current-run request retains normalized values and domain metadata', () {
    final source = analysisFixture();
    source['data']['domain'] = {
      'sent': true,
      'name': 'hr',
      'has_knowledge': true,
    };
    final request = EvaluationRequest.fromAnalysis(source).toJson()['data'];
    expect(request['normalized'], source['data']['normalized']);
    expect(request['domain'], source['data']['domain']);
    request['normalized']['rows'].clear();
    expect(source['data']['normalized']['rows'], isNotEmpty);
  });
  test(
    'additional evaluation metrics are retained and absent metrics stay absent',
    () {
      final json = evaluationFixture();
      json['category_accuracy'] = {
        'easy': {'accuracy': 1, 'correct': 1, 'total': 1},
      };
      json['value_metrics'] = {
        'mean_column_conformance': 0.9,
        'rows_evaluated': 10,
      };
      json['domain_knowledge_used'] = true;
      json['success_criteria'] = {'highest_tier': 'baseline', 'tiers': []};
      final result = EvaluationResult.fromJson(json);
      expect(result.categoryAccuracy['easy']['total'], 1);
      expect(result.valueMetrics['rows_evaluated'], 10);
      expect(result.domainKnowledgeUsed, isTrue);
      expect(result.successCriteria['highest_tier'], 'baseline');
      final legacy = EvaluationResult.fromJson(evaluationFixture());
      expect(legacy.valueMetrics, isEmpty);
      expect(legacy.domainKnowledgeUsed, isNull);
    },
  );
  for (final width in [1280.0, 390.0]) {
    testWidgets('charts handle missing data at $width', (tester) async {
      viewport(tester, Size(width, 900));
      final result = EvaluationResult.fromJson(evaluationFixture());
      await tester.pumpWidget(
        MaterialApp(
          home: Scaffold(
            body: SingleChildScrollView(
              child: Padding(
                padding: const EdgeInsets.all(16),
                child: Column(
                  children: [EvaluationDashboardCharts(data: result)],
                ),
              ),
            ),
          ),
        ),
      );
      await tester.pumpAndSettle();
      expect(find.text('Mapping breakdown'), findsOneWidget);
      expect(find.text('Correct'), findsOneWidget);
      expect(find.text('Unavailable'), findsWidgets);
      expect(find.text('Accuracy by difficulty category'), findsNothing);
      expect(find.text('Value-format quality'), findsNothing);
      expect(find.text('Success criteria'), findsNothing);
      expect(tester.takeException(), isNull);
    });
  }
}
