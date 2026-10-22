import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';

// Converts POST /analyze JSON into the information needed by this screen.
// This is a proposal; it does not contain a downloadable normalized file.
class AnalysisProposal {
  const AnalysisProposal({
    required this.fields,
    this.warnings = const [],
    this.previewNote = '',
    this.reviewThreshold,
  });

  final List<ReviewField> fields;
  final List<String> warnings;
  final String previewNote;
  final double? reviewThreshold;

  factory AnalysisProposal.fromJson(Map<String, dynamic> json) {
    final code = json['code'];
    if (json['status'] != true || code is! num || code < 200 || code >= 300) {
      throw FormatException(
        _text(json['message']).isEmpty
            ? 'Analysis did not succeed.'
            : _text(json['message']),
      );
    }
    final data = json['data'];
    if (data is! Map) {
      throw const FormatException('The analysis response is missing data.');
    }
    final schema = data['proposed_schema'];
    // The final API includes dtype and description in each mapping.
    // Older responses may still put those details in proposed_schema.
    final schemaFields = schema is Map
        ? (schema['fields'] ?? const [])
        : const [];
    final mappings = data['mappings'];
    if (schemaFields is! List || mappings is! List) {
      throw const FormatException(
        'The analysis response needs a valid mappings list.',
      );
    }
    final byName = <String, Map>{};
    for (final field in schemaFields) {
      if (field is! Map || _text(field['name']).trim().isEmpty) {
        throw const FormatException('A proposed field has no valid name.');
      }
      final name = field['name'] as String;
      if (byName.containsKey(name)) {
        throw FormatException('The proposed schema repeats the field "$name".');
      }
      byName[name] = field;
    }
    final warnings = <String>[];
    final backendWarnings = data['warnings'];
    if (backendWarnings != null && backendWarnings is! List) {
      throw const FormatException('The response warnings must be a list.');
    }
    for (final warning in (backendWarnings as List? ?? const [])) {
      final message = warning is String
          ? warning
          : warning is Map
          ? _text(warning['message'])
          : '';
      warnings.add(
        message.trim().isEmpty
            ? 'The backend returned a warning without readable details.'
            : message,
      );
    }
    final fields = <ReviewField>[];
    for (final mapping in mappings) {
      if (mapping is! Map) {
        throw const FormatException('A mapping has an invalid format.');
      }
      final source = _text(mapping['source']);
      final target = _text(mapping['target']);
      if (source.trim().isEmpty || target.trim().isEmpty) {
        throw const FormatException(
          'A mapping is missing its source or target.',
        );
      }
      // Match by name, not by position: the two lists may have different orders.
      final proposed = byName[target];
      final confidence = _score(mapping['confidence']);
      final status = _text(mapping['status']);
      if (status != 'high_confidence' && status != 'review_required') {
        warnings.add(
          'Check "$source": its mapping status is '
          '${status.isEmpty ? 'not provided' : '"$status"'}.',
        );
      }
      if (confidence == null) {
        warnings.add('No valid AI confidence was supplied for "$source".');
      }
      final dtype = _text(
        mapping['dtype'] ?? (proposed == null ? null : proposed['dtype']),
      );
      final description = _text(
        mapping['description'] ??
            (proposed == null ? null : proposed['description']),
      );
      if (dtype.trim().isEmpty) {
        warnings.add('No suggested data type was supplied for "$target".');
      }
      fields.add(
        ReviewField(
          sourceField: source,
          proposedField: target,
          dataType: dtype.trim().isEmpty ? 'Not provided' : dtype,
          description: description,
          explanation: _text(mapping['reason']),
          confidence: confidence,
          // Unknown status or missing metadata must not imply a reliable match.
          reviewRequired:
              status != 'high_confidence' ||
              confidence == null ||
              dtype.trim().isEmpty,
        ),
      );
    }
    final preview = data['preview'];
    final summary = data['summary'];
    return AnalysisProposal(
      fields: List.unmodifiable(fields),
      warnings: List.unmodifiable(warnings),
      previewNote: preview is Map ? _text(preview['note']) : '',
      reviewThreshold: summary is Map
          ? _score(summary['review_threshold'])
          : null,
    );
  }

