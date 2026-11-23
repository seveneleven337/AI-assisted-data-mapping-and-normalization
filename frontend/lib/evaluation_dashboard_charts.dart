import 'dart:math' as math;
import 'package:flutter/material.dart';
import 'evaluation_api.dart';

const _teal = Color(0xFF00858A),
    _ink = Color(0xFF142B3A),
    _muted = Color(0xFF617583),
    _border = Color(0xFFDCE7EB),
    _coral = Color(0xFFCC624F),
    _tint = Color(0xFFE8F5F3);
TextStyle _text(double size, {Color color = _ink, bool bold = false}) =>
    TextStyle(
      fontFamily: 'Inter',
      fontSize: size,
      color: color,
      fontWeight: bold ? FontWeight.w600 : FontWeight.w400,
      height: 1.4,
    );
num? _number(dynamic value) =>
    value is num && value.isFinite && value >= 0 ? value : null;
Map _map(dynamic value) => value is Map ? value : const {};
String _count(dynamic value) {
  final n = _number(value);
  return n == null
      ? 'Unavailable'
      : n
            .toStringAsFixed(n == n.roundToDouble() ? 0 : 1)
            .replaceAllMapped(
              RegExp(r'(\d)(?=(\d{3})+(?!\d))'),
              (m) => '${m[1]},',
            );
}

String _duration(dynamic value) {
  final n = _number(value);
  if (n == null) return 'Unavailable';
  if (n == 0) return '0 ms';
  if (n < 1) return '<1 ms';
  if (n < 1000) {
    return '${n.toStringAsFixed(n == n.roundToDouble() ? 0 : 1)} ms';
  }
  return '${((n / 10).round() / 100).toStringAsFixed(2)} s';
}

Widget _panel(String title, Widget child, {String? subtitle}) => Container(
  padding: const EdgeInsets.all(18),
  decoration: BoxDecoration(
    color: Colors.white,
    border: Border.all(color: _border),
    borderRadius: BorderRadius.circular(12),
  ),
  child: Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    mainAxisSize: MainAxisSize.min,
    children: [
      Text(title, style: _text(14, bold: true)),
      if (subtitle != null) ...[
        const SizedBox(height: 4),
        Text(subtitle, style: _text(11, color: _muted)),
      ],
      const SizedBox(height: 18),
      child,
    ],
  ),
);
Widget _stat(String label, String value) => Padding(
  padding: const EdgeInsets.symmetric(vertical: 7),
  child: Row(
    children: [
      Expanded(
        child: Text(label, style: _text(12, color: _muted)),
      ),
      const SizedBox(width: 12),
      Flexible(
        child: Text(
          value,
          textAlign: TextAlign.right,
          style: _text(13, bold: true),
        ),
      ),
    ],
  ),
);

