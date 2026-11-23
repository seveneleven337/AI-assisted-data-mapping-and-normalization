import 'package:flutter/material.dart';
import 'evaluation_api.dart';

const _teal = Color(0xFF00858A),
    _ink = Color(0xFF142B3A),
    _muted = Color(0xFF617583),
    _border = Color(0xFFDCE7EB),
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
List _list(dynamic value) => value is List ? value : const [];
String _label(dynamic value) =>
    value == null ? 'Unavailable' : value.toString().replaceAll('_', ' ');
String _percent(dynamic value) {
  final n = _number(value);
  return n == null || n > 1
      ? 'Unavailable'
      : '${(n * 100).toStringAsFixed(1)}%';
}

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

class EvaluationValueQuality extends StatelessWidget {
  const EvaluationValueQuality({super.key, required this.data});
  final EvaluationResult data;
  @override
  Widget build(BuildContext context) {
    final values = data.valueMetrics;
    return _panel(
      'Value quality',
      Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (values.isEmpty)
            Text(
              'Value checks are unavailable. They require normalized rows and format rules in the ground truth.',
              style: _text(12, color: _muted),
            )
          else ...[
            Wrap(
              spacing: 20,
              runSpacing: 14,
              children: [
                for (final item in <(String, String)>[
                  (
                    'Mean column conformance',
                    _percent(values['mean_column_conformance']),
                  ),
                  (
                    'Weakest column',
                    _percent(values['weakest_column_conformance']),
                  ),
                  (
                    'Fully conformant rows',
                    _percent(values['fully_conformant_rows']),
                  ),
                  (
                    'Rows evaluated / expected',
                    '${_count(values['rows_evaluated'])} / ${_count(values['rows_expected'])}',
                  ),
                  ('Columns evaluated', _count(values['columns_evaluated'])),
                ])
                  SizedBox(
                    width: 185,
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(item.$1, style: _text(11, color: _muted)),
                        const SizedBox(height: 5),
                        Text(
                          item.$2,
                          style: _text(21, color: _teal, bold: true),
                        ),
                      ],
                    ),
                  ),
              ],
            ),
            const SizedBox(height: 16),
            Text(
              'These checks assess formatting rules, not whether each value is factually correct.',
              style: _text(11, color: _muted),
            ),
            const SizedBox(height: 12),
            SingleChildScrollView(
              scrollDirection: Axis.horizontal,
              child: DataTable(
                headingRowColor: const WidgetStatePropertyAll(_tint),
                headingTextStyle: _text(12, bold: true),
                dataTextStyle: _text(12),
                columns: const [
                  DataColumn(label: Text('Source / target')),
                  DataColumn(label: Text('Format rule')),
                  DataColumn(label: Text('Conformance')),
                  DataColumn(label: Text('Conforming / checked')),
                  DataColumn(label: Text('Status')),
                ],
                rows: [
                  for (final raw in _list(values['per_column']))
                    DataRow(
                      cells: [
                        DataCell(
                          Text(
                            '${_map(raw)['source']} → ${_map(raw)['target'] ?? '—'}',
                          ),
                        ),
                        DataCell(Text(_label(_map(raw)['format']))),
                        DataCell(Text(_percent(_map(raw)['conformance']))),
                        DataCell(
                          Text(
                            '${_count(_map(raw)['conforming'])} / ${_count(_map(raw)['total'])}',
                          ),
                        ),
                        DataCell(Text(_label(_map(raw)['status']))),
                      ],
                    ),
                ],
              ),
            ),
            for (final raw in _list(values['per_column']))
              if (_list(_map(raw)['examples']).isNotEmpty)
                _FailedValues(column: _map(raw)),
            for (final note in _list(values['notes']))
              Padding(
                padding: const EdgeInsets.only(top: 8),
                child: Text(
                  _label(_map(note)['message']),
                  style: _text(12, color: _muted),
                ),
              ),
            if (_list(values['columns_unprofiled']).isNotEmpty)
              Text(
                'Without format rules: ${_list(values['columns_unprofiled']).join(', ')}',
                style: _text(12, color: _muted),
              ),
            if (_list(values['extra_columns']).isNotEmpty)
              Text(
                'Extra normalized columns: ${_list(values['extra_columns']).join(', ')}',
                style: _text(12, color: _muted),
              ),
          ],
        ],
      ),
      subtitle: 'Separate from column-mapping accuracy',
    );
  }
}

String _failureReason(dynamic error) => switch (error) {
  'empty' => 'Empty value',
  'whitespace' => 'Extra whitespace',
  'placeholder' => 'Placeholder value',
  'not_integer' => 'Expected an integer',
  'wrong_date_format' => 'Date format does not match',
  'invalid_date' => 'Invalid date',
  'casing' => 'Capitalization does not match',
  'not_in_set' => 'Value is not in the allowed list',
  _ => _label(error),
};

class _FailedValues extends StatelessWidget {
  const _FailedValues({required this.column});
  final Map column;

  @override
  Widget build(BuildContext context) {
    final examples = _list(column['examples']).take(5).toList();
    return Padding(
      padding: const EdgeInsets.only(top: 12),
      child: DecoratedBox(
        decoration: BoxDecoration(
          border: Border.all(color: _border),
          borderRadius: BorderRadius.circular(12),
        ),
        child: ExpansionTile(
          title: Text('View failed values', style: _text(12, bold: true)),
          subtitle: Text(
            '${column['source']} → ${column['target'] ?? '—'}',
            style: _text(11, color: _muted),
          ),
          childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
          expandedCrossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              'Showing ${examples.length} example${examples.length == 1 ? '' : 's'} (up to 5 per column). Row numbers start at 1 and exclude the header.',
              style: _text(11, color: _muted),
            ),
            const SizedBox(height: 8),
            Text(
              'Expected format: ${_label(column['format'])}',
              style: _text(11),
            ),
            for (final raw in examples)
              Container(
                margin: const EdgeInsets.only(top: 10),
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: _tint,
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Row ${_count(_map(raw)['row'])}',
                      style: _text(12, bold: true),
                    ),
                    const SizedBox(height: 4),
                    SelectableText(
                      _map(raw)['value'] == null || _map(raw)['value'] == ''
                          ? '(empty value)'
                          : '“${_map(raw)['value']}”',
                      style: _text(12),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      _failureReason(_map(raw)['error']),
                      style: _text(11, color: _muted),
                    ),
                  ],
                ),
              ),
          ],
        ),
      ),
    );
  }
}
