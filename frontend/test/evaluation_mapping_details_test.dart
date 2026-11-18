import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:norm_align/evaluation_api.dart';
import 'package:norm_align/evaluation_mapping_details.dart';

const mappings = [
  EvaluationMapping(
    source: 'Personnel_Number',
    target: 'employee_id',
    expected: ['employee_id', 'employee_number'],
    correct: true,
    confidence: 0.98,
    needsReview: false,
    reason: 'Identifies an employee uniquely.',
  ),
  EvaluationMapping(
    source: 'Contact_Address',
    target: 'email_address',
    expected: ['email_address', 'work_email'],
    correct: true,
    confidence: 0.82,
    needsReview: true,
    reason: 'An accepted email field with lower confidence.',
  ),
  EvaluationMapping(
    source: 'Team_Name',
    target: 'department_code',
    expected: ['department_name', 'division_name'],
    correct: false,
    confidence: 0.74,
    needsReview: true,
    reason: 'The source contains names instead of codes.',
  ),
  EvaluationMapping(
    source: 'Legacy_Field',
    target: 'unmapped_legacy',
    expected: null,
    correct: false,
    confidence: 0.96,
    needsReview: false,
  ),
];

const searchKey = ValueKey('evaluation-mapping-search');

Finder row(EvaluationMapping mapping) => find.ancestor(
  of: find.text('${mapping.source} → ${mapping.target}'),
  matching: find.byType(ExpansionTile),
);

Future<void> pumpDetails(
  WidgetTester tester, {
  List<EvaluationMapping> data = mappings,
  Size size = const Size(1100, 900),
}) async {
  tester.view.devicePixelRatio = 1;
  tester.view.physicalSize = size;
  addTearDown(tester.view.resetDevicePixelRatio);
  addTearDown(tester.view.resetPhysicalSize);
  await tester.pumpWidget(
    MaterialApp(
      home: Scaffold(
        body: SingleChildScrollView(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: EvaluationMappingDetails(mappings: data),
          ),
        ),
      ),
    ),
  );
  await tester.pumpAndSettle();
}

Future<void> search(WidgetTester tester, String query) async {
  final field = find.byKey(searchKey);
  await tester.ensureVisible(field);
  await tester.enterText(field, query);
  await tester.pumpAndSettle();
}

Future<void> selectFilter(WidgetTester tester, String filter) async {
  final chip = find.byKey(ValueKey('evaluation-filter-$filter'));
  await tester.ensureVisible(chip);
  await tester.tap(chip);
  await tester.pumpAndSettle();
  expect(tester.widget<ChoiceChip>(chip).selected, isTrue);
}

Future<void> clearAll(WidgetTester tester) async {
  final action = find.text('Clear search and filters');
  await tester.ensureVisible(action);
  await tester.tap(action);
  await tester.pumpAndSettle();
}