  static String _text(Object? value) => value is String ? value : '';

  static double? _score(Object? value) {
    if (value is! num) return null;
    final score = value.toDouble();
    return score.isFinite && score >= 0 && score <= 1 ? score : null;
  }
}

// One suggested field, supplied by the backend when it is connected.
// Confidence uses the 0–1 scale. Review status comes from the backend.
class ReviewField {
  const ReviewField({
    required this.sourceField,
    required this.proposedField,
    required this.dataType,
    required this.reviewRequired,
    this.description = '',
    this.explanation = '',
    this.confidence,
  });

  final String sourceField;
  final String proposedField;
  final String dataType;
  final String description;
  final String explanation;
  final double? confidence;
  final bool reviewRequired;

  String get confidenceText {
    final value = confidence;
    if (value == null || !value.isFinite || value < 0 || value > 1) {
      return 'Not available';
    }
    return value.toStringAsFixed(2);
  }
}

class ReviewScreen extends StatefulWidget {
  const ReviewScreen({
    super.key,
    required this.fileName,
    required this.fileSize,
    this.fields = const [],
    this.navigationOnly = false,
    this.sampleData = false,
    this.warnings = const [],
    this.previewNote = '',
    this.reviewThreshold,
    this.onContinueToDownload,
    this.onEvaluateResult,
    this.onStartNewRun,
    this.onEvaluate,
  });

  factory ReviewScreen.fromAnalyzeResponse({
    Key? key,
    required Map<String, dynamic> response,
    required String fileName,
    required int? fileSize,
    bool sampleData = false,
    VoidCallback? onContinueToDownload,
    VoidCallback? onEvaluateResult,
    VoidCallback? onStartNewRun,
    VoidCallback? onEvaluate,
  }) {
    final proposal = AnalysisProposal.fromJson(response);
    return ReviewScreen(
      key: key,
      fileName: fileName,
      fileSize: fileSize,
      fields: proposal.fields,
      sampleData: sampleData,
      warnings: proposal.warnings,
      previewNote: proposal.previewNote,
      reviewThreshold: proposal.reviewThreshold,
      onContinueToDownload: onContinueToDownload,
      onEvaluateResult: onEvaluateResult,
      onStartNewRun: onStartNewRun,
      onEvaluate: onEvaluate,
    );
  }

  final String fileName;
  final int? fileSize; // Null when no source-file metadata was provided.
  final List<ReviewField> fields;
  final bool sampleData;
  final List<String> warnings;
  final String previewNote;
  final double? reviewThreshold;
  // Allows navigation through the UI while the backend is not yet connected.
  // It never enables file saving or evaluation without real results.
  final bool navigationOnly;

  // Navigation is connected in a later step. A missing callback disables its button.
  final VoidCallback? onContinueToDownload;
  final VoidCallback? onEvaluateResult;
  // These callbacks should confirm before discarding unfinished work.
  final VoidCallback? onStartNewRun;
  final VoidCallback? onEvaluate;

  @override
  State<ReviewScreen> createState() => _ReviewScreenState();
}

class _ReviewScreenState extends State<ReviewScreen> {
  int _selectedIndex = 0;
  final _fieldsScroll = ScrollController();
  final _detailsScroll = ScrollController();

  @override
  void initState() {
    super.initState();
    _selectInitialField();
  }

