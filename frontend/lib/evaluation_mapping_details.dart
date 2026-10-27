import 'dart:math' as math;
import 'package:flutter/material.dart';
import 'evaluation_api.dart';

/// Searches the complete mapping result already held by the current run.
/// Filtering only changes the visible rows; the evaluation scores stay intact.
class EvaluationMappingDetails extends StatefulWidget {
  const EvaluationMappingDetails({super.key, required this.mappings});

  final List<EvaluationMapping> mappings;

  @override
  State<EvaluationMappingDetails> createState() =>
      _EvaluationMappingDetailsState();
}

enum _MappingFilter { all, correct, incorrect, reviewRequired }

class _EvaluationMappingDetailsState extends State<EvaluationMappingDetails> {
  static const _teal = Color(0xFF00858A),
      _ink = Color(0xFF142B3A),
      _muted = Color(0xFF617583),
      _border = Color(0xFFDCE7EB),
      _tint = Color(0xFFE8F5F3);

  final _searchController = TextEditingController();
  var _filter = _MappingFilter.all;
  var _rowState = PageStorageBucket();

  @override
  void didUpdateWidget(covariant EvaluationMappingDetails oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (!identical(oldWidget.mappings, widget.mappings)) {
      _searchController.clear();
      _filter = _MappingFilter.all;
      _rowState = PageStorageBucket();
    }
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  bool get _hasFilters =>
      _searchController.text.isNotEmpty || _filter != _MappingFilter.all;

  bool _matches(EvaluationMapping mapping, String query) {
    final matchesStatus = switch (_filter) {
      _MappingFilter.all => true,
      _MappingFilter.correct => mapping.correct,
      // The service counts unknown reference fields as incorrect. Their rows
      // keep the more precise 'Not in reference' label.
      _MappingFilter.incorrect => !mapping.correct,
      _MappingFilter.reviewRequired => mapping.needsReview,
    };
    return matchesStatus &&
        (query.isEmpty ||
            [
              mapping.source,
              mapping.target,
              ...?mapping.expected,
            ].any((field) => field.toLowerCase().contains(query)));
  }

  void _reset() => setState(() {
    _searchController.clear();
    _filter = _MappingFilter.all;
  });

  TextStyle _style(
    double size, {
    Color color = _ink,
    FontWeight weight = FontWeight.w400,
  }) => TextStyle(
    fontFamily: 'Inter',
    fontSize: size,
    color: color,
    fontWeight: weight,
    height: 1.4,
  );

  @override
  Widget build(BuildContext context) {
    final query = _searchController.text.trim().toLowerCase();
    // Preserve original indexes so expansion state stays with the same mapping
    // when the visible list changes or includes duplicate source names.
    final visibleIndexes = [
      for (var index = 0; index < widget.mappings.length; index++)
        if (_matches(widget.mappings[index], query)) index,
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('Mapping details', style: _style(17, weight: FontWeight.w600)),
        const SizedBox(height: 4),
        Text(
          'Search source, proposed or expected field names. Expand a row for its explanation.',
          style: _style(12, color: _muted),
        ),
        const SizedBox(height: 12),
        TextField(
          key: const ValueKey('evaluation-mapping-search'),
          controller: _searchController,
          onChanged: (_) => setState(() {}),
          style: _style(13),
          decoration: InputDecoration(
            labelText: 'Search mappings',
            hintText: 'For example, salary',
            prefixIcon: const Icon(Icons.search, color: _teal),
            suffixIcon: _searchController.text.isEmpty
                ? null
                : IconButton(
                    tooltip: 'Clear search',
                    onPressed: () => setState(_searchController.clear),
                    icon: const Icon(Icons.close),
                  ),
            filled: true,
            fillColor: Colors.white,
            border: OutlineInputBorder(borderRadius: BorderRadius.circular(10)),
            enabledBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(10),
              borderSide: const BorderSide(color: _border),
            ),
            focusedBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(10),
              borderSide: const BorderSide(color: _teal, width: 2),
            ),
          ),
        ),
        const SizedBox(height: 10),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            _filterChip(_MappingFilter.all, 'All', 'all'),
            _filterChip(_MappingFilter.correct, 'Correct', 'correct'),
            _filterChip(_MappingFilter.incorrect, 'Incorrect', 'incorrect'),
            _filterChip(
              _MappingFilter.reviewRequired,
              'Review required',
              'review-required',
            ),
          ],
        ),
        const SizedBox(height: 8),
        Wrap(
          spacing: 12,
          runSpacing: 4,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: [
            Semantics(
              liveRegion: true,
              child: Text(
                'Showing ${visibleIndexes.length} of ${widget.mappings.length} mappings',
                style: _style(12, color: _muted),
              ),
            ),
            if (_hasFilters)
              TextButton(
                onPressed: _reset,
                child: const Text('Clear search and filters'),
              ),
          ],
        ),
        Text(
          'Summary scores cover all mappings.',
          style: _style(11, color: _muted),
        ),
        const SizedBox(height: 10),
        Container(
          width: double.infinity,
          decoration: BoxDecoration(
            color: Colors.white,
            border: Border.all(color: _border),
            borderRadius: BorderRadius.circular(12),
          ),
          clipBehavior: Clip.antiAlias,
          child: visibleIndexes.isEmpty
              ? Padding(
                  padding: const EdgeInsets.all(20),
                  child: Text(
                    widget.mappings.isEmpty
                        ? 'No mappings were returned.'
                        : 'No mappings match your search and filter.',
                    style: _style(13, color: _muted),
                  ),
                )
              : SizedBox(
                  height: math.min(
                    340.0,
                    math.max(220.0, visibleIndexes.length * 84.0),
                  ),
                  child: PageStorage(
                    bucket: _rowState,
                    child: ListView.separated(
                      key: const ValueKey('evaluation-mapping-list'),
                      primary: false,
                      itemCount: visibleIndexes.length,
                      separatorBuilder: (_, _) =>
                          const Divider(height: 1, color: _border),
                      itemBuilder: (context, index) {
                        final originalIndex = visibleIndexes[index];
                        return _mapping(
                          widget.mappings[originalIndex],
                          originalIndex,
                        );
                      },
                    ),
                  ),
                ),
        ),
      ],
    );
  }

  Widget _filterChip(_MappingFilter value, String label, String key) =>
      ChoiceChip(
        key: ValueKey('evaluation-filter-$key'),
        label: Text(label),
        selected: _filter == value,
        selectedColor: _tint,
        backgroundColor: Colors.white,
        labelStyle: _style(
          12,
          color: _filter == value ? _teal : _muted,
          weight: _filter == value ? FontWeight.w600 : FontWeight.w400,
        ),
        side: BorderSide(color: _filter == value ? _teal : _border),
        onSelected: (_) => setState(() => _filter = value),
      );

  Widget _mapping(EvaluationMapping mapping, int originalIndex) {
    final label = mapping.expected == null
        ? 'Not in reference'
        : mapping.correct
        ? 'Correct'
        : 'Incorrect';
    final color = mapping.expected == null
        ? const Color(0xFF835500)
        : mapping.correct
        ? const Color(0xFF187252)
        : const Color(0xFFB42318);
    return ExpansionTile(
      key: PageStorageKey('mapping-$originalIndex'),
      tilePadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
      childrenPadding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
      title: Text(
        '${mapping.source} → ${mapping.target}',
        style: _style(13, weight: FontWeight.w600),
      ),
      subtitle: Padding(
        padding: const EdgeInsets.only(top: 4),
        child: Wrap(
          spacing: 12,
          runSpacing: 4,
          children: [
            Text(
              label,
              style: _style(12, color: color, weight: FontWeight.w600),
            ),
            Text(
              'AI confidence: ${_percent(mapping.confidence)}',
              style: _style(12, color: _muted),
            ),
            if (mapping.needsReview)
              Text(
                'Review required',
                style: _style(12, color: const Color(0xFF835500)),
              ),
          ],
        ),
      ),
      children: [
        Align(
          alignment: Alignment.centerLeft,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Expected: ${mapping.expected?.join(' or ') ?? 'No matching reference field'}',
                style: _style(13),
              ),
              if (mapping.reason != null &&
                  mapping.reason!.trim().isNotEmpty) ...[
                const SizedBox(height: 8),
                Text(
                  'Mapping explanation',
                  style: _style(12, color: _teal, weight: FontWeight.w600),
                ),
                const SizedBox(height: 4),
                Text(mapping.reason!, style: _style(13)),
              ],
              const SizedBox(height: 8),
              Text(
                'AI confidence is an estimate; correctness is checked against the reference.',
                style: _style(11, color: _muted),
              ),
            ],
          ),
        ),
      ],
    );
  }

  String _percent(double value) =>
      '${(value * 100).toStringAsFixed(value * 100 == (value * 100).roundToDouble() ? 0 : 1)}%';
}
