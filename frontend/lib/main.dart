import 'package:flutter/material.dart';
import 'welcome.dart';
import 'normalize_screen.dart';
import 'evaluation_upload_screen.dart';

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
          onEvaluate: () => Navigator.of(context).push(
            MaterialPageRoute(builder: (_) => const EvaluationUploadScreen()),
          ),
        );
      },
    ),
  );
}
