import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';

// The parent screen supplies the status when the backend is connected.
// This screen does not upload files or simulate completed analysis.
enum ProcessingStatus {
  // Navigation is available, but no backend analysis has run.
  notConnected,
  waiting,
  // A request is in progress, but the API does not report individual phases.
  analyzing,
  preparing,
  suggesting,
  preparingResults,
  complete,
  failed,
}

class ProcessingScreen extends StatelessWidget {
  const ProcessingScreen({
    super.key,
    required this.fileName,
    required this.fileSize,
    this.status = ProcessingStatus.waiting,
    this.errorMessage,
    this.onContinue,
    this.onStartNewRun,
    this.onEvaluate,
  });

  final String fileName;
  final int fileSize; // File size in bytes.
  final ProcessingStatus status;
  final String? errorMessage;
  final VoidCallback? onContinue;

  // Navigation callbacks should confirm before discarding unfinished work.
  final VoidCallback? onStartNewRun;
  final VoidCallback? onEvaluate;

  static const teal = Color(0xFF00858A);
  static const darkTeal = Color(0xFF00666D);
  static const textColor = Color(0xFF142B3A);
  static const mutedColor = Color(0xFF617583);
  static const borderColor = Color(0xFFDCE7EB);
  static const tintColor = Color(0xFFE8F5F3);
  static const backgroundColor = Color(0xFFEEF5F5);

  bool get _notConnected => status == ProcessingStatus.notConnected;
  bool get _isAnalyzing => status == ProcessingStatus.analyzing;
  bool get _isComplete => status == ProcessingStatus.complete;
  bool get _canContinue => (_isComplete || _notConnected) && onContinue != null;
  bool get _hasFailed => status == ProcessingStatus.failed;

  String get _title => switch (status) {
    ProcessingStatus.notConnected => 'Backend not connected',
    ProcessingStatus.waiting => 'Waiting to start',
    ProcessingStatus.complete => 'Your analysis is ready',
    ProcessingStatus.failed => 'Analysis could not finish',
    _ => 'Analyzing your data',
  };

  String get _subtitle => switch (status) {
    ProcessingStatus.notConnected =>
      'No analysis has run. You can continue to the review screen to check the navigation.',
    ProcessingStatus.waiting =>
      'Your file is selected. Analysis has not started yet.',
    ProcessingStatus.complete =>
      'Your field suggestions and explanations are ready to review.',
    ProcessingStatus.failed => 'Your original file has not been changed.',
    _ => 'We’re analysing your file and preparing field suggestions.',
  };

  String get _badge => switch (status) {
    ProcessingStatus.notConnected => 'Not analyzed',
    ProcessingStatus.waiting => 'Not started',
    ProcessingStatus.complete => 'Complete',
    ProcessingStatus.failed => 'Failed',
    _ => 'Processing',
  };

  // Only show a specific phase when it has been supplied by the parent.
  int get _activeStage => switch (status) {
    ProcessingStatus.preparing => 0,
    ProcessingStatus.suggesting => 1,
    ProcessingStatus.preparingResults => 2,
    ProcessingStatus.complete => 3,
    _ => -1,
  };

