import 'app_navigation.dart';
import 'dart:convert';
import 'package:file_selector/file_selector.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'evaluation_api.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'evaluation_results_screen.dart';

typedef EvaluationFilePicker = Future<XFile?> Function(bool groundTruth);

/// Owned by the normalization run so returning to review preserves evaluation.
class EvaluationSession {
  XFile? groundTruth, backendResponse;
  Uint8List? groundTruthBytes, responseBytes;
  String? groundTruthId, responseId;
  EvaluationResult? result;
}

class EvaluationUploadScreen extends StatefulWidget {
  const EvaluationUploadScreen({
    super.key,
    this.session,
    this.analysisResponse,
    this.sourceFileName,
    this.api,
    this.pickFile,
    this.onBack,
    this.onDownload,
    this.onBusyChanged,
    this.downloadError,
  });
  final EvaluationSession? session;
  final Map<String, dynamic>? analysisResponse;
  final String? sourceFileName, downloadError;
  final EvaluationApi? api;
  final EvaluationFilePicker? pickFile;
  final VoidCallback? onBack, onDownload;
  final ValueChanged<bool>? onBusyChanged;
  @override
  State<EvaluationUploadScreen> createState() => _EvaluationUploadScreenState();
}

class _EvaluationUploadScreenState extends State<EvaluationUploadScreen> {
  late final EvaluationSession _session = widget.session ?? EvaluationSession();
  bool _busy = false, _picking = false, _showResults = false, _allowPop = false;
  String? _error;
  String _stage = '';
  bool get _online => widget.analysisResponse != null;
  bool get _blocked => _busy || _picking;
  static const teal = Color(0xFF00858A);
  static const darkTeal = Color(0xFF00666D);
  static const textColor = Color(0xFF142B3A);
  static const mutedColor = Color(0xFF617583);
  static const borderColor = Color(0xFFDCE7EB);
  static const tintColor = Color(0xFFE8F5F3);
  static const backgroundColor = Color(0xFFEEF5F5);

  @override
  void initState() {
    super.initState();
    _showResults = _session.result != null;
  }

  EvaluationApi get _api {
    if (widget.api != null) return widget.api!;
    const configured = String.fromEnvironment('EVALUATION_API_URL');
    return EvaluationApi(
      evaluateUrl: configured.trim().isNotEmpty
          ? Uri.parse(configured.trim())
          : kIsWeb
          ? Uri.base.resolve('/evaluation-api/evaluate')
          : Uri.parse('http://localhost:8001/evaluate'),
    );
  }

  Future<void> _pick(bool groundTruth) async {
    if (_blocked) return;
    setState(() => _picking = true);
    widget.onBusyChanged?.call(true);
    try {
      final extensions = groundTruth ? ['csv'] : ['xlsx', 'json'];
      final file =
          await (widget.pickFile?.call(groundTruth) ??
              openFile(
                acceptedTypeGroups: [
                  XTypeGroup(
                    label: groundTruth
                        ? 'Ground truth CSV'
                        : 'Normalized result',
                    extensions: extensions,
                  ),
                ],
              ));
      if (!mounted || file == null) return;
      final sizeMB = groundTruth
          ? 5
          : file.name.toLowerCase().endsWith('.xlsx')
          ? 25
          : 10;
      final limit = sizeMB * 1024 * 1024;
      if (!extensions.any((ext) => file.name.toLowerCase().endsWith('.$ext'))) {
        throw FormatException(
          groundTruth
              ? 'Choose a ground-truth CSV.'
              : 'Choose a NormAlign Excel (.xlsx) or analysis JSON file.',
        );
      }
      if (await file.length() > limit) {
        throw FormatException('The file must be no larger than $sizeMB MB.');
      }
      final bytes = await file.readAsBytes();
      if (!mounted) return;
      if (bytes.isEmpty || bytes.length > limit) {
        throw const FormatException('The file is empty or too large.');
      }
      setState(() {
        _error = null;
        _session.result = null;
        if (groundTruth) {
          _session.groundTruth = file;
          _session.groundTruthBytes = bytes;
          _session.groundTruthId = null;
        } else {
          _session.backendResponse = file;
          _session.responseBytes = bytes;
          _session.responseId = null;
        }
      });
    } on FormatException catch (error) {
      if (mounted) setState(() => _error = error.message);
    } catch (_) {
      if (mounted) {
        setState(
          () => _error = 'The file could not be opened. Select it again.',
        );
      }
    } finally {
      if (mounted) {
        setState(() => _picking = false);
        widget.onBusyChanged?.call(false);
      }
    }
  }