/// Charts describe one evaluation run. Missing values are never shown as zero.
class EvaluationDashboardCharts extends StatelessWidget {
  const EvaluationDashboardCharts({super.key, required this.data});
  final EvaluationResult data;
  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, constraints) {
      final large = constraints.maxWidth >= 920;
      final paired = constraints.maxWidth >= 620;
      final timing = _timing();
      final outcomes = _outcomes();
      final usage = _usage();
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (paired)
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(flex: 5, child: timing),
                const SizedBox(width: 14),
                Expanded(flex: 4, child: outcomes),
                if (large) ...[
                  const SizedBox(width: 14),
                  Expanded(flex: 4, child: usage),
                ],
              ],
            )
          else ...[
            timing,
            const SizedBox(height: 14),
            outcomes,
          ],
          if (!large) ...[const SizedBox(height: 14), usage],
        ],
      );
    },
  );

  Widget _timing() {
    final stages = <(String, num?, Color)>[
      (
        'Preprocessing',
        _number(data.processing['preprocessing_ms']),
        const Color(0xFF75BFB5),
      ),
      ('AI processing', _number(data.processing['ai_ms']), _teal),
      (
        'Post-processing',
        _number(data.processing['postprocessing_ms']),
        const Color(0xFF7196B5),
      ),
    ];
    final maximum = stages.fold<num>(0, (v, s) => math.max(v, s.$2 ?? 0));
    return _panel(
      'Processing time',
      Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            _duration(data.processing['total_ms']),
            style: _text(27, color: _teal, bold: true),
          ),
          Text('Total normalization', style: _text(11, color: _muted)),
          const SizedBox(height: 16),
          for (final stage in stages)
            Padding(
              padding: const EdgeInsets.only(bottom: 14),
              child: Column(
                children: [
                  Row(
                    children: [
                      Expanded(child: Text(stage.$1, style: _text(12))),
                      Text(_duration(stage.$2), style: _text(12, bold: true)),
                    ],
                  ),
                  const SizedBox(height: 6),
                  if (stage.$2 != null)
                    Semantics(
                      label: '${stage.$1}: ${_duration(stage.$2)}',
                      child: ClipRRect(
                        borderRadius: BorderRadius.circular(4),
                        child: LinearProgressIndicator(
                          value: maximum == 0 ? 0 : stage.$2! / maximum,
                          minHeight: 9,
                          color: stage.$3,
                          backgroundColor: const Color(0xFFF0F5F6),
                        ),
                      ),
                    ),
                ],
              ),
            ),
          Text(
            'Bars use the same time scale.',
            style: _text(10, color: _muted),
          ),
        ],
      ),
    );
  }

  Widget _outcomes() {
    final correct = data.mappings.where((m) => m.correct).length;
    final total = data.mappings.length;
    final incorrect = total - correct;
    return _panel(
      'Mapping breakdown',
      Column(
        children: [
          Semantics(
            label:
                '$correct correct and $incorrect incorrect mappings out of $total',
            child: SizedBox(
              height: 150,
              width: 150,
              child: Stack(
                alignment: Alignment.center,
                children: [
                  Positioned.fill(
                    child: CustomPaint(painter: _DonutPainter(correct, total)),
                  ),
                  Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text('$total', style: _text(30, bold: true)),
                      Text('mappings', style: _text(11, color: _muted)),
                    ],
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 14),
          _legend('Correct', correct, _teal),
          _legend('Incorrect', incorrect, _coral),
          const Divider(color: _border),
          Text(
            total == 0
                ? 'No mappings returned.'
                : '${data.mappings.where((m) => m.needsReview).length} flagged for review; these may be correct or incorrect.',
            style: _text(11, color: _muted),
          ),
        ],
      ),
    );
  }

  Widget _legend(String title, int count, Color color) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 4),
    child: Row(
      children: [
        Container(
          width: 8,
          height: 8,
          decoration: BoxDecoration(color: color, shape: BoxShape.circle),
        ),
        const SizedBox(width: 7),
        Expanded(child: Text(title, style: _text(12))),
        Text('$count', style: _text(12, bold: true)),
      ],
    ),
  );
  Widget _usage() {
    final tokens = _map(data.processing['tokens']);
    return _panel(
      'Run summary',
      Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Container(
            padding: const EdgeInsets.all(12),
            decoration: BoxDecoration(
              color: _tint,
              borderRadius: BorderRadius.circular(8),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('Total tokens', style: _text(11, color: _muted)),
                Text(
                  _count(tokens['total']),
                  style: _text(25, color: _teal, bold: true),
                ),
              ],
            ),
          ),
          _stat(
            'Prompt / response',
            '${_count(tokens['prompt'])} / ${_count(tokens['response'])}',
          ),
          _stat('Thinking tokens', _count(tokens['thinking'])),
          const Divider(color: _border),
          _stat('Input rows', _count(data.processing['rows'])),
          _stat('Evaluation time', _duration(data.evaluationMs)),
          _stat(
            'Domain knowledge',
            data.domainKnowledgeUsed == null
                ? 'Unavailable'
                : data.domainKnowledgeUsed!
                ? 'Used'
                : 'Not used',
          ),
        ],
      ),
    );
  }
}

class _DonutPainter extends CustomPainter {
  const _DonutPainter(this.correct, this.total);
  final int correct, total;
  @override
  void paint(Canvas canvas, Size size) {
    final rect = Rect.fromCircle(
      center: size.center(Offset.zero),
      radius: size.shortestSide / 2 - 13,
    );
    final paint = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = 22
      ..color = _border;
    canvas.drawArc(rect, 0, math.pi * 2, false, paint);
    if (total == 0) return;
    paint.color = _coral;
    canvas.drawArc(rect, 0, math.pi * 2, false, paint);
    paint.color = _teal;
    canvas.drawArc(
      rect,
      -math.pi / 2,
      math.pi * 2 * correct / total,
      false,
      paint,
    );
  }

  @override
  bool shouldRepaint(_DonutPainter oldDelegate) =>
      correct != oldDelegate.correct || total != oldDelegate.total;
}
