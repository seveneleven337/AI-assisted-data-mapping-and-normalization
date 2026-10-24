import 'package:flutter/material.dart';
import 'welcome.dart';
import 'normalize_screen.dart';

void main() => runApp(const MyApp());

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'NormAlign',
    debugShowCheckedModeBanner: false,
    theme: ThemeData(
      useMaterial3: true,
      fontFamily: 'Inter',
      colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF00858A)),
    ),
    home: Builder(
      builder: (context) {
        void openNormalization() => Navigator.of(
          context,
        ).push(MaterialPageRoute(builder: (_) => const NormalizeScreen()));
        return WelcomeScreen(
          onNormalize: openNormalization,
          onEvaluate: () => showDialog<void>(
            context: context,
            builder: (dialogContext) => AlertDialog(
              title: const Text('Evaluate a normalization result'),
              content: const Text(
                'Normalize your CSV, then select Evaluate this result on the review screen. '
                'Evaluation uses the built-in HR reference (hr_001). '
                'Uploading your own ground truth is planned for the final product.',
              ),
              actions: [
                TextButton(
                  onPressed: () => Navigator.pop(dialogContext),
                  child: const Text('Close'),
                ),
                FilledButton(
                  onPressed: () {
                    Navigator.pop(dialogContext);
                    openNormalization();
                  },
                  child: const Text('Normalize data'),
                ),
              ],
            ),
          ),
        );
      },
    ),
  );
}