  Future<void> _evaluate() async {
    if (_blocked ||
        _session.groundTruthBytes == null ||
        (!_online && _session.responseBytes == null)) {
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
      _stage = 'Uploading ground truth…';
    });
    widget.onBusyChanged?.call(true);
    try {
      final api = _api;
      _session.groundTruthId ??= await api.uploadGroundTruth(
        _session.groundTruth!.name,
        _session.groundTruthBytes!,
      );
      if (!mounted) return;
      if (!_online) {
        setState(() => _stage = 'Uploading normalized file…');
        _session.responseId ??= await api.uploadBackendResponse(
          _session.backendResponse!.name,
          _session.responseBytes!,
        );
        if (!mounted) return;
      }
      setState(() => _stage = 'Evaluating mappings…');
      final result = _online
          ? await api.evaluate(
              EvaluationRequest.fromAnalysis(widget.analysisResponse!),
              groundTruthId: _session.groundTruthId!,
            )
          : await api.evaluateOffline(
              groundTruthId: _session.groundTruthId!,
              responseId: _session.responseId!,
            );
      if (!mounted) return;
      setState(() {
        _session.result = result;
        _showResults = true;
      });
    } on EvaluationApiException catch (error) {
      if (!mounted) return;
      if (error.statusCode == 404) {
        // A restart/expiry invalidates IDs. Re-upload only after an explicit retry.
        _session.groundTruthId = null;
        _session.responseId = null;
      }
      setState(
        () => _error = error.statusCode == 404
            ? 'An uploaded file expired or is unavailable. Try again to upload the selected files again.'
            : error.message,
      );
    } on FormatException catch (error) {
      if (mounted) {
        setState(
          () => _error =
              'The analysis result cannot be evaluated. ${error.message}',
        );
      }
    } catch (_) {
      if (mounted) {
        setState(
          () => _error =
              'Evaluation could not finish. Your files are still selected; please try again.',
        );
      }
    } finally {
      if (mounted) {
        setState(() => _busy = false);
        widget.onBusyChanged?.call(false);
      }
    }
  }

  bool _navigating = false;
  Future<void> _navigateWorkspace(AppSection target) async {
    if (_navigating || _picking || target == AppSection.evaluate) return;
    _navigating = true;
    final leave = await confirmSectionChange(
      context,
      target,
      hasProgress:
          _session.groundTruth != null ||
          _session.backendResponse != null ||
          _session.result != null ||
          _busy,
      running: _busy,
    );
    if (!mounted) return;
    _navigating = false;
    if (!leave) return;
    setState(() => _allowPop = true);
    await WidgetsBinding.instance.endOfFrame;
    if (mounted) openAppSection(context, target);
  }

  Future<void> _leave() async {
    if (_blocked) return;
    if (widget.onBack != null) {
      widget.onBack!();
      return;
    }
    await _navigateWorkspace(AppSection.home);
  }

  Future<void> _saveAnalysis() async {
    if (_blocked || !_online) return;
    setState(() => _picking = true);
    widget.onBusyChanged?.call(true);
    try {
      final name =
          '${(widget.sourceFileName ?? 'analysis').replaceFirst(RegExp(r'\.[^.]+$'), '')}_analysis.json';
      final output = XFile.fromData(
        Uint8List.fromList(utf8.encode(jsonEncode(widget.analysisResponse))),
        name: name,
        mimeType: 'application/json',
      );
      if (kIsWeb) {
        await output.saveTo(name);
      } else {
        final location = await getSaveLocation(
          suggestedName: name,
          acceptedTypeGroups: const [
            XTypeGroup(label: 'JSON', extensions: ['json']),
          ],
        );
        if (location != null) await output.saveTo(location.path);
      }
    } catch (_) {
      if (mounted) {
        setState(
          () => _error = 'Could not save the analysis JSON. Please try again.',
        );
      }
    } finally {
      if (mounted) {
        setState(() => _picking = false);
        widget.onBusyChanged?.call(false);
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final body = _showResults && _session.result != null
        ? EvaluationResultsScreen(
            fileName:
                widget.sourceFileName ??
                _session.backendResponse?.name ??
                'Analysis JSON',
            referenceName:
                _session.groundTruth?.name ?? 'Uploaded ground truth',
            standalone: !_online,
            result: _session.result,
            downloadError: widget.downloadError,
            onBackToReview: _online
                ? _leave
                : () => setState(() => _showResults = false),
            onChangeFiles: () => setState(() => _showResults = false),
            onDownload: widget.onDownload,
            onHome: _online ? null : _leave,
          )
        : _uploadPage();
    // The normalization parent owns its own Back guard. Standalone owns this route.
    if (_online) return body;
    return AppNavigationScope(
      section: AppSection.evaluate,
      navigate: _navigateWorkspace,
      enabled: !_picking,
      child: PopScope<void>(
        canPop: _allowPop,
        onPopInvokedWithResult: (didPop, result) {
          if (!didPop) {
            if (_showResults) {
              setState(() => _showResults = false);
            } else {
              _leave();
            }
          }
        },
        child: body,
      ),
    );
  }

  Widget _uploadPage() => Scaffold(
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
                  padding: const EdgeInsets.symmetric(
                    horizontal: 16,
                    vertical: 6,
                  ),
                  child: const AppNavigationLinks(horizontal: true),
                ),
              Expanded(
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    if (!small) _buildSidebar(),
                    Expanded(child: _uploadContent(small)),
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

  Widget _uploadContent(bool small) => LayoutBuilder(
    builder: (context, constraints) {
      final compact = constraints.maxHeight < 640;
      final ready =
          _session.groundTruthBytes != null &&
          (_online || _session.responseBytes != null);
      return ColoredBox(
        color: backgroundColor,
        child: SingleChildScrollView(
          padding: EdgeInsets.all(
            small
                ? 16
                : compact
                ? 20
                : 32,
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              _buildProgress(),
              SizedBox(height: compact ? 12 : 16),
              Text(
                _online ? 'Evaluate' : 'Evaluate a file',
                style: _textStyle(
                  small || compact ? 28 : 34,
                  weight: FontWeight.w700,
                ).copyWith(letterSpacing: -1, height: 41 / 34),
              ),
              const SizedBox(height: 8),
              Text(
                _online
                    ? 'Your normalization result is ready. Add ground truth to compare it.'
                    : 'Compare an existing analysis with its expected correct mappings.',
                style: _textStyle(
                  14,
                  color: mutedColor,
                ).copyWith(height: 23 / 14),
              ),
              SizedBox(height: compact ? 20 : 40),
              LayoutBuilder(
                builder: (context, inner) {
                  final narrow =
                      inner.maxWidth < 700 ||
                      MediaQuery.textScalerOf(context).scale(14) > 17;
                  if (narrow) {
                    return Column(
                      children: [
                        _fileCard(false, compact),
                        const SizedBox(height: 16),
                        _fileCard(true, compact),
                      ],
                    );
                  }
                  return Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Expanded(child: _fileCard(false, compact)),
                      const SizedBox(width: 24),
                      Expanded(child: _fileCard(true, compact)),
                    ],
                  );
                },
              ),
              const SizedBox(height: 16),
              Container(
                padding: EdgeInsets.symmetric(
                  horizontal: 20,
                  vertical: compact ? 12 : 16,
                ),
                decoration: BoxDecoration(
                  color: tintColor,
                  border: Border.all(color: borderColor),
                  borderRadius: BorderRadius.circular(16),
                ),
                child: Text(
                  'Ground truth defines expected mappings and optional value-format rules. Evaluation checks the saved result without running normalization again.',
                  style: _textStyle(12, color: darkTeal).copyWith(height: 1.5),
                ),
              ),
              if (_error != null)
                Padding(
                  padding: const EdgeInsets.only(top: 12),
                  child: Container(
                    padding: const EdgeInsets.all(14),
                    color: const Color(0xFFFFF5DD),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Evaluation could not finish',
                          style: _textStyle(13, weight: FontWeight.w600),
                        ),
                        const SizedBox(height: 6),
                        Text(_error!, style: _textStyle(12)),
                      ],
                    ),
                  ),
                ),
              if (_busy)
                Padding(
                  padding: const EdgeInsets.all(12),
                  child: Row(
                    children: [
                      const SizedBox(
                        width: 22,
                        height: 22,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          color: teal,
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(child: Text(_stage, style: _textStyle(13))),
                    ],
                  ),
                ),
              SizedBox(height: compact ? 16 : 24),
              Wrap(
                alignment: WrapAlignment.spaceBetween,
                crossAxisAlignment: WrapCrossAlignment.center,
                spacing: 12,
                runSpacing: 8,
                children: [
                  OutlinedButton(
                    onPressed: _blocked ? null : _leave,
                    style: _outlineStyle(),
                    child: Text(_online ? 'Back to review' : 'Back to home'),
                  ),
                  FilledButton(
                    onPressed: _blocked || !ready ? null : _evaluate,
                    style: FilledButton.styleFrom(
                      backgroundColor: teal,
                      foregroundColor: Colors.white,
                      disabledBackgroundColor: const Color(0xFFE5ECEF),
                      disabledForegroundColor: const Color(0xFF7B8D98),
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
                        Text(_error == null ? 'Run evaluation' : 'Try again'),
                        const SizedBox(width: 8),
                        SvgPicture.asset(
                          'assets/icons/${ready && !_blocked ? 'arrow_right' : 'arrow_right_disabled'}.svg',
                          width: 15,
                          height: 15,
                        ),
                      ],
                    ),
                  ),
                ],
              ),
              SizedBox(height: compact ? 8 : 16),
              Wrap(
                alignment: WrapAlignment.spaceBetween,
                crossAxisAlignment: WrapCrossAlignment.center,
                spacing: 12,
                runSpacing: 8,
                children: [
                  Text(
                    ready
                        ? 'Files are ready to compare.'
                        : _online
                        ? 'Add ground truth to continue.'
                        : 'Add both files to continue.',
                    style: _textStyle(12, color: mutedColor),
                  ),
                  InkWell(
                    onTap: _showFormat,
                    child: Padding(
                      padding: const EdgeInsets.symmetric(vertical: 6),
                      child: Text(
                        'Ground-truth CSV format',
                        style: _textStyle(12, color: darkTeal),
                      ),
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      );
    },
  );

  void _showFormat() => showDialog<void>(
    context: context,
    builder: (context) => AlertDialog(
      title: const Text('Ground-truth CSV format'),
      content: const SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Use UTF-8 CSV with these three metadata rows. Replace the example source names and accepted mappings with your own. Separate accepted alternatives with |.',
            ),
            SizedBox(height: 12),
            SelectableText(
              'source,Employee_ID,Full_Name\naccepted_names,employee_id|employee_number,full_name|employee_name\ncategory,easy,synonym',
            ),
            SizedBox(height: 12),
            Text(
              'Maximum ground-truth file size: 5 MB. An optional format row after category enables value-format checks when normalized rows are available. Optional data rows start with value.',
            ),
          ],
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop(context),
          child: const Text('Close'),
        ),
      ],
    ),
  );

  Widget _fileCard(bool groundTruth, bool compact) {
    final file = groundTruth ? _session.groundTruth : _session.backendResponse;
    final bytes = groundTruth
        ? _session.groundTruthBytes
        : _session.responseBytes;
    final reused = !groundTruth && _online;
    final scaled = MediaQuery.textScalerOf(context).scale(14) > 17;
    return Container(
      width: double.infinity,
      height: scaled
          ? 350
          : MediaQuery.sizeOf(context).width < 760
          ? 280
          : compact
          ? 190
          : 250,
      padding: EdgeInsets.all(compact ? 18 : 24),
      decoration: BoxDecoration(
        color: Colors.white,
        border: Border.all(color: borderColor),
        borderRadius: BorderRadius.circular(16),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            groundTruth ? 'Ground truth' : 'Normalized result',
            style: _textStyle(
              16,
              weight: FontWeight.w600,
            ).copyWith(height: 23 / 16),
          ),
          const SizedBox(height: 12),
          Text(
            reused
                ? (widget.sourceFileName ?? 'Current analysis')
                : file?.name ??
                      (groundTruth
                          ? 'Choose a ground truth CSV'
                          : 'Choose a normalized file'),
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: _textStyle(14, color: mutedColor).copyWith(height: 23 / 14),
          ),
          const SizedBox(height: 12),
          Text(
            reused
                ? 'Uses the result from this run. No upload needed.'
                : file != null
                ? '${((bytes?.length ?? 0) / 1024).toStringAsFixed(1)} KB · Selected'
                : groundTruth
                ? 'The expected correct mappings. CSV, up to 5 MB.'
                : 'NormAlign Excel with metadata (.xlsx), up to 25 MB; analysis JSON, up to 10 MB.',
            style: _textStyle(12, color: mutedColor).copyWith(height: 1.5),
          ),
          const Spacer(),
          if (reused)
            TextButton(
              onPressed: _blocked ? null : _saveAnalysis,
              style: TextButton.styleFrom(
                padding: EdgeInsets.zero,
                foregroundColor: darkTeal,
                textStyle: _textStyle(12),
              ),
              child: const Text('Download analysis JSON'),
            )
          else
            Wrap(
              spacing: 8,
              runSpacing: 4,
              children: [
                OutlinedButton(
                  onPressed: _blocked ? null : () => _pick(groundTruth),
                  style: _outlineStyle(),
                  child: Text(
                    groundTruth
                        ? 'Choose ground truth'
                        : 'Choose normalized file',
                  ),
                ),
                if (file != null)
                  TextButton(
                    onPressed: _blocked
                        ? null
                        : () => setState(() {
                            _session.result = null;
                            _error = null;
                            if (groundTruth) {
                              _session.groundTruth = null;
                              _session.groundTruthBytes = null;
                              _session.groundTruthId = null;
                            } else {
                              _session.backendResponse = null;
                              _session.responseBytes = null;
                              _session.responseId = null;
                            }
                          }),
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
        const AppBrand(),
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
        const AppNavigationLinks(),
        const Spacer(),
        const Divider(color: borderColor),
        const SizedBox(height: 8),
        Text(
          'Compare analysis results\nwith ground truth.',
          style: _textStyle(12, color: mutedColor),
        ),
      ],
    ),
  );

  Widget _buildProgress() {
    const steps = ['Upload', 'Processing', 'Results'];
    return Semantics(
      label: _busy ? 'Step 2 of 3: Processing' : 'Step 1 of 3: Upload',
      child: ExcludeSemantics(
        child: Wrap(
          spacing: 9,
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
                  const SizedBox(width: 9),
                ],
                Container(
                  width: 23,
                  height: 23,
                  alignment: Alignment.center,
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    color: index == (_busy ? 1 : 0)
                        ? teal
                        : const Color(0xFFE1EBED),
                  ),
                  child: Text(
                    '${index + 1}',
                    style: _textStyle(
                      11,
                      color: index == (_busy ? 1 : 0)
                          ? Colors.white
                          : mutedColor,
                      weight: FontWeight.w600,
                    ),
                  ),
                ),
                const SizedBox(width: 7),
                Text(
                  steps[index],
                  style: _textStyle(
                    12,
                    color: index == (_busy ? 1 : 0) ? darkTeal : mutedColor,
                    weight: index == (_busy ? 1 : 0)
                        ? FontWeight.w600
                        : FontWeight.w400,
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
    padding: const EdgeInsets.symmetric(horizontal: 30, vertical: 15),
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
    height: size == 11
        ? 17 / 11
        : size == 12
        ? 18 / 12
        : size == 13
        ? 18 / 13
        : size == 14
        ? 23 / 14
        : size == 25
        ? 32 / 25
        : 1.4,
  );
}
