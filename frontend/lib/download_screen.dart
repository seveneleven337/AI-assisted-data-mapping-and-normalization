import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';

// The parent supplies a real output file and handles saving it later.
// With no output file, this screen shows the honest empty state.
class DownloadScreen extends StatelessWidget {
  const DownloadScreen({
    super.key,
    required this.sourceFileName,
    this.outputFileName,
    this.outputFileSize,
    this.fieldCount,
    this.reviewRequiredCount = 0,
    this.isSaving = false,
    this.downloaded = false,
    this.onDownload,
    this.onBack,
    this.onHome,
    this.onStartNewRun,
    this.onEvaluate,
  });

  final String sourceFileName;
  final String? outputFileName;
  final int? outputFileSize; // Bytes, supplied with the normalized file.
  final int? fieldCount;
  final int reviewRequiredCount;
  final bool isSaving;
  // On web this means the browser accepted a download request, not a disk write.
  final bool downloaded;

  final VoidCallback? onDownload;
  final VoidCallback? onBack;
  final VoidCallback? onHome;
  final VoidCallback? onStartNewRun;
  final VoidCallback? onEvaluate;

  static const teal = Color(0xFF00858A);
  static const darkTeal = Color(0xFF00666D);
  static const textColor = Color(0xFF142B3A);
  static const mutedColor = Color(0xFF617583);
  static const borderColor = Color(0xFFDCE7EB);
  static const tintColor = Color(0xFFE8F5F3);
  static const backgroundColor = Color(0xFFEEF5F5);
  static const successColor = Color(0xFF25634E);
  static const successBackground = Color(0xFFEDF7F2);
  static const warningColor = Color(0xFF80570B);

  bool get _hasOutput => outputFileName?.trim().isNotEmpty == true;
  bool get _canDownload => _hasOutput && onDownload != null && !isSaving;
  bool get _savingOutput => _hasOutput && isSaving;

  String _formatFileSize(int bytes) {
    if (bytes >= 1000000) return '${(bytes / 1000000).toStringAsFixed(2)} MB';
    if (bytes >= 1000) return '${(bytes / 1000).toStringAsFixed(1)} KB';
    return '$bytes bytes';
  }

  String get _outputDetails {
    final details = <String>['CSV'];
    final count = fieldCount;
    final bytes = outputFileSize;
    if (count != null && count >= 0) {
      details.add('$count ${count == 1 ? 'field' : 'fields'}');
    }
    if (bytes != null && bytes >= 0) details.add(_formatFileSize(bytes));
    return details.join(' · ');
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

  Widget _buildContent(bool smallScreen) => LayoutBuilder(
    builder: (context, constraints) {
      final compact = constraints.maxHeight < 700;
      final compactCard =
          compact &&
          constraints.maxWidth >= 680 &&
          MediaQuery.textScalerOf(context).scale(14) <= 16;
      return ColoredBox(
        color: backgroundColor,
        child: SingleChildScrollView(
          padding: EdgeInsets.symmetric(
            horizontal: smallScreen ? 16 : 24,
            vertical: compact ? 8 : 24,
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              _buildProgress(),
              SizedBox(height: compact ? 6 : 16),
              _buildTitle(smallScreen),
              SizedBox(height: compact ? 4 : 8),
              Text(
                _hasOutput
                    ? 'Download your normalized data as a CSV file.'
                    : 'Your normalized CSV will be available here after export.',
                style: _textStyle(14, color: mutedColor),
              ),
              SizedBox(height: compact ? 12 : 24),
              _buildFileCard(compactCard, smallScreen),
              SizedBox(height: compact ? 12 : 20),
              _buildActions(),
            ],
          ),
        ),
      );
    },
  );

