import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:norm_align/review_screen.dart';

void main() {
  for (final width in [1440.0, 390.0]) {
    testWidgets(
      'normalization search and review filter preserve run totals at $width',
      (tester) async {
        tester.view.devicePixelRatio = 1;
        tester.view.physicalSize = Size(width, 950);
        addTearDown(tester.view.resetDevicePixelRatio);
        addTearDown(tester.view.resetPhysicalSize);
        await tester.pumpWidget(
          const MaterialApp(
            home: ReviewScreen(
              fileName: 'hr.csv',
              fileSize: 100,
              fields: [
                ReviewField(
                  sourceField: 'Name',
                  proposedField: 'full_name',
                  dataType: 'string',
                  confidence: 0.98,
                  reviewRequired: false,
                  explanation: 'Name explanation',
                ),
                ReviewField(
                  sourceField: 'Pay',
                  proposedField: 'salary',
                  dataType: 'integer',
                  confidence: 0.91,
                  reviewRequired: true,
                  explanation: 'Salary explanation',
                ),
              ],
              runData: {
                'time': {
                  'preprocessing_ms': 135,
                  'gemini_ms': 17594,
                  'postprocessing_ms': 116,
                },
                'tokens': {'total': 4455},
              },
            ),
          ),
        );
        await tester.pumpAndSettle();
        expect(find.text('Normalization results'), findsOneWidget);
        expect(find.text('17.85 s'), findsOneWidget);
        expect(find.text('4,455'), findsOneWidget);
        final search = find.byKey(const ValueKey('normalization-search'));
        await tester.ensureVisible(search);
        await tester.enterText(search, 'NAME');
        await tester.pumpAndSettle();
        expect(find.text('Showing 1 of 2 fields'), findsOneWidget);
        expect(find.text('Name explanation'), findsOneWidget);
        expect(find.text('17.85 s'), findsOneWidget);
        await tester.enterText(search, '');
        final filter = find.byKey(const ValueKey('normalization-needs-review'));
        await tester.ensureVisible(filter);
        await tester.tap(filter);
        await tester.pumpAndSettle();
        expect(
          find.byKey(const ValueKey('normalization-field-0')),
          findsNothing,
        );
        expect(
          find.byKey(const ValueKey('normalization-field-1')),
          findsOneWidget,
        );
        expect(find.text('Salary explanation'), findsOneWidget);
        await tester.enterText(search, 'not-found');
        await tester.pumpAndSettle();
        expect(
          find.text('No mappings match your search and filter.'),
          findsOneWidget,
        );
        final breakdown = find.byKey(const ValueKey('run-performance'));
        await tester.ensureVisible(breakdown);
        await tester.tap(breakdown);
        await tester.pumpAndSettle();
        expect(find.text('Run performance'), findsOneWidget);
        expect(find.text('135 ms'), findsOneWidget);
        expect(tester.takeException(), isNull);
      },
    );
  }
}
