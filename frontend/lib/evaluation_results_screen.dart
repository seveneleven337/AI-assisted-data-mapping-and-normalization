import 'dart:math' as math;
import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'evaluation_api.dart';

class EvaluationResultsScreen extends StatelessWidget {
  const EvaluationResultsScreen({
    super.key,
    required this.fileName,
    this.result,
    this.isLoading = false,
    this.errorMessage,
    this.downloadError,
    this.isPreparingDownload = false,
    this.onRetry,
    this.onBackToReview,
    this.onDownload,
    this.onStartNewRun,
    this.onHome,
  });
  final String fileName;
  final EvaluationResult? result;
  final bool isLoading, isPreparingDownload;
  final String? errorMessage, downloadError;
  final VoidCallback? onRetry,
      onBackToReview,
      onDownload,
      onStartNewRun,
      onHome;
  static const teal = Color(0xFF00858A),
      ink = Color(0xFF142B3A),
      muted = Color(0xFF617583);
  static const border = Color(0xFFDCE7EB),
      tint = Color(0xFFE8F5F3),
      background = Color(0xFFEEF5F5);

  TextStyle _style(
    double size, {
    Color color = ink,
    FontWeight weight = FontWeight.w400,
  }) => TextStyle(
    fontFamily: 'Inter',
    fontSize: size,
    color: color,
    fontWeight: weight,
    height: 1.4,
  );

