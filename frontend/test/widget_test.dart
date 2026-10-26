import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'package:norm_align/main.dart';
import 'package:norm_align/normalize_screen.dart';

void main() {
  testWidgets('Welcome opens upload and requires a file', (tester) async {
    // Use a desktop-sized window for this desktop/web interface.
    tester.view.devicePixelRatio = 1;
    tester.view.physicalSize = const Size(1280, 850);
    addTearDown(tester.view.resetDevicePixelRatio);
    addTearDown(tester.view.resetPhysicalSize);

    await tester.pumpWidget(const MyApp());
    await tester.pumpAndSettle();

    expect(find.text('Welcome to NormAlign'), findsOneWidget);

    // Open normalization using the sidebar.
    await tester.tap(find.widgetWithText(TextButton, 'Normalize data'));
    await tester.pumpAndSettle();

    expect(find.byType(NormalizeScreen), findsOneWidget);
    expect(find.text('Domain (optional)'), findsOneWidget);

    // Normalization must remain disabled until a file is selected.
    final normalizeButton = tester.widget<FilledButton>(
      find.widgetWithText(FilledButton, 'Normalize data'),
    );
    expect(normalizeButton.onPressed, isNull);
  });
}