  String _formatFileSize() {
    if (fileSize >= 1000000) {
      return '${(fileSize / 1000000).toStringAsFixed(2)} MB';
    }
    if (fileSize >= 1000) {
      return '${(fileSize / 1000).toStringAsFixed(1)} KB';
    }
    return '$fileSize bytes';
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      body: SafeArea(
        child: LayoutBuilder(
          builder: (context, constraints) {
            final smallScreen = constraints.maxWidth < 760;
            return Column(
              children: [
                _buildHeader(smallScreen),
                if (smallScreen)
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
                      if (!smallScreen) _buildSidebar(),
                      Expanded(child: _buildContent(smallScreen)),
                    ],
                  ),
                ),
                _buildFooter(),
              ],
            );
          },
        ),
      ),
    );
  }

  Widget _buildHeader(bool smallScreen) {
    return Padding(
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
  }

  Widget _buildSidebar() {
    return Container(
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
            'One CSV file at a time.',
            style: _textStyle(12, color: mutedColor),
          ),
        ],
      ),
    );
  }

  Widget _normalizeNavigation() => _navigationButton(
    label: 'Normalize data',
    iconName: 'file_up_sidebar',
    selected: true,
    onPressed: () {}, // Already in the normalization flow.
  );

  Widget _evaluationNavigation() => _navigationButton(
    label: 'Evaluate results',
    iconName: 'list_checks',
    onPressed: onEvaluate,
  );

  Widget _navigationButton({
    required String label,
    required String iconName,
    bool selected = false,
    VoidCallback? onPressed,
  }) {
    return TextButton(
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
  }

  Widget _buildContent(bool smallScreen) {
    return LayoutBuilder(
      builder: (context, constraints) {
        final compact = constraints.maxHeight < 700;
        final narrow = constraints.maxWidth < 620;
        final newRunButton = TextButton(
          onPressed: onStartNewRun,
          style: TextButton.styleFrom(
            foregroundColor: teal,
            textStyle: _textStyle(12, weight: FontWeight.w600),
          ),
          child: const Text('Start a new run'),
        );
        return ColoredBox(
          color: backgroundColor,
          child: SingleChildScrollView(
            padding: EdgeInsets.symmetric(
              horizontal: smallScreen ? 16 : 24,
              vertical: compact ? 8 : 24,
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                _buildProgress(),
                SizedBox(height: compact ? 6 : 16),
                if (narrow) ...[
                  Text(_title, style: _textStyle(26, weight: FontWeight.w700)),
                  Align(alignment: Alignment.centerRight, child: newRunButton),
                ] else
                  Row(
                    children: [
                      Expanded(
                        child: Text(
                          _title,
                          style: _textStyle(28, weight: FontWeight.w700),
                        ),
                      ),
                      const SizedBox(width: 16),
                      newRunButton,
                    ],
                  ),
                SizedBox(height: compact ? 4 : 8),
                Semantics(
                  liveRegion: true,
                  child: Text(
                    _subtitle,
                    style: _textStyle(14, color: mutedColor),
                  ),
                ),
                SizedBox(height: compact ? 8 : 24),
                Container(
                  clipBehavior: Clip.antiAlias,
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(16),
                    border: Border.all(color: borderColor),
                  ),
                  child: Column(
                    children: [
                      _buildFileSummary(compact),
                      const Divider(
                        height: 1,
                        thickness: 1,
                        color: borderColor,
                      ),
                      if (_isAnalyzing)
                        const LinearProgressIndicator(
                          color: teal,
                          backgroundColor: tintColor,
                          minHeight: 3,
                          semanticsLabel: 'Analysis in progress',
                        ),
                      if (_hasFailed)
                        Padding(
                          padding: const EdgeInsets.all(20),
                          child: Row(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              const Icon(
                                Icons.error_outline,
                                color: Color(0xFFB42318),
                                size: 22,
                              ),
                              const SizedBox(width: 12),
                              Expanded(
                                child: Text(
                                  errorMessage?.trim().isNotEmpty == true
                                      ? errorMessage!
                                      : 'Analysis could not finish. Please try again.',
                                  style: _textStyle(
                                    13,
                                    color: const Color(0xFFB42318),
                                  ),
                                ),
                              ),
                            ],
                          ),
                        )
                      else
                        Padding(
                          padding: EdgeInsets.symmetric(
                            horizontal: compact ? 12 : 18,
                            vertical: compact ? 8 : 24,
                          ),
                          child: Column(
                            children: [
                              _buildStage(
                                0,
                                'Preparing your data',
                                'Checking the file and preparing a sample.',
                                compact,
                                narrow,
                              ),
                              SizedBox(height: compact ? 6 : 10),
                              _buildStage(
                                1,
                                'Suggesting changes',
                                'Finding suitable field names and data types.',
                                compact,
                                narrow,
                              ),
                              SizedBox(height: compact ? 6 : 10),
                              _buildStage(
                                2,
                                'Preparing results',
                                'Preparing field suggestions and explanations.',
                                compact,
                                narrow,
                              ),
                            ],
                          ),
                        ),
                    ],
                  ),
                ),
                SizedBox(height: compact ? 12 : 24),
                Center(
                  child: Text(
                    _notConnected
                        ? 'The review screen will be empty until the backend returns results.'
                        : _isComplete
                        ? 'Continue when you’re ready to view the results.'
                        : _hasFailed
                        ? 'Results are unavailable because analysis did not finish.'
                        : 'You can continue once analysis is complete.',
                    textAlign: TextAlign.center,
                    style: _textStyle(12, color: mutedColor),
                  ),
                ),
                SizedBox(height: compact ? 8 : 24),
                Align(
                  alignment: Alignment.centerRight,
                  child: FilledButton(
                    onPressed: _canContinue ? onContinue : null,
                    style: FilledButton.styleFrom(
                      backgroundColor: teal,
                      foregroundColor: Colors.white,
                      disabledBackgroundColor: const Color(0xFFE1EBED),
                      disabledForegroundColor: mutedColor,
                      minimumSize: const Size(0, 44),
                      padding: const EdgeInsets.symmetric(
                        horizontal: 18,
                        vertical: 12,
                      ),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(8),
                      ),
                    ),
                    child: Row(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Text(
                          _notConnected
                              ? 'Continue to review'
                              : 'Continue to results',
                          style: _textStyle(
                            13,
                            color: _canContinue ? Colors.white : mutedColor,
                            weight: FontWeight.w600,
                          ),
                        ),
                        const SizedBox(width: 10),
                        SvgPicture.asset(
                          'assets/icons/${_canContinue ? 'arrow_right' : 'arrow_right_disabled'}.svg',
                          width: 15,
                          height: 15,
                        ),
                      ],
                    ),
                  ),
                ),
              ],
            ),
          ),
        );
      },
    );
  }

  Widget _buildFileSummary(bool compact) {
    return Container(
      color: const Color(0xFFFBFDFD),
      padding: EdgeInsets.symmetric(
        horizontal: compact ? 16 : 24,
        vertical: compact ? 10 : 12,
      ),
      child: Row(
        children: [
          Container(
            width: compact ? 36 : 40,
            height: compact ? 36 : 40,
            padding: const EdgeInsets.all(8),
            decoration: BoxDecoration(
              color: tintColor,
              borderRadius: BorderRadius.circular(10),
            ),
            child: SvgPicture.asset('assets/icons/file_spreadsheet.svg'),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Tooltip(
                  message: fileName,
                  child: Text(
                    fileName,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: _textStyle(13, weight: FontWeight.w600),
                  ),
                ),
                const SizedBox(height: 3),
                Text(
                  _formatFileSize(),
                  style: _textStyle(11, color: mutedColor),
                ),
              ],
            ),
          ),
          const SizedBox(width: 10),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 5),
            decoration: BoxDecoration(
              color: _hasFailed ? const Color(0xFFFEF3F2) : tintColor,
              borderRadius: BorderRadius.circular(20),
            ),
            child: Text(
              _badge,
              style: _textStyle(
                11,
                color: _hasFailed ? const Color(0xFFB42318) : darkTeal,
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildStage(
    int index,
    String title,
    String description,
    bool compact,
    bool narrow,
  ) {
    final done = _activeStage > index;
    final active = _activeStage == index;
    final stageLabel = done
        ? 'Done'
        : active
        ? 'In progress'
        : 'Waiting';
    final labelColor = done
        ? const Color(0xFF25634E)
        : active
        ? darkTeal
        : mutedColor;
    return Container(
      padding: EdgeInsets.symmetric(
        horizontal: compact ? 12 : 16,
        vertical: compact ? 8 : 18,
      ),
      decoration: BoxDecoration(
        color: active ? tintColor : Colors.transparent,
        borderRadius: BorderRadius.circular(10),
      ),
      child: Row(
        crossAxisAlignment: narrow
            ? CrossAxisAlignment.start
            : CrossAxisAlignment.center,
        children: [
          Container(
            width: 31,
            height: 31,
            alignment: Alignment.center,
            decoration: BoxDecoration(
              color: done ? const Color(0xFFEDF7F2) : Colors.white,
              shape: BoxShape.circle,
              border: !done && !active ? Border.all(color: borderColor) : null,
            ),
            child: done
                ? SvgPicture.asset(
                    'assets/icons/check.svg',
                    width: 17,
                    height: 17,
                  )
                : active
                ? const SizedBox(
                    width: 17,
                    height: 17,
                    child: CircularProgressIndicator(
                      strokeWidth: 2,
                      color: teal,
                    ),
                  )
                : Text(
                    '${index + 1}',
                    style: _textStyle(12, color: mutedColor),
                  ),
          ),
          const SizedBox(width: 14),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(title, style: _textStyle(14, weight: FontWeight.w600)),
                SizedBox(height: compact ? 2 : 4),
                Text(description, style: _textStyle(12, color: mutedColor)),
                if (narrow && !_isAnalyzing) ...[
                  const SizedBox(height: 4),
                  Text(stageLabel, style: _textStyle(11, color: labelColor)),
                ],
              ],
            ),
          ),
          if (!narrow && !_isAnalyzing) ...[
            const SizedBox(width: 12),
            Text(stageLabel, style: _textStyle(11, color: labelColor)),
          ],
        ],
      ),
    );
  }

  Widget _buildProgress() {
    const steps = ['Upload', 'Processing', 'Review', 'Download'];
    return Semantics(
      label: 'Step 2 of 4: Processing',
      child: ExcludeSemantics(
        child: Wrap(
          spacing: 18,
          runSpacing: 12,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: List.generate(steps.length, (index) {
            final current = index == 1;
            return Row(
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
                    color: index <= 1 ? teal : const Color(0xFFE1EBED),
                  ),
                  child: index == 0
                      ? SvgPicture.asset(
                          'assets/icons/check_step.svg',
                          width: 13,
                          height: 13,
                          colorFilter: const ColorFilter.mode(
                            Colors.white,
                            BlendMode.srcIn,
                          ),
                        )
                      : Text(
                          '${index + 1}',
                          style: _textStyle(
                            11,
                            color: current ? Colors.white : mutedColor,
                            weight: FontWeight.w600,
                          ),
                        ),
                ),
                const SizedBox(width: 7),
                Text(
                  steps[index],
                  style: _textStyle(
                    12,
                    color: current ? darkTeal : mutedColor,
                    weight: current ? FontWeight.w600 : FontWeight.w400,
                  ),
                ),
              ],
            );
          }),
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