void main() {
  for (final entry in [
    ('source', '  pErSoNnEl_NuMbEr  ', mappings[0]),
    ('target', '  DePaRtMeNt_CoDe  ', mappings[2]),
    ('expected alternative', '  DiViSiOn_NaMe  ', mappings[2]),
  ]) {
    testWidgets('Search matches ${entry.$1}, ignoring case and outer spaces', (
      tester,
    ) async {
      await pumpDetails(tester);
      await search(tester, entry.$2);

      expect(find.text('Showing 1 of 4 mappings'), findsOneWidget);
      expect(row(entry.$3), findsOneWidget);
      expect(find.byType(ExpansionTile), findsOneWidget);
      expect(tester.takeException(), isNull);
    });
  }

  testWidgets('Whitespace-only search leaves all mappings available', (
    tester,
  ) async {
    await pumpDetails(tester);
    await search(tester, '   ');

    expect(find.text('Showing 4 of 4 mappings'), findsOneWidget);
    expect(
      find.text('No mappings match your search and filter.'),
      findsNothing,
    );
  });

  testWidgets(
    'Correct and Incorrect use correctness, including unknown fields',
    (tester) async {
      await pumpDetails(tester);
      await selectFilter(tester, 'correct');

      expect(find.text('Showing 2 of 4 mappings'), findsOneWidget);
      expect(row(mappings[0]), findsOneWidget);
      expect(row(mappings[1]), findsOneWidget);
      expect(row(mappings[2]), findsNothing);
      expect(row(mappings[3]), findsNothing);

      await selectFilter(tester, 'incorrect');
      expect(find.text('Showing 2 of 4 mappings'), findsOneWidget);
      expect(row(mappings[0]), findsNothing);
      expect(row(mappings[1]), findsNothing);
      expect(row(mappings[2]), findsOneWidget);
      expect(row(mappings[3]), findsOneWidget);
      expect(
        find.descendant(
          of: row(mappings[3]),
          matching: find.text('Not in reference'),
        ),
        findsOneWidget,
      );
    },
  );

  testWidgets('Review required includes both correct and incorrect mappings', (
    tester,
  ) async {
    await pumpDetails(tester);
    await selectFilter(tester, 'review-required');

    expect(find.text('Showing 2 of 4 mappings'), findsOneWidget);
    expect(row(mappings[1]), findsOneWidget);
    expect(row(mappings[2]), findsOneWidget);
    expect(row(mappings[0]), findsNothing);
    expect(row(mappings[3]), findsNothing);
  });

  testWidgets('Search and status are combined and update in either order', (
    tester,
  ) async {
    await pumpDetails(tester);
    await search(tester, 'personnel');
    await selectFilter(tester, 'incorrect');

    expect(find.text('Showing 0 of 4 mappings'), findsOneWidget);
    expect(
      find.text('No mappings match your search and filter.'),
      findsOneWidget,
    );
    expect(find.byType(ExpansionTile), findsNothing);

    await search(tester, 'division');
    expect(find.text('Showing 1 of 4 mappings'), findsOneWidget);
    expect(row(mappings[2]), findsOneWidget);

    await selectFilter(tester, 'correct');
    expect(find.text('Showing 0 of 4 mappings'), findsOneWidget);
    await selectFilter(tester, 'review-required');
    expect(find.text('Showing 1 of 4 mappings'), findsOneWidget);
    expect(row(mappings[2]), findsOneWidget);
  });

  testWidgets('Clear search preserves the filter; clear all resets both', (
    tester,
  ) async {
    await pumpDetails(tester);
    await selectFilter(tester, 'incorrect');
    await search(tester, 'absent-field');
    expect(find.text('Showing 0 of 4 mappings'), findsOneWidget);

    final clearSearch = find.byTooltip('Clear search');
    await tester.ensureVisible(clearSearch);
    await tester.tap(clearSearch);
    await tester.pumpAndSettle();

    expect(
      tester.widget<TextField>(find.byKey(searchKey)).controller!.text,
      '',
    );
    expect(find.text('Showing 2 of 4 mappings'), findsOneWidget);
    expect(
      tester
          .widget<ChoiceChip>(
            find.byKey(const ValueKey('evaluation-filter-incorrect')),
          )
          .selected,
      isTrue,
    );

    await search(tester, 'missing-again');
    await clearAll(tester);
    expect(
      tester.widget<TextField>(find.byKey(searchKey)).controller!.text,
      '',
    );
    expect(find.text('Showing 4 of 4 mappings'), findsOneWidget);
    expect(
      tester
          .widget<ChoiceChip>(
            find.byKey(const ValueKey('evaluation-filter-all')),
          )
          .selected,
      isTrue,
    );
  });

  testWidgets(
    'Empty results and empty filtered results have distinct messages',
    (tester) async {
      await pumpDetails(tester, data: const []);
      expect(find.text('Showing 0 of 0 mappings'), findsOneWidget);
      expect(find.text('No mappings were returned.'), findsOneWidget);

      await search(tester, 'employee');
      expect(find.text('No mappings were returned.'), findsOneWidget);
      expect(
        find.text('No mappings match your search and filter.'),
        findsNothing,
      );

      await clearAll(tester);
      await selectFilter(tester, 'review-required');
      expect(find.text('No mappings were returned.'), findsOneWidget);

      await pumpDetails(tester);
      await search(tester, 'absent-field');
      expect(find.text('No mappings were returned.'), findsNothing);
      expect(
        find.text('No mappings match your search and filter.'),
        findsOneWidget,
      );
      expect(tester.takeException(), isNull);
    },
  );

  testWidgets('Unknown reference remains searchable and explains its status', (
    tester,
  ) async {
    await pumpDetails(tester);
    await selectFilter(tester, 'incorrect');
    await search(tester, 'LEGACY');
    expect(find.text('Showing 1 of 4 mappings'), findsOneWidget);
    expect(find.text('Not in reference'), findsOneWidget);

    await tester.tap(row(mappings[3]));
    await tester.pumpAndSettle();
    expect(find.text('Expected: No matching reference field'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('Expansion stays with its original mapping across filtering', (
    tester,
  ) async {
    await pumpDetails(tester);
    final originalKey = tester.widget<ExpansionTile>(row(mappings[0])).key;
    expect(originalKey, isNotNull);
    await tester.tap(row(mappings[0]));
    await tester.pumpAndSettle();
    expect(find.text(mappings[0].reason!), findsOneWidget);
    expect(
      find.text('Expected: employee_id or employee_number'),
      findsOneWidget,
    );

    await selectFilter(tester, 'incorrect');
    expect(row(mappings[0]), findsNothing);
    expect(row(mappings[2]), findsOneWidget);
    expect(find.text(mappings[2].reason!), findsNothing);

    await selectFilter(tester, 'all');
    expect(tester.widget<ExpansionTile>(row(mappings[0])).key, originalKey);
    expect(find.text(mappings[0].reason!), findsOneWidget);
    expect(find.text(mappings[2].reason!), findsNothing);
  });

  testWidgets('Search, filters, and expanded long values fit a narrow screen', (
    tester,
  ) async {
    const longMapping = EvaluationMapping(
      source: 'Very_Long_Imported_Employee_Contact_Information_Field',
      target: 'very_long_department_contact_address_from_import',
      expected: ['department_contact_address', 'department_work_email'],
      correct: false,
      confidence: 0.7,
      needsReview: true,
      reason:
          'Check whether this contact belongs to an employee or a department.',
    );
    await pumpDetails(
      tester,
      data: [longMapping, mappings[3]],
      size: const Size(390, 844),
    );
    expect(tester.takeException(), isNull);

    await selectFilter(tester, 'review-required');
    await search(tester, 'DEPARTMENT_WORK_EMAIL');
    expect(find.text('Showing 1 of 2 mappings'), findsOneWidget);
    await tester.ensureVisible(row(longMapping));
    await tester.tap(row(longMapping));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text(longMapping.reason!));
    expect(find.text(longMapping.reason!), findsOneWidget);
    expect(tester.takeException(), isNull);

    await clearAll(tester);
    expect(find.text('Showing 2 of 2 mappings'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
