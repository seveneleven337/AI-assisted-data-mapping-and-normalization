import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:norm_align/download_screen.dart';
import 'package:norm_align/normalize_screen.dart';
import 'package:norm_align/processing_screen.dart';
import 'package:norm_align/review_screen.dart';
import 'package:norm_align/welcome.dart';

const _fields = [
  ReviewField(
    sourceField: 'Employee_ID',
    proposedField: 'employee_id',
    dataType: 'string',
    reviewRequired: false,
    confidence: 0.98,
  ),
];

void _viewport(WidgetTester tester, double width) {
  tester.view.devicePixelRatio = 1;
  tester.view.physicalSize = Size(width, 1000);
  addTearDown(tester.view.resetDevicePixelRatio);
  addTearDown(tester.view.resetPhysicalSize);
}

Future<void> _show(WidgetTester tester, Widget screen) async {
  await tester.pumpWidget(MaterialApp(home: screen));
  await tester.pumpAndSettle();
  expect(find.text('Evaluate results'), findsOneWidget);
  expect(find.text('Normalize data'), findsWidgets);
  expect(find.text('WORKSPACE'), findsNothing);
  expect(find.byKey(const ValueKey('home-logo')), findsOneWidget);
  expect(tester.takeException(), isNull);
}

Future<void> _tapAction(WidgetTester tester, String label) async {
  final action = find.text(label);
  expect(action, findsOneWidget);
  await tester.ensureVisible(action);
  await tester.tap(action);
  await tester.pumpAndSettle();
}

http.Client _settingsClient() => MockClient(
  (_) async => http.Response(
    jsonEncode({
      'status': true,
      'code': 200,
      'data': {
        'max_file_size_bytes': 10 * 1024 * 1024,
        'domains': ['hr'],
      },
    }),
    200,
  ),
);

void main() {
  for (final width in [1440.0, 520.0]) {
    testWidgets('welcome and upload expose normalization at $width px', (
      tester,
    ) async {
      _viewport(tester, width);
      var started = false;
      await _show(tester, WelcomeScreen(onNormalize: () => started = true));
      expect(find.text('Evaluate after normalization'), findsOneWidget);
      expect(
        find.widgetWithText(TextButton, 'Evaluate results'),
        findsOneWidget,
      );
      await tester.tap(find.widgetWithText(TextButton, 'Normalize data'));
      await tester.pumpAndSettle();
      expect(started, isTrue);

      await _show(
        tester,
        NormalizeScreen(settingsClientFactory: _settingsClient),
      );
      expect(find.text('Evaluate'), findsNothing);
    });

    testWidgets('processing exposes both workspace destinations at $width px', (
      tester,
    ) async {
      _viewport(tester, width);
      var evaluated = false;
      await _show(
        tester,
        ProcessingScreen(
          fileName: 'hr.csv',
          fileSize: 17,
          status: ProcessingStatus.waiting,
          onEvaluate: () => evaluated = true,
        ),
      );
      expect(find.text('Evaluate'), findsNothing);
      expect(evaluated, isFalse);
    });

    testWidgets('review keeps evaluation tied to a real result at $width px', (
      tester,
    ) async {
      _viewport(tester, width);
      var evaluated = 0;
      await _show(
        tester,
        ReviewScreen(
          fileName: 'hr.csv',
          fileSize: 17,
          fields: _fields,
          onEvaluateResult: () => evaluated++,
        ),
      );
      await _tapAction(tester, 'Evaluate');
      expect(evaluated, 1);

      await _show(
        tester,
        ReviewScreen(
          fileName: 'hr.csv',
          fileSize: 17,
          fields: _fields,
          sampleData: true,
          onEvaluateResult: () => evaluated++,
        ),
      );
      expect(
        tester
            .widget<OutlinedButton>(
              find.widgetWithText(OutlinedButton, 'Evaluate'),
            )
            .onPressed,
        isNull,
      );

      await _show(
        tester,
        ReviewScreen(
          fileName: 'hr.csv',
          fileSize: 17,
          onEvaluateResult: () => evaluated++,
        ),
      );
      expect(
        tester
            .widget<OutlinedButton>(
              find.widgetWithText(OutlinedButton, 'Evaluate'),
            )
            .onPressed,
        isNull,
      );
      expect(evaluated, 1);
    });

    testWidgets(
      'download keeps the result action and saving guard at $width px',
      (tester) async {
        _viewport(tester, width);
        var evaluated = 0;
        await _show(
          tester,
          DownloadScreen(
            sourceFileName: 'hr.csv',
            outputFileName: 'normalized.csv',
            onEvaluate: () => evaluated++,
          ),
        );
        await _tapAction(tester, 'Evaluate');
        expect(evaluated, 1);

        await _show(
          tester,
          DownloadScreen(
            sourceFileName: 'hr.csv',
            outputFileName: 'normalized.csv',
            isSaving: true,
            onEvaluate: () => evaluated++,
          ),
        );
        expect(
          tester
              .widget<OutlinedButton>(
                find.widgetWithText(OutlinedButton, 'Evaluate'),
              )
              .onPressed,
          isNull,
        );

        await _show(
          tester,
          DownloadScreen(
            sourceFileName: 'hr.csv',
            onEvaluate: () => evaluated++,
          ),
        );
        expect(find.text('Evaluate'), findsNothing);
        expect(evaluated, 1);
      },
    );
  }
}
