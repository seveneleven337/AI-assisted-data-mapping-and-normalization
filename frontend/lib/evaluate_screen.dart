import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:file_selector/file_selector.dart';

enum EvaluationFileSlot { normalized, groundTruth }

class EvaluationScreen extends StatefulWidget {
  const EvaluationScreen({
    super.key,
    this.pickFile,
    this.onRunEvaluation,
    this.onNormalize,
    this.onBackHome,
  });

  final Future<XFile?> Function(EvaluationFileSlot slot)? pickFile;
  final void Function(XFile normalizedFile, XFile groundTruthFile)?
  onRunEvaluation;
  final VoidCallback? onNormalize;
  final VoidCallback? onBackHome;

  @override
  State<EvaluationScreen> createState() => _EvaluationScreenState();
}

class _EvaluationScreenState extends State<EvaluationScreen> {
  static const maxFileBytes = 50000000;
  static const teal = Color(0xFF00858A);
  static const darkTeal = Color(0xFF00666D);
  static const textColor = Color(0xFF142B3A);
  static const mutedColor = Color(0xFF617583);
  static const borderColor = Color(0xFFDCE7EB);
  static const tintColor = Color(0xFFE8F5F3);
  static const backgroundColor = Color(0xFFEEF5F5);
  static const errorColor = Color(0xFFB42318);

  final _files = <EvaluationFileSlot, XFile>{};
  final _sizes = <EvaluationFileSlot, int>{};
  final _errors = <EvaluationFileSlot, String>{};
  EvaluationFileSlot? _choosing;
  bool _leaving = false;
  bool _allowLeave = false;

  bool get _locked => _choosing != null || _leaving;
  bool get _ready => _files.length == 2;
  bool get _canRun => _ready && !_locked && widget.onRunEvaluation != null;

  Future<void> _choose(EvaluationFileSlot slot) async {
    if (_locked) return;
    setState(() {
      _choosing = slot;
      _errors.remove(slot);
    });
    try {
      final file =
          await (widget.pickFile?.call(slot) ??
              openFile(
                acceptedTypeGroups: const [
                  XTypeGroup(
                    label: 'CSV files',
                    extensions: ['csv'],
                    uniformTypeIdentifiers: [
                      'public.comma-separated-values-text',
                    ],
                  ),
                ],
              ));
      if (!mounted || file == null) return;
      String? error;
      int? bytes;
      if (!file.name.toLowerCase().endsWith('.csv')) {
        error = 'Choose a file with a .csv extension.';
      } else {
        bytes = await file.length();
        if (bytes <= 0) {
          error = 'This file is empty. Choose a CSV with data.';
        } else if (bytes > maxFileBytes) {
          error = 'This file exceeds 50 MB. Choose a smaller file.';
        } else {
          final sampleSize = bytes < 1024 ? bytes : 1024;
          var read = 0;
          await for (final chunk in file.openRead(0, sampleSize)) {
            read += chunk.length;
          }
          if (read != sampleSize) error = 'This file could not be read.';
        }
      }
      if (!mounted) return;
      setState(() {
        if (error != null) {
          _errors[slot] = error;
        } else {
          // Keep the previous selection unless the new file passes these checks.
          // Full CSV parsing and comparison belong to the backend.
          _files[slot] = file;
          _sizes[slot] = bytes!;
        }
      });
    } catch (_) {
      if (mounted) {
        setState(() {
          _errors[slot] = 'This file could not be opened. Please try again.';
        });
      }
    } finally {
      if (mounted) setState(() => _choosing = null);
    }
  }

  void _remove(EvaluationFileSlot slot) {
    if (_locked) return;
    setState(() {
      _files.remove(slot);
      _sizes.remove(slot);
      _errors.remove(slot);
    });
  }

  Future<void> _leave(
    VoidCallback action, {
    String title = 'Leave evaluation?',
    String confirmLabel = 'Leave',
  }) async {
    if (_locked) return;
    _leaving = true;
    try {
      if (_files.isNotEmpty) {
        final confirmed = await showDialog<bool>(
          context: context,
          builder: (dialogContext) => AlertDialog(
            title: Text(title),
            content: const Text(
              'Your file selections will be cleared. '
              'Your original files will not be changed.',
            ),
            actions: [
              TextButton(
                onPressed: () => Navigator.pop(dialogContext, false),
                child: const Text('Cancel'),
              ),
              FilledButton(
                onPressed: () => Navigator.pop(dialogContext, true),
                child: Text(confirmLabel),
              ),
            ],
          ),
        );
        if (confirmed != true || !mounted) return;
      }
      if (!mounted) return;
      setState(() => _allowLeave = true);
      // Let PopScope observe the confirmed navigation before popping the route.
      await WidgetsBinding.instance.endOfFrame;
      if (mounted) action();
    } finally {
      if (mounted) {
        setState(() {
          _leaving = false;
          _allowLeave = false;
        });
      }
    }
  }

