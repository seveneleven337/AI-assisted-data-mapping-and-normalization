import 'package:flutter/material.dart';
import 'welcome.dart';
import 'normalize_screen.dart';
import 'evaluate_screen.dart';

void main() {
  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'NormAlign',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        useMaterial3: true,
        fontFamily: 'Inter',
        colorScheme: ColorScheme.fromSeed(seedColor: const Color(0xFF00858A)),
      ),
      home: Builder(
        builder: (context) {
          return WelcomeScreen(
            onNormalize: () {
              Navigator.of(context).push(
                MaterialPageRoute(builder: (_) => const NormalizeScreen()),
              );
            },
            onEvaluate: () {
              Navigator.of(context).push(
                MaterialPageRoute(
                  builder: (evaluationContext) {
                    return EvaluationScreen(
                      onBackHome: () {
                        Navigator.of(
                          evaluationContext,
                        ).popUntil((route) => route.isFirst);
                      },
                      onNormalize: () {
                        Navigator.of(evaluationContext).pushReplacement(
                          MaterialPageRoute(
                            builder: (_) => const NormalizeScreen(),
                          ),
                        );
                      },
                    );
                  },
                ),
              );
            },
          );
        },
      ),
    );
  }
}
