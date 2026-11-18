import 'package:flutter/material.dart';

/// Performance metadata from the same /analyze response as the review results.
class NormalizationRunMetrics extends StatelessWidget {
  const NormalizationRunMetrics({
    super.key,
    required this.data,
    this.initiallyExpanded = false,
  });
  final bool initiallyExpanded;
  final Map<String, dynamic> data;
  static const teal = Color(0xFF00858A),
      ink = Color(0xFF142B3A),
      muted = Color(0xFF617583);
  num? _number(dynamic value) =>
      value is num && value.isFinite && value >= 0 ? value : null;
  String _duration(dynamic value) {
    final n = _number(value);
    if (n == null) return 'Unavailable';
    if (n == 0) return '0 ms';
    if (n < 1) return '<1 ms';
    return n < 1000
        ? '${n.toStringAsFixed(n == n.roundToDouble() ? 0 : 1)} ms'
        : '${((n / 10).round() / 100).toStringAsFixed(2)} s';
  }

  String _tokens(dynamic value) {
    final n = _number(value);
    return n == null
        ? 'Unavailable'
        : n
              .toStringAsFixed(0)
              .replaceAllMapped(
                RegExp(r'(\d)(?=(\d{3})+$)'),
                (m) => '${m[1]},',
              );
  }

  TextStyle _style(double size, {Color color = ink, bool bold = false}) =>
      TextStyle(
        fontFamily: 'Inter',
        fontSize: size,
        color: color,
        fontWeight: bold ? FontWeight.w600 : FontWeight.w400,
      );
  @override
  Widget build(BuildContext context) {
    final time = data['time'] is Map ? data['time'] as Map : const {};
    final tokens = data['tokens'] is Map ? data['tokens'] as Map : const {};
    final stages = [
      _number(time['preprocessing_ms']),
      _number(time['gemini_ms']),
      _number(time['postprocessing_ms']),
    ];
    final total = stages.every((n) => n != null)
        ? stages.fold<num>(0, (sum, n) => sum + n!)
        : null;
    return Container(
      margin: const EdgeInsets.only(bottom: 16),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        border: Border.all(color: const Color(0xFFDCE7EB)),
        borderRadius: BorderRadius.circular(12),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            'Processing time and token usage',
            style: _style(14, bold: true),
          ),
          const SizedBox(height: 14),
          Wrap(
            spacing: 32,
            runSpacing: 14,
            children: [
              _metric('Total normalization', _duration(total), large: true),
              _metric('Total tokens', _tokens(tokens['total']), large: true),
            ],
          ),
          ExpansionTile(
            initiallyExpanded: initiallyExpanded,
            tilePadding: EdgeInsets.zero,
            shape: const Border(),
            collapsedShape: const Border(),
            iconColor: teal,
            collapsedIconColor: teal,
            title: Text(
              'View breakdown',
              style: _style(12, color: teal, bold: true),
            ),
            children: [
              Align(
                alignment: Alignment.centerLeft,
                child: Wrap(
                  spacing: 24,
                  runSpacing: 16,
                  children: [
                    _metric('Preprocessing', _duration(stages[0])),
                    _metric('AI processing', _duration(stages[1])),
                    _metric('Post-processing', _duration(stages[2])),
                    _metric('Prompt tokens', _tokens(tokens['prompt'])),
                    _metric('Response tokens', _tokens(tokens['response'])),
                    _metric('Thinking tokens', _tokens(tokens['thinking'])),
                  ],
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _metric(String label, String value, {bool large = false}) => SizedBox(
    width: large ? 200 : 160,
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: _style(12, color: muted)),
        const SizedBox(height: 6),
        Text(value, style: _style(large ? 24 : 17, color: teal, bold: true)),
      ],
    ),
  );
}