  @override
  Widget build(BuildContext context) => Scaffold(
    backgroundColor: Colors.white,
    body: SafeArea(
      child: LayoutBuilder(
        builder: (context, constraints) {
          final small = constraints.maxWidth < 760;
          return Column(
            children: [
              Padding(
                padding: EdgeInsets.symmetric(
                  horizontal: small ? 20 : 30,
                  vertical: 18,
                ),
                child: Row(
                  children: [
                    Image.asset(
                      'assets/brand/normalign.png',
                      width: 40,
                      height: 40,
                      semanticLabel: 'NormAlign logo',
                    ),
                    const SizedBox(width: 10),
                    Text(
                      'NormAlign',
                      style: _style(25, weight: FontWeight.w700),
                    ),
                    if (!small) ...[
                      const SizedBox(width: 20),
                      Container(width: 1, height: 24, color: border),
                      const SizedBox(width: 20),
                      Text(
                        'AI-assisted data normalization',
                        style: _style(12, color: muted),
                      ),
                    ],
                  ],
                ),
              ),
              if (small)
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 16),
                  child: Row(
                    children: [
                      Expanded(child: _navigation(false)),
                      const SizedBox(width: 8),
                      Expanded(child: _navigation(true)),
                    ],
                  ),
                ),
              Expanded(
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    if (!small)
                      Container(
                        width: 224,
                        padding: const EdgeInsets.fromLTRB(20, 32, 20, 24),
                        decoration: const BoxDecoration(
                          border: Border(right: BorderSide(color: border)),
                        ),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              'WORKSPACE',
                              style: _style(
                                11,
                                color: muted,
                                weight: FontWeight.w600,
                              ),
                            ),
                            const SizedBox(height: 24),
                            _navigation(false),
                            const SizedBox(height: 8),
                            _navigation(true),
                            const Spacer(),
                            const Divider(color: border),
                            Text(
                              'Reference: HR test dataset\nhr_001',
                              style: _style(12, color: muted),
                            ),
                          ],
                        ),
                      ),
                    Expanded(
                      child: ColoredBox(
                        color: background,
                        child: Column(
                          children: [
                            Expanded(
                              child: SingleChildScrollView(
                                padding: EdgeInsets.all(small ? 16 : 24),
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    _progress(),
                                    const SizedBox(height: 16),
                                    Wrap(
                                      alignment: WrapAlignment.spaceBetween,
                                      crossAxisAlignment:
                                          WrapCrossAlignment.center,
                                      spacing: 16,
                                      runSpacing: 4,
                                      children: [
                                        Text(
                                          'Evaluation results',
                                          style: _style(
                                            small ? 24 : 28,
                                            weight: FontWeight.w700,
                                          ),
                                        ),
                                        TextButton(
                                          onPressed: onStartNewRun,
                                          child: const Text('Start a new run'),
                                        ),
                                      ],
                                    ),
                                    const SizedBox(height: 6),
                                    Text(
                                      fileName,
                                      style: _style(13, color: muted),
                                    ),
                                    const SizedBox(height: 12),
                                    _notice(
                                      'Compared with the built-in HR reference (hr_001). These scores assess column mappings, not individual CSV values.',
                                    ),
                                    const SizedBox(height: 16),
                                    if (isLoading)
                                      _stateCard(context, loading: true)
                                    else if (errorMessage != null)
                                      _stateCard(context, loading: false)
                                    else if (result != null)
                                      ..._results(context, result!)
                                    else
                                      _notice(
                                        'No evaluation result is available yet.',
                                      ),
                                    if (downloadError != null) ...[
                                      const SizedBox(height: 12),
                                      _notice(downloadError!, warning: true),
                                    ],
                                  ],
                                ),
                              ),
                            ),
                            Container(
                              width: double.infinity,
                              padding: EdgeInsets.fromLTRB(
                                small ? 16 : 24,
                                12,
                                small ? 16 : 24,
                                16,
                              ),
                              decoration: const BoxDecoration(
                                color: background,
                                border: Border(top: BorderSide(color: border)),
                              ),
                              child: Wrap(
                                spacing: 12,
                                runSpacing: 8,
                                alignment: WrapAlignment.end,
                                children: [
                                  OutlinedButton(
                                    onPressed: onBackToReview,
                                    child: const Text('Back to review'),
                                  ),
                                  FilledButton.icon(
                                    onPressed: onDownload,
                                    icon: isPreparingDownload
                                        ? const SizedBox(
                                            width: 16,
                                            height: 16,
                                            child: CircularProgressIndicator(
                                              strokeWidth: 2,
                                            ),
                                          )
                                        : const Icon(
                                            Icons.arrow_forward,
                                            size: 18,
                                          ),
                                    label: Text(
                                      isPreparingDownload
                                          ? 'Preparing download…'
                                          : 'Continue to download',
                                    ),
                                    style: FilledButton.styleFrom(
                                      backgroundColor: teal,
                                      foregroundColor: Colors.white,
                                      minimumSize: const Size(0, 44),
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ],
                        ),
                      ),
                    ),
                  ],
                ),
              ),
              Padding(
                padding: const EdgeInsets.symmetric(
                  horizontal: 20,
                  vertical: 10,
                ),
                child: Row(
                  children: [
                    Expanded(
                      child: Text(
                        'Your original file stays unchanged.',
                        style: _style(11, color: muted),
                      ),
                    ),
                    TextButton(
                      onPressed: onHome,
                      child: const Text('Back to home'),
                    ),
                  ],
                ),
              ),
            ],
          );
        },
      ),
    ),
  );

  Widget _navigation(bool evaluation) => TextButton(
    onPressed: evaluation ? () {} : onStartNewRun,
    style: TextButton.styleFrom(
      backgroundColor: evaluation ? tint : Colors.transparent,
      minimumSize: const Size(0, 48),
      padding: const EdgeInsets.all(12),
      alignment: Alignment.centerLeft,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
    ),
    child: Row(
      children: [
        SvgPicture.asset(
          'assets/icons/${evaluation ? 'list_checks' : 'file_up_sidebar'}.svg',
          width: 20,
          height: 20,
        ),
        const SizedBox(width: 10),
        Expanded(
          child: Text(
            evaluation ? 'Evaluate results' : 'Normalize data',
            style: _style(
              13,
              color: evaluation ? teal : muted,
              weight: FontWeight.w600,
            ),
          ),
        ),
      ],
    ),
  );

  Widget _progress() => Semantics(
    label:
        'Step 3 of 4: Review. Optional evaluation of this normalization result.',
    child: ExcludeSemantics(
      child: Wrap(
        spacing: 20,
        runSpacing: 10,
        children: [
          for (var i = 0; i < 4; i++)
            Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                CircleAvatar(
                  radius: 12,
                  backgroundColor: i == 2 ? teal : tint,
                  child: i < 2
                      ? const Icon(Icons.check, size: 15, color: teal)
                      : Text(
                          '${i + 1}',
                          style: _style(
                            11,
                            color: i == 2 ? Colors.white : muted,
                            weight: FontWeight.w700,
                          ),
                        ),
                ),
                const SizedBox(width: 8),
                Text(
                  ['Upload', 'Processing', 'Review', 'Download'][i],
                  style: _style(
                    12,
                    color: i == 2 ? teal : muted,
                    weight: i == 2 ? FontWeight.w600 : FontWeight.w400,
                  ),
                ),
              ],
            ),
        ],
      ),
    ),
  );

  Widget _notice(String message, {bool warning = false}) => Container(
    width: double.infinity,
    padding: const EdgeInsets.all(12),
    decoration: BoxDecoration(
      color: warning ? const Color(0xFFFFF5DD) : tint,
      borderRadius: BorderRadius.circular(8),
    ),
    child: Text(
      message,
      style: _style(
        12,
        color: warning ? const Color(0xFF835500) : const Color(0xFF00666D),
      ),
    ),
  );

  Widget _stateCard(BuildContext context, {required bool loading}) => Container(
    width: double.infinity,
    padding: const EdgeInsets.all(28),
    decoration: _card(),
    child: Column(
      children: [
        if (loading)
          const CircularProgressIndicator(color: teal)
        else
          const Icon(Icons.error_outline, color: Color(0xFFB42318), size: 30),
        const SizedBox(height: 16),
        Text(
          loading ? 'Evaluating your mappings…' : 'Evaluation could not finish',
          style: _style(18, weight: FontWeight.w600),
        ),
        const SizedBox(height: 8),
        Text(
          loading
              ? 'Comparing the analysis result with the saved HR reference.'
              : errorMessage!,
          textAlign: TextAlign.center,
          style: _style(13, color: muted),
        ),
        if (!loading) ...[
          const SizedBox(height: 12),
          FilledButton(onPressed: onRetry, child: const Text('Try again')),
        ],
      ],
    ),
  );

  List<Widget> _results(BuildContext context, EvaluationResult data) => [
    Text('Model: ${data.model}', style: _style(11, color: muted)),
    const SizedBox(height: 10),
    LayoutBuilder(
      builder: (context, constraints) {
        final count = constraints.maxWidth >= 800
            ? 4
            : constraints.maxWidth >= 330
            ? 2
            : 1;
        final width = (constraints.maxWidth - (count - 1) * 12) / count;
        final cards = <(String, double?, String)>[
          (
            'Mapping accuracy',
            data.metrics.mappingAccuracy,
            'Correct mappings among the returned mappings.',
          ),
          (
            'Coverage',
            data.metrics.coverage,
            'HR reference fields represented in the mappings.',
          ),
          (
            'High-confidence accuracy',
            data.metrics.highConfidenceAccuracy,
            'Correct mappings among those with AI confidence of at least 95%.',
          ),
          (
            'Human review rate',
            data.metrics.humanReviewRate,
            'Mappings with AI confidence below 95%. This does not indicate correctness.',
          ),
        ];
        return Wrap(
          spacing: 12,
          runSpacing: 12,
          children: cards
              .map(
                (card) => SizedBox(
                  width: width,
                  height: 112,
                  child: Tooltip(
                    message: card.$3,
                    child: Container(
                      padding: const EdgeInsets.all(14),
                      decoration: _card(),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Expanded(
                            child: Text(
                              card.$1,
                              style: _style(
                                12,
                                color: muted,
                                weight: FontWeight.w600,
                              ),
                            ),
                          ),
                          Text(
                            card.$2 == null
                                ? 'Unavailable'
                                : _percent(card.$2!),
                            style: _style(
                              card.$2 == null ? 19 : 28,
                              color: teal,
                              weight: FontWeight.w700,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              )
              .toList(),
        );
      },
    ),
    if (data.mappings.any((mapping) => mapping.expected == null)) ...[
      const SizedBox(height: 12),
      _notice(
        'Some source fields are not in the HR reference. The service counts these as incorrect. These scores are not a general accuracy measure for a different dataset.',
        warning: true,
      ),
    ],
    const SizedBox(height: 18),
    Text('Mapping details', style: _style(17, weight: FontWeight.w600)),
    const SizedBox(height: 4),
    Text(
      'Expected lists the accepted field names. Expand a row for its explanation.',
      style: _style(12, color: muted),
    ),
    const SizedBox(height: 10),
    Container(
      decoration: _card(),
      clipBehavior: Clip.antiAlias,
      child: data.mappings.isEmpty
          ? Padding(
              padding: const EdgeInsets.all(20),
              child: Text(
                'No mappings were returned.',
                style: _style(13, color: muted),
              ),
            )
          : SizedBox(
              height: math.min(
                340.0,
                math.max(220.0, data.mappings.length * 84.0),
              ),
              child: ListView.separated(
                itemCount: data.mappings.length,
                separatorBuilder: (_, _) =>
                    const Divider(height: 1, color: border),
                itemBuilder: (context, index) =>
                    _mapping(context, data.mappings[index], index),
              ),
            ),
    ),
    if (data.unmappedSources.isNotEmpty) ...[
      const SizedBox(height: 12),
      _notice(
        'Missing reference fields: ${data.unmappedSources.join(', ')}',
        warning: true,
      ),
    ],
  ];

  Widget _mapping(BuildContext context, EvaluationMapping mapping, int index) {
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
      key: PageStorageKey('mapping-$index'),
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
              style: _style(12, color: muted),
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
                  style: _style(12, color: teal, weight: FontWeight.w600),
                ),
                const SizedBox(height: 4),
                Text(mapping.reason!, style: _style(13)),
              ],
              const SizedBox(height: 8),
              Text(
                'AI confidence is an estimate; correctness is checked against the reference.',
                style: _style(11, color: muted),
              ),
            ],
          ),
        ),
      ],
    );
  }

  BoxDecoration _card() => BoxDecoration(
    color: Colors.white,
    border: Border.all(color: border),
    borderRadius: BorderRadius.circular(12),
  );
  String _percent(double value) =>
      '${(value * 100).toStringAsFixed(value * 100 == (value * 100).roundToDouble() ? 0 : 1)}%';
}