  @override
  void didUpdateWidget(covariant ReviewScreen oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.fields != widget.fields ||
        oldWidget.fileName != widget.fileName) {
      _selectInitialField();
    }
  }

  void _selectInitialField() {
    final index = widget.fields.indexWhere((field) => field.reviewRequired);
    _selectedIndex = index < 0 ? 0 : index;
  }

  void _selectField(int index) {
    setState(() => _selectedIndex = index);
    if (_detailsScroll.hasClients) _detailsScroll.jumpTo(0);
  }

  @override
  void dispose() {
    _fieldsScroll.dispose();
    _detailsScroll.dispose();
    super.dispose();
  }

  static const teal = Color(0xFF00858A);
  static const darkTeal = Color(0xFF00666D);
  static const textColor = Color(0xFF142B3A);
  static const mutedColor = Color(0xFF617583);
  static const borderColor = Color(0xFFDCE7EB);
  static const tintColor = Color(0xFFE8F5F3);
  static const backgroundColor = Color(0xFFEEF5F5);
  static const warningColor = Color(0xFF80570B);

  String _formatFileSize() {
    final bytes = widget.fileSize;
    if (bytes == null) return 'File size not provided';
    if (bytes >= 1000000) return '${(bytes / 1000000).toStringAsFixed(2)} MB';
    if (bytes >= 1000) return '${(bytes / 1000).toStringAsFixed(1)} KB';
    return '$bytes bytes';
  }

  Widget _buildContent(bool smallScreen) => LayoutBuilder(
    builder: (context, constraints) {
      final compact = constraints.maxHeight < 700;
      // Keep actions visible on laptops. Narrow windows and larger text can scroll.
      final fitWindow =
          constraints.maxWidth >= 760 &&
          constraints.maxHeight >= 460 &&
          MediaQuery.textScalerOf(context).scale(14) <= 16;
      final padding = EdgeInsets.symmetric(
        horizontal: smallScreen ? 16 : 24,
        vertical: compact ? 8 : 24,
      );
      final intro = Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _buildProgress(),
          SizedBox(height: compact ? 6 : 16),
          LayoutBuilder(
            builder: (context, titleConstraints) {
              final title = Text(
                'Review mapping suggestions',
                style: _textStyle(
                  smallScreen ? 26 : 28,
                  weight: FontWeight.w700,
                ),
              );
              final restart = TextButton(
                onPressed: widget.onStartNewRun,
                style: TextButton.styleFrom(
                  foregroundColor: darkTeal,
                  textStyle: _textStyle(12, weight: FontWeight.w600),
                ),
                child: const Text('Start a new run'),
              );
              if (titleConstraints.maxWidth < 680 ||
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
                  const SizedBox(width: 12),
                  restart,
                ],
              );
            },
          ),
          SizedBox(height: compact ? 4 : 8),
          Text(
            widget.sampleData
                ? 'Sample response only. These suggestions are not based on your uploaded file.'
                : widget.navigationOnly
                ? 'No analysis has run. Results will appear here after the backend is connected.'
                : 'Check the proposed fields and AI explanations before using your data.',
            style: _textStyle(14, color: mutedColor),
          ),
          SizedBox(height: compact ? 8 : 20),
        ],
      );
      final actions = Padding(
        padding: EdgeInsets.only(top: compact ? 8 : 16),
        child: _buildActions(),
      );
      return ColoredBox(
        color: backgroundColor,
        child: fitWindow
            ? Padding(
                padding: padding,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    intro,
                    Expanded(child: _buildResultsCard(compact, true)),
                    actions,
                  ],
                ),
              )
            : SingleChildScrollView(
                padding: padding,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [intro, _buildResultsCard(compact, false), actions],
                ),
              ),
      );
    },
  );

  Widget _buildResultsCard(bool compact, bool bounded) {
    final browser = widget.fields.isEmpty
        ? Padding(
            padding: const EdgeInsets.all(24),
            child: Center(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    'No field suggestions yet',
                    style: _textStyle(16, weight: FontWeight.w600),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    'Field suggestions will appear here after analysis.',
                    textAlign: TextAlign.center,
                    style: _textStyle(12, color: mutedColor),
                  ),
                ],
              ),
            ),
          )
        : _buildFieldBrowser(compact, bounded);
    return Container(
      clipBehavior: Clip.antiAlias,
      decoration: BoxDecoration(
        color: Colors.white,
        border: Border.all(color: borderColor),
        borderRadius: BorderRadius.circular(16),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _buildFileSummary(compact),
          const Divider(height: 1, thickness: 1, color: borderColor),
          if (bounded) Expanded(child: browser) else browser,
          if (widget.fields.isNotEmpty)
            Container(
              color: const Color(0xFFFBFDFD),
              padding: EdgeInsets.symmetric(
                horizontal: compact ? 12 : 20,
                vertical: compact ? 6 : 12,
              ),
              child: Text(
                [
                  if (widget.previewNote.isNotEmpty) widget.previewNote,
                  'AI confidence is an estimate, not measured accuracy.',
                ].join(' '),
                style: _textStyle(12, color: mutedColor),
              ),
            ),
        ],
      ),
    );
  }

  Widget _buildFileSummary(bool compact) {
    final reviewCount = widget.fields
        .where((field) => field.reviewRequired)
        .length;
    final badges = Wrap(
      spacing: 8,
      runSpacing: 6,
      children: [
        _badge(
          widget.sampleData
              ? 'Sample response'
              : widget.fields.isEmpty
              ? 'No results'
              : '${widget.fields.length} mapping suggestions',
          color: widget.sampleData || widget.fields.isEmpty
              ? mutedColor
              : const Color(0xFF25634E),
          background: widget.sampleData || widget.fields.isEmpty
              ? backgroundColor
              : const Color(0xFFEDF7F2),
        ),
        if (widget.warnings.isNotEmpty)
          TextButton(
            onPressed: _showWarnings,
            child: Text('${widget.warnings.length} warnings'),
          ),
        if (reviewCount > 0)
          _badge(
            '$reviewCount review required',
            color: warningColor,
            background: const Color(0xFFFFF7E8),
          ),
      ],
    );
    final file = Row(
      children: [
        Container(
          width: 40,
          height: 40,
          alignment: Alignment.center,
          decoration: BoxDecoration(
            color: tintColor,
            borderRadius: BorderRadius.circular(10),
          ),
          child: SvgPicture.asset(
            'assets/icons/file_spreadsheet.svg',
            width: 20,
            height: 20,
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Tooltip(
                message: widget.fileName,
                child: Text(
                  widget.fileName,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: _textStyle(13, weight: FontWeight.w600),
                ),
              ),
              const SizedBox(height: 2),
              Text(_formatFileSize(), style: _textStyle(11, color: mutedColor)),
            ],
          ),
        ),
      ],
    );
    return Container(
      color: const Color(0xFFFBFDFD),
      padding: EdgeInsets.symmetric(
        horizontal: compact ? 16 : 24,
        vertical: compact ? 8 : 12,
      ),
      child: LayoutBuilder(
        builder: (context, constraints) {
          if (constraints.maxWidth < 600 ||
              MediaQuery.textScalerOf(context).scale(14) > 18) {
            return Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [file, const SizedBox(height: 8), badges],
            );
          }
          return Row(
            children: [
              Expanded(child: file),
              const SizedBox(width: 12),
              badges,
            ],
          );
        },
      ),
    );
  }

  Widget _buildFieldBrowser(bool compact, bool bounded) {
    final selected = widget
        .fields[_selectedIndex < widget.fields.length ? _selectedIndex : 0];
    return Padding(
      padding: EdgeInsets.all(compact ? 12 : 20),
      child: LayoutBuilder(
        builder: (context, constraints) {
          if (!bounded) {
            return Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                _buildFieldList(compact, false),
                const SizedBox(height: 16),
                _buildFieldDetails(selected, compact, false),
              ],
            );
          }
          return Row(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Expanded(flex: 55, child: _buildFieldList(compact, true)),
              SizedBox(width: compact ? 16 : 20),
              Expanded(
                flex: 45,
                child: _buildFieldDetails(selected, compact, true),
              ),
            ],
          );
        },
      ),
    );
  }

  void _showWarnings() {
    showDialog<void>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: const Text('Analysis warnings'),
        content: SizedBox(
          width: 480,
          child: SingleChildScrollView(
            child: Text(widget.warnings.map((item) => '• $item').join('\n\n')),
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(),
            child: const Text('Close'),
          ),
        ],
      ),
    );
  }

  Widget _fieldColumns(Widget name, Widget type, Widget confidence) => Row(
    children: [
      Expanded(flex: 42, child: name),
      const SizedBox(width: 10),
      Expanded(flex: 22, child: type),
      const SizedBox(width: 10),
      Expanded(flex: 36, child: confidence),
    ],
  );

  Widget _buildFieldList(bool compact, bool bounded) {
    final header = Padding(
      padding: EdgeInsets.fromLTRB(compact ? 10 : 20, 0, compact ? 10 : 20, 8),
      child: _fieldColumns(
        Text(
          'Proposed field',
          style: _textStyle(12, color: mutedColor, weight: FontWeight.w600),
        ),
        Text(
          'Suggested type',
          style: _textStyle(12, color: mutedColor, weight: FontWeight.w600),
        ),
        Text(
          'AI confidence',
          style: _textStyle(12, color: mutedColor, weight: FontWeight.w600),
        ),
      ),
    );
    final hint = Padding(
      padding: const EdgeInsets.only(top: 8),
      child: Text(
        'Select a field to read its description and explanation.',
        style: _textStyle(11, color: mutedColor),
      ),
    );
    if (!bounded) {
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          header,
          for (var index = 0; index < widget.fields.length; index++)
            _buildFieldRow(index, compact),
          hint,
        ],
      );
    }
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        header,
        Expanded(
          child: Scrollbar(
            controller: _fieldsScroll,
            thumbVisibility: true,
            child: ListView.builder(
              controller: _fieldsScroll,
              padding: EdgeInsets.zero,
              itemCount: widget.fields.length,
              itemBuilder: (context, index) => _buildFieldRow(index, compact),
            ),
          ),
        ),
        if (!compact) hint,
      ],
    );
  }

  Widget _buildFieldRow(int index, bool compact) {
    final field = widget.fields[index];
    final selected = index == _selectedIndex;
    return Padding(
      padding: const EdgeInsets.only(bottom: 4),
      child: Semantics(
        selected: selected,
        button: true,
        child: Material(
          color: selected ? tintColor : Colors.white,
          borderRadius: BorderRadius.circular(8),
          child: InkWell(
            onTap: () => _selectField(index),
            borderRadius: BorderRadius.circular(8),
            child: Container(
              constraints: BoxConstraints(minHeight: compact ? 48 : 62),
              padding: EdgeInsets.symmetric(
                horizontal: compact ? 10 : 20,
                vertical: compact ? 6 : 10,
              ),
              child: _fieldColumns(
                Text(
                  field.proposedField,
                  style: _textStyle(13, weight: FontWeight.w600),
                ),
                Text(field.dataType, style: _textStyle(12, color: mutedColor)),
                Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      field.confidenceText,
                      style: _textStyle(14, weight: FontWeight.w600),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      field.reviewRequired ? 'Review required' : 'AI estimate',
                      style: _textStyle(
                        11,
                        color: field.reviewRequired ? warningColor : mutedColor,
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildFieldDetails(ReviewField field, bool compact, bool bounded) {
    final contents = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          field.proposedField,
          style: _textStyle(16, weight: FontWeight.w600),
        ),
        SizedBox(height: compact ? 6 : 12),
        Text(
          '${field.sourceField} → ${field.proposedField}',
          style: _textStyle(12, color: mutedColor),
        ),
        if (field.reviewRequired) ...[
          SizedBox(height: compact ? 6 : 12),
          _badge(
            'Review required',
            color: warningColor,
            background: const Color(0xFFFFF7E8),
          ),
        ],
        SizedBox(height: compact ? 8 : 12),
        _detailBlock(
          'Field description',
          field.description.trim().isEmpty
              ? 'No description was provided.'
              : field.description,
        ),
        SizedBox(height: compact ? 8 : 12),
        _detailBlock(
          'Mapping explanation',
          field.explanation.trim().isEmpty
              ? 'No explanation was provided.'
              : field.explanation,
          tealLabel: true,
        ),
      ],
    );
    return Semantics(
      liveRegion: true,
      child: Container(
        decoration: BoxDecoration(
          color: const Color(0xFFFBFDFD),
          border: Border.all(color: borderColor),
          borderRadius: BorderRadius.circular(12),
        ),
        child: bounded
            ? Scrollbar(
                controller: _detailsScroll,
                thumbVisibility: true,
                child: SingleChildScrollView(
                  controller: _detailsScroll,
                  padding: EdgeInsets.all(compact ? 12 : 20),
                  child: contents,
                ),
              )
            : Padding(
                padding: EdgeInsets.all(compact ? 12 : 20),
                child: contents,
              ),
      ),
    );
  }

  Widget _detailBlock(String label, String text, {bool tealLabel = false}) =>
      Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            label,
            style: _textStyle(
              12,
              weight: FontWeight.w600,
              color: tealLabel ? darkTeal : mutedColor,
            ),
          ),
          const SizedBox(height: 5),
          Text(text, style: _textStyle(12)),
        ],
      );

  Widget _badge(
    String label, {
    required Color color,
    required Color background,
  }) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 5),
    decoration: BoxDecoration(
      color: background,
      borderRadius: BorderRadius.circular(6),
    ),
    child: Text(
      label,
      style: _textStyle(11, color: color, weight: FontWeight.w600),
    ),
  );

  Widget _buildActions() => LayoutBuilder(
    builder: (context, constraints) {
      final hint = Text(
        widget.sampleData
            ? 'Sample only. Download and evaluation are unavailable.'
            : widget.navigationOnly
            ? 'You can continue, but no normalized file is available yet.'
            : 'Suggestions are read-only.',
        style: _textStyle(12, color: warningColor),
      );
      final canDownload =
          !widget.sampleData &&
          widget.onContinueToDownload != null &&
          (widget.navigationOnly || widget.fields.isNotEmpty);
      final buttons = Wrap(
        spacing: 12,
        runSpacing: 8,
        children: [
          OutlinedButton(
            onPressed: widget.sampleData || widget.fields.isEmpty
                ? null
                : widget.onEvaluateResult,
            style: OutlinedButton.styleFrom(
              foregroundColor: textColor,
              backgroundColor: Colors.white,
              minimumSize: const Size(0, 44),
              side: const BorderSide(color: borderColor),
              padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 12),
              textStyle: _textStyle(13, weight: FontWeight.w600),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(8),
              ),
            ),
            child: const Text('Evaluate this result'),
          ),
          FilledButton(
            onPressed: canDownload ? widget.onContinueToDownload : null,
            style: FilledButton.styleFrom(
              backgroundColor: teal,
              foregroundColor: Colors.white,
              disabledBackgroundColor: const Color(0xFFE1EBED),
              disabledForegroundColor: mutedColor,
              minimumSize: const Size(0, 44),
              padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 12),
              textStyle: _textStyle(13, weight: FontWeight.w600),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(8),
              ),
            ),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Text('Continue to download'),
                const SizedBox(width: 10),
                SvgPicture.asset(
                  'assets/icons/${canDownload ? 'arrow_right' : 'arrow_right_disabled'}.svg',
                  width: 15,
                  height: 15,
                ),
              ],
            ),
          ),
        ],
      );
      if (constraints.maxWidth < 700 ||
          MediaQuery.textScalerOf(context).scale(14) > 18) {
        return Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [hint, const SizedBox(height: 8), buttons],
        );
      }
      return Row(
        children: [
          Expanded(child: hint),
          const SizedBox(width: 12),
          buttons,
        ],
      );
    },
  );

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
            'One CSV file at a time.\nUp to 50 MB.',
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
    onPressed: widget.onEvaluate,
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

  Widget _buildProgress() {
    const steps = ['Upload', 'Processing', 'Review', 'Download'];
    return Semantics(
      label: 'Step 3 of 4: Review',
      child: ExcludeSemantics(
        child: Wrap(
          spacing: 18,
          runSpacing: 12,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: List.generate(steps.length, (index) {
            final current = index == 2;
            final completed =
                !widget.sampleData &&
                index < 2 &&
                (!widget.navigationOnly || index == 0);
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
                    color: completed
                        ? const Color(0xFFD9EEEA)
                        : current
                        ? teal
                        : const Color(0xFFE1EBED),
                  ),
                  child: completed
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
            widget.sampleData
                ? 'Sample response supplied by your teammate. No file has been processed.'
                : 'Your original file stays unchanged.',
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