  Widget _buildTitle(bool smallScreen) => LayoutBuilder(
    builder: (context, constraints) {
      final title = Text(
        _hasOutput ? 'Your file is ready' : 'Download normalized data',
        style: _textStyle(smallScreen ? 26 : 28, weight: FontWeight.w700),
      );
      final restart = TextButton(
        onPressed: _savingOutput ? null : onStartNewRun,
        style: TextButton.styleFrom(
          foregroundColor: darkTeal,
          textStyle: _textStyle(12, weight: FontWeight.w600),
        ),
        child: const Text('Start a new run'),
      );
      if (constraints.maxWidth < 680 ||
          MediaQuery.textScalerOf(context).scale(14) > 18) {
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            title,
            Align(alignment: Alignment.centerRight, child: restart),
          ],
        );
      }
      return Row(
        children: [
          Expanded(child: title),
          const SizedBox(width: 16),
          restart,
        ],
      );
    },
  );

  Widget _buildFileCard(bool compact, bool smallScreen) => Container(
    padding: EdgeInsets.symmetric(
      horizontal: smallScreen ? 16 : 30,
      vertical: compact ? 12 : 28,
    ),
    decoration: BoxDecoration(
      color: Colors.white,
      border: Border.all(color: borderColor),
      borderRadius: BorderRadius.circular(16),
    ),
    child: Column(
      children: [
        _buildFileIdentity(compact),
        if (!_hasOutput) ...[
          SizedBox(height: compact ? 8 : 16),
          ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 600),
            child: Text(
              'No CSV is available yet. Return to Review and choose Continue to download.',
              textAlign: TextAlign.center,
              style: _textStyle(12, color: mutedColor),
            ),
          ),
        ],
        SizedBox(height: compact ? 8 : 16),
        if (compact)
          Wrap(
            alignment: WrapAlignment.center,
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: 12,
            runSpacing: 8,
            children: [
              if (_hasOutput) _buildStatusBadge(),
              _buildDownloadButton(),
            ],
          )
        else ...[
          if (_hasOutput) ...[_buildStatusBadge(), const SizedBox(height: 16)],
          _buildDownloadButton(),
        ],
        if (_hasOutput && reviewRequiredCount > 0) ...[
          SizedBox(height: compact ? 8 : 16),
          Container(
            width: double.infinity,
            padding: EdgeInsets.symmetric(
              horizontal: 16,
              vertical: compact ? 8 : 12,
            ),
            decoration: BoxDecoration(
              color: const Color(0xFFFFF7E8),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Text(
              '$reviewRequiredCount '
              '${reviewRequiredCount == 1 ? 'field is' : 'fields are'} '
              'marked “Review required”. Check '
              '${reviewRequiredCount == 1 ? 'its' : 'their'} '
              'meaning before using this file.',
              textAlign: TextAlign.center,
              style: _textStyle(12, color: warningColor),
            ),
          ),
        ],
      ],
    ),
  );

  Widget _buildFileIdentity(bool compact) {
    final icon = Container(
      width: 54,
      height: 54,
      alignment: Alignment.center,
      decoration: BoxDecoration(
        color: _hasOutput ? successBackground : tintColor,
        shape: BoxShape.circle,
      ),
      child: SvgPicture.asset(
        _hasOutput
            ? 'assets/icons/download_check.svg'
            : 'assets/icons/file_spreadsheet.svg',
        width: _hasOutput ? 26 : 20,
        height: _hasOutput ? 26 : 20,
        excludeFromSemantics: true,
      ),
    );
    final details = Column(
      mainAxisSize: MainAxisSize.min,
      crossAxisAlignment: compact
          ? CrossAxisAlignment.start
          : CrossAxisAlignment.center,
      children: [
        Text(
          _hasOutput ? outputFileName!.trim() : 'No normalized file yet',
          textAlign: compact ? TextAlign.start : TextAlign.center,
          style: _textStyle(compact ? 18 : 22, weight: FontWeight.w600),
        ),
        SizedBox(height: compact ? 4 : 8),
        Text(
          _hasOutput ? _outputDetails : 'Original file: $sourceFileName',
          textAlign: compact ? TextAlign.start : TextAlign.center,
          style: _textStyle(12, color: mutedColor),
        ),
      ],
    );
    if (compact) {
      return Row(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          icon,
          const SizedBox(width: 16),
          Flexible(child: details),
        ],
      );
    }
    return Column(children: [icon, const SizedBox(height: 16), details]);
  }

  Widget _buildStatusBadge() => Semantics(
    liveRegion: true,
    child: Container(
      padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 5),
      decoration: BoxDecoration(
        color: successBackground,
        borderRadius: BorderRadius.circular(6),
      ),
      child: Text(
        isSaving
            ? (kIsWeb ? 'Starting download…' : 'Saving…')
            : downloaded
            ? (kIsWeb ? 'Download requested' : 'Saved')
            : 'Ready to download',
        style: _textStyle(11, color: successColor, weight: FontWeight.w600),
      ),
    ),
  );

  Widget _buildDownloadButton() => FilledButton(
    onPressed: _canDownload ? onDownload : null,
    style: FilledButton.styleFrom(
      backgroundColor: teal,
      foregroundColor: Colors.white,
      disabledBackgroundColor: const Color(0xFFE1EBED),
      disabledForegroundColor: mutedColor,
      minimumSize: const Size(0, 44),
      padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 12),
      textStyle: _textStyle(13, weight: FontWeight.w600),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
    ),
    child: const Text('Download file'),
  );

  Widget _buildActions() => Wrap(
    alignment: WrapAlignment.spaceBetween,
    spacing: 12,
    runSpacing: 12,
    children: [
      _secondaryButton('Back to review', _savingOutput ? null : onBack),
      if (onHome != null)
        _secondaryButton('Back to home', _savingOutput ? null : onHome),
    ],
  );

  Widget _secondaryButton(String label, VoidCallback? onPressed) =>
      OutlinedButton(
        onPressed: onPressed,
        style: OutlinedButton.styleFrom(
          foregroundColor: textColor,
          backgroundColor: Colors.white,
          minimumSize: const Size(0, 44),
          side: const BorderSide(color: borderColor),
          padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 12),
          textStyle: _textStyle(13, weight: FontWeight.w600),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
        ),
        child: Text(label),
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
          'One CSV file at a time.',
          style: _textStyle(12, color: mutedColor),
        ),
      ],
    ),
  );

  Widget _normalizeNavigation() => _navigationButton(
    label: 'Normalize data',
    iconName: 'file_up_sidebar',
    selected: true,
    onPressed: _savingOutput ? null : onStartNewRun,
  );

  Widget _evaluationNavigation() => _navigationButton(
    label: 'Evaluate results',
    iconName: 'list_checks',
    onPressed: _savingOutput ? null : onEvaluate,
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
    const steps = ['Upload', 'Processing', 'Review', 'Download'];
    return Semantics(
      label: _hasOutput
          ? 'Step 4 of 4: Download. Normalized file available.'
          : 'Step 4 of 4: Download preview. Analysis has not run.',
      child: ExcludeSemantics(
        child: Wrap(
          spacing: 18,
          runSpacing: 12,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: List.generate(steps.length, (index) {
            final current = index == 3;
            final done = index == 0
                ? sourceFileName.trim().isNotEmpty
                : index < 3 && _hasOutput;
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
                    color: done
                        ? const Color(0xFFD9EEEA)
                        : current
                        ? teal
                        : const Color(0xFFE1EBED),
                  ),
                  child: done
                      ? SvgPicture.asset(
                          'assets/icons/check_step.svg',
                          width: 13,
                          height: 13,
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
                    color: current || done ? darkTeal : mutedColor,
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