  String _sizeText(int bytes) => bytes >= 1000000
      ? '${(bytes / 1000000).toStringAsFixed(2)} MB'
      : bytes >= 1000
      ? '${(bytes / 1000).toStringAsFixed(1)} KB'
      : '$bytes bytes';

  @override
  Widget build(BuildContext context) => PopScope<void>(
    canPop: _allowLeave || (_files.isEmpty && _choosing == null && !_leaving),
    onPopInvokedWithResult: (didPop, result) {
      if (!didPop) _leave(() => Navigator.of(context).pop());
    },
    child: Scaffold(
      backgroundColor: Colors.white,
      body: SafeArea(
        child: LayoutBuilder(
          builder: (context, constraints) {
            final small = constraints.maxWidth < 760;
            return Column(
              children: [
                _buildHeader(small),
                if (small)
                  Padding(
                    padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
                    child: Row(
                      children: [
                        Expanded(child: _normalizeNavigation()),
                        const SizedBox(width: 8),
                        Expanded(child: _evaluationNavigation()),
                      ],
                    ),
                  ),
                Expanded(
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      if (!small) _buildSidebar(),
                      Expanded(child: _buildContent(small)),
                    ],
                  ),
                ),
                _buildFooter(),
              ],
            );
          },
        ),
      ),
    ),
  );

  Widget _buildContent(bool small) => LayoutBuilder(
    builder: (context, constraints) {
      final compact = constraints.maxHeight < 700;
      final scaled = MediaQuery.textScalerOf(context).scale(14) > 17;
      return ColoredBox(
        color: backgroundColor,
        child: SingleChildScrollView(
          padding: EdgeInsets.symmetric(
            horizontal: small ? 16 : 24,
            vertical: compact ? 8 : 24,
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              _buildProgress(),
              SizedBox(height: compact ? 6 : 16),
              LayoutBuilder(
                builder: (context, titleConstraints) {
                  final heading = Text(
                    'Evaluate a file',
                    style: _textStyle(small ? 26 : 28, weight: FontWeight.w700),
                  );
                  if (_files.isEmpty) return heading;
                  final reset = TextButton(
                    onPressed: _locked
                        ? null
                        : () => _leave(
                            () {
                              setState(() {
                                _files.clear();
                                _sizes.clear();
                                _errors.clear();
                              });
                            },
                            title: 'Start a new run?',
                            confirmLabel: 'Start a new run',
                          ),
                    style: TextButton.styleFrom(
                      foregroundColor: darkTeal,
                      textStyle: _textStyle(12, weight: FontWeight.w600),
                    ),
                    child: const Text('Start a new run'),
                  );
                  if (titleConstraints.maxWidth < 680 || scaled) {
                    return Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        heading,
                        Align(alignment: Alignment.centerRight, child: reset),
                      ],
                    );
                  }
                  return Row(
                    children: [
                      Expanded(child: heading),
                      reset,
                    ],
                  );
                },
              ),
              const SizedBox(height: 8),
              Text(
                'Compare an existing normalized CSV with its expected correct result.',
                style: _textStyle(14, color: mutedColor),
              ),
              SizedBox(height: compact ? 12 : 32),
              LayoutBuilder(
                builder: (context, inner) {
                  final narrow = inner.maxWidth < 700 || scaled;
                  final normalized = _fileCard(
                    EvaluationFileSlot.normalized,
                    compact,
                  );
                  final truth = _fileCard(
                    EvaluationFileSlot.groundTruth,
                    compact,
                  );
                  return narrow
                      ? Column(
                          children: [
                            normalized,
                            const SizedBox(height: 16),
                            truth,
                          ],
                        )
                      : Row(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Expanded(child: normalized),
                            const SizedBox(width: 24),
                            Expanded(child: truth),
                          ],
                        );
                },
              ),
              SizedBox(height: compact ? 12 : 16),
              Container(
                padding: EdgeInsets.symmetric(
                  horizontal: 20,
                  vertical: compact ? 10 : 16,
                ),
                decoration: BoxDecoration(
                  color: tintColor,
                  border: Border.all(color: borderColor),
                  borderRadius: BorderRadius.circular(16),
                ),
                child: Text(
                  'Ground truth is the expected correct result. '
                  'These files are compared without running normalization again.',
                  style: _textStyle(12, color: darkTeal),
                ),
              ),
              SizedBox(height: compact ? 12 : 24),
              Wrap(
                alignment: WrapAlignment.spaceBetween,
                spacing: 12,
                runSpacing: 12,
                children: [
                  OutlinedButton(
                    onPressed: _locked || widget.onBackHome == null
                        ? null
                        : () => _leave(widget.onBackHome!),
                    style: _outlineStyle(),
                    child: const Text('Back to home'),
                  ),
                  FilledButton(
                    key: const Key('run-evaluation'),
                    onPressed: _canRun
                        ? () => widget.onRunEvaluation!(
                            _files[EvaluationFileSlot.normalized]!,
                            _files[EvaluationFileSlot.groundTruth]!,
                          )
                        : null,
                    style: FilledButton.styleFrom(
                      backgroundColor: teal,
                      foregroundColor: Colors.white,
                      disabledBackgroundColor: const Color(0xFFE5ECEF),
                      disabledForegroundColor: mutedColor,
                      minimumSize: const Size(0, 44),
                      padding: const EdgeInsets.symmetric(
                        horizontal: 18,
                        vertical: 12,
                      ),
                      textStyle: _textStyle(13, weight: FontWeight.w600),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(8),
                      ),
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const Text('Run evaluation'),
                        const SizedBox(width: 8),
                        SvgPicture.asset(
                          'assets/icons/${_canRun ? 'arrow_right' : 'arrow_right_disabled'}.svg',
                          width: 15,
                          height: 15,
                          excludeFromSemantics: true,
                        ),
                      ],
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 8),
              Semantics(
                liveRegion: true,
                child: Text(
                  _choosing != null
                      ? 'Checking your file…'
                      : !_ready
                      ? 'Add both files to continue. Maximum size: 50 MB per file.'
                      : widget.onRunEvaluation == null
                      ? 'Both files are selected. Evaluation is unavailable until the backend is connected.'
                      : 'Both files are ready to compare.',
                  style: _textStyle(12, color: mutedColor),
                ),
              ),
            ],
          ),
        ),
      );
    },
  );

  Widget _fileCard(EvaluationFileSlot slot, bool compact) {
    final normalized = slot == EvaluationFileSlot.normalized;
    final selected = _files[slot];
    final error = _errors[slot];
    return Container(
      width: double.infinity,
      constraints: BoxConstraints(minHeight: compact ? 176 : 250),
      padding: EdgeInsets.all(compact ? 16 : 24),
      decoration: BoxDecoration(
        color: Colors.white,
        border: Border.all(color: error == null ? borderColor : errorColor),
        borderRadius: BorderRadius.circular(16),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            normalized ? 'Normalized data' : 'Ground truth',
            style: _textStyle(16, weight: FontWeight.w600),
          ),
          SizedBox(height: compact ? 8 : 12),
          Tooltip(
            message: selected?.name ?? '',
            child: Text(
              selected?.name ??
                  (normalized
                      ? 'Choose a normalized CSV'
                      : 'Choose a ground truth CSV'),
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: _textStyle(14, color: mutedColor),
            ),
          ),
          SizedBox(height: compact ? 6 : 12),
          Text(
            selected == null
                ? normalized
                      ? 'The existing output file you want to check.'
                      : 'The expected correct data, prepared for comparison.'
                : '${_sizeText(_sizes[slot]!)} · Selected',
            style: _textStyle(12, color: mutedColor),
          ),
          if (error != null) ...[
            const SizedBox(height: 8),
            Semantics(
              liveRegion: true,
              child: Text(error, style: _textStyle(12, color: errorColor)),
            ),
          ],
          SizedBox(height: compact ? 12 : 48),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              OutlinedButton(
                key: Key('choose-${slot.name}'),
                onPressed: _locked ? null : () => _choose(slot),
                style: _outlineStyle(),
                child: Text(
                  _choosing == slot
                      ? 'Selecting…'
                      : selected != null
                      ? 'Change file'
                      : normalized
                      ? 'Choose normalized CSV'
                      : 'Choose ground truth',
                ),
              ),
              if (selected != null)
                TextButton(
                  key: Key('remove-${slot.name}'),
                  onPressed: _locked ? null : () => _remove(slot),
                  style: TextButton.styleFrom(
                    foregroundColor: darkTeal,
                    minimumSize: const Size(0, 44),
                    textStyle: _textStyle(13, weight: FontWeight.w600),
                  ),
                  child: const Text('Remove file'),
                ),
            ],
          ),
        ],
      ),
    );
  }

  ButtonStyle _outlineStyle() => OutlinedButton.styleFrom(
    foregroundColor: textColor,
    backgroundColor: Colors.white,
    side: const BorderSide(color: borderColor),
    minimumSize: const Size(0, 44),
    padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 12),
    textStyle: _textStyle(13, weight: FontWeight.w600),
    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
  );

  Widget _buildHeader(bool smallScreen) => Padding(
    padding: EdgeInsets.symmetric(
      horizontal: smallScreen ? 20 : 30,
      vertical: 18,
    ),
    child: Row(
      children: [
        Image.asset(
          'assets/brand/normalign.png',
          width: 40,
          height: 40,
          fit: BoxFit.contain,
          semanticLabel: 'NormAlign logo',
        ),
        const SizedBox(width: 10),
        Text('NormAlign', style: _textStyle(25, weight: FontWeight.w700)),
        if (!smallScreen) ...[
          const SizedBox(width: 20),
          Container(width: 1, height: 24, color: borderColor),
          const SizedBox(width: 20),
          Text(
            'AI-assisted data normalization',
            style: _textStyle(12, color: mutedColor),
          ),
        ],
      ],
    ),
  );

  Widget _buildSidebar() => Container(
    width: 224,
    padding: const EdgeInsets.fromLTRB(20, 32, 20, 24),
    decoration: const BoxDecoration(
      border: Border(right: BorderSide(color: borderColor)),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'WORKSPACE',
          style: _textStyle(11, color: mutedColor, weight: FontWeight.w600),
        ),
        const SizedBox(height: 24),
        _normalizeNavigation(),
        const SizedBox(height: 8),
        _evaluationNavigation(),
        const Spacer(),
        const Divider(color: borderColor),
        const SizedBox(height: 8),
        Text(
          'Compare normalized data\nwith ground truth.',
          style: _textStyle(12, color: mutedColor),
        ),
      ],
    ),
  );

  Widget _normalizeNavigation() => _navigationButton(
    label: 'Normalize data',
    iconName: 'file_up_sidebar',
    onPressed: _locked || widget.onNormalize == null
        ? null
        : () => _leave(widget.onNormalize!),
  );

  Widget _evaluationNavigation() => _navigationButton(
    label: 'Evaluate results',
    iconName: 'list_checks',
    selected: true,
    onPressed: () {},
  );

  Widget _navigationButton({
    required String label,
    required String iconName,
    bool selected = false,
    VoidCallback? onPressed,
  }) => TextButton(
    onPressed: onPressed,
    style: TextButton.styleFrom(
      foregroundColor: teal,
      backgroundColor: selected ? tintColor : Colors.transparent,
      minimumSize: const Size(0, 48),
      padding: const EdgeInsets.all(12),
      alignment: Alignment.centerLeft,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
    ),
    child: Row(
      children: [
        SvgPicture.asset('assets/icons/$iconName.svg', width: 20, height: 20),
        const SizedBox(width: 10),
        Expanded(
          child: Text(
            label,
            style: _textStyle(
              13,
              color: selected ? darkTeal : mutedColor,
              weight: FontWeight.w600,
            ),
          ),
        ),
      ],
    ),
  );

  Widget _buildProgress() {
    const steps = ['Upload', 'Processing', 'Results'];
    return Semantics(
      label: 'Step 1 of 3: Upload',
      child: ExcludeSemantics(
        child: Wrap(
          spacing: 18,
          runSpacing: 12,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: List.generate(
            steps.length,
            (index) => Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                if (index > 0) ...[
                  Container(
                    width: 28,
                    height: 1,
                    color: const Color(0xFFC8DADD),
                  ),
                  const SizedBox(width: 18),
                ],
                Container(
                  width: 23,
                  height: 23,
                  alignment: Alignment.center,
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    color: index == 0 ? teal : const Color(0xFFE1EBED),
                  ),
                  child: Text(
                    '${index + 1}',
                    style: _textStyle(
                      11,
                      color: index == 0 ? Colors.white : mutedColor,
                      weight: FontWeight.w600,
                    ),
                  ),
                ),
                const SizedBox(width: 7),
                Text(
                  steps[index],
                  style: _textStyle(
                    12,
                    color: index == 0 ? darkTeal : mutedColor,
                    weight: index == 0 ? FontWeight.w600 : FontWeight.w400,
                  ),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildFooter() => Padding(
    padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 16),
    child: Row(
      children: [
        SvgPicture.asset('assets/icons/files.svg', width: 13, height: 13),
        const SizedBox(width: 8),
        Expanded(
          child: Text(
            'Your original file stays unchanged.',
            style: _textStyle(11, color: mutedColor),
          ),
        ),
      ],
    ),
  );

  TextStyle _textStyle(
    double size, {
    Color color = textColor,
    FontWeight weight = FontWeight.w400,
  }) => TextStyle(
    fontFamily: 'Inter',
    fontSize: size,
    color: color,
    fontWeight: weight,
    height: 1.4,
  );
}
