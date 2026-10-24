import 'package:file_selector/file_selector.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

import 'api_service.dart';
import 'download_screen.dart';
import 'evaluation_api.dart';
import 'evaluation_results_screen.dart';
import 'normalization_api.dart';
import 'processing_screen.dart';
import 'review_screen.dart';

/// One analysis run, pushed above the upload screen with `Navigator.push<void>`.
///
/// Keep this route on the stack while reviewing its results. Returning from it
/// reveals the upload screen; that screen can clear its selection after push
/// completes. Create a new route for each run, rather than replacing its file.
class AnalysisFlowScreen extends StatefulWidget {
  const AnalysisFlowScreen({
    super.key,
    required this.file,
    required this.fileSize,
    this.domain,
    this.api,
    this.normalizationApi,
    this.evaluationApi,
    this.saveCsv,
  }) : assert(fileSize >= 0);

  final XFile file;
  final int fileSize;
  final String? domain;

  /// Optional service injection for offline tests.
  final AnalysisApi? api;
  final NormalizationApi? normalizationApi;
  final EvaluationApi? evaluationApi;

  /// Return false if saving was cancelled. On web, true means download requested.
  final Future<bool> Function(NormalizedCsv csv)? saveCsv;

  @override
  State<AnalysisFlowScreen> createState() => _AnalysisFlowScreenState();
}

class _AnalysisFlowScreenState extends State<AnalysisFlowScreen> {
  // API_BASE_URL is a base address, optionally including a router prefix.
  // It must not include /analyze, a query, or credentials. Keys stay on the server.
  static const _apiBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://localhost:8000',
  );

  ProcessingStatus _status = ProcessingStatus.analyzing;
  AnalysisProposal? _proposal;
  String? _errorMessage;
  late int _fileSize;
  bool _showReview = false;
  bool _exitInProgress = false;
  bool _allowPop = false;
  bool _didPop = false;
  String? _downloadId;
  NormalizedCsv? _csv;
  int? _outputColumnCount;
  bool _downloadExpired = false;
  bool _showDownload = false;
  bool _isPreparingCsv = false;
  bool _isSaving = false;
  bool _downloadRequested = false;
  Map<String, dynamic>? _analysisResponse;
  EvaluationResult? _evaluationResult;
  String? _evaluationError;
  bool _showEvaluation = false;
  bool _isEvaluating = false;
  static const _evaluationApiUrl = String.fromEnvironment('EVALUATION_API_URL');

  @override
  void initState() {
    super.initState();
    _fileSize = widget.fileSize;
    _analyzeOnce();
  }

  bool get _canAcceptResult => mounted && !_allowPop && !_didPop;

  Uri _backendUrl(String endpoint) {
    try {
      final base = Uri.parse(_apiBaseUrl.trim());
      if (!['http', 'https'].contains(base.scheme) ||
          base.host.isEmpty ||
          base.userInfo.isNotEmpty ||
          base.hasQuery ||
          base.hasFragment) {
        throw const FormatException();
      }
      return base.replace(
        path: '${base.path.replaceFirst(RegExp(r'/+$'), '')}/$endpoint',
      );
    } on FormatException {
      throw const AnalysisApiException(
        'The backend address is not configured correctly.',
      );
    } on ArgumentError {
      throw const AnalysisApiException(
        'The backend address is not configured correctly.',
      );
    }
  }

  AnalysisApi _createApi() => AnalysisApi(analyzeUrl: _backendUrl('analyze'));

  Future<void> _analyzeOnce() async {
    try {
      // Read the selected file once. Its browser path is never sent to the server.
      final bytes = await widget.file.readAsBytes().catchError((Object error) {
        throw const AnalysisApiException(
          'The selected file could not be read. Return to upload and select it again.',
        );
      });
      if (!_canAcceptResult) return;

      // Reflect the bytes actually read if the file changed after selection.
      setState(() {
        _fileSize = bytes.lengthInBytes;
      });
      final api = widget.api ?? _createApi();
      final response = await api.analyze(
        fileName: widget.file.name,
        fileBytes: bytes,
        domain: widget.domain == 'none' ? null : widget.domain,
      );
      if (!_canAcceptResult) return;

      // Do not enable Continue until the full proposal has been validated.
      final proposal = AnalysisProposal.fromJson(response);
      final data = response['data'];
      final downloadId = data is Map ? data['download_id'] : null;
      if (downloadId is! String || downloadId.trim().isEmpty) {
        throw const FormatException(
          'The backend did not return a download ID. '
          'Check that the updated backend is running, then start a new run.',
        );
      }
      final normalized = data is Map ? data['normalized'] : null;
      final columns = normalized is Map ? normalized['columns'] : null;
      setState(() {
        _proposal = proposal;
        _analysisResponse = response;
        _downloadId = downloadId.trim();
        _downloadExpired = false;
        _outputColumnCount =
            columns is List && columns.every((column) => column is String)
            ? columns.length
            : null;
        _status = ProcessingStatus.complete;
      });
    } on AnalysisApiException catch (error) {
      _fail(error.message);
    } on FormatException catch (error) {
      _fail('The analysis response could not be used. ${error.message}');
    } catch (_) {
      _fail('Analysis could not finish. Return to upload to start a new run.');
    }
    // /analyze already normalized the values. Continue downloads that result.
  }

  void _fail(String message) {
    if (!_canAcceptResult) return;
    setState(() {
      _proposal = null;
      _analysisResponse = null;
      _downloadId = null;
      _outputColumnCount = null;
      _errorMessage = message;
      _status = ProcessingStatus.failed;
    });
  }

  void _continueToReview() {
    if (!_canAcceptResult ||
        _exitInProgress ||
        _showReview ||
        _status != ProcessingStatus.complete ||
        _proposal == null) {
      return;
    }
    setState(() => _showReview = true);
  }

  EvaluationApi _createEvaluationApi() {
    // Docker proxies this frontend path to the evaluation service.
    final url = _evaluationApiUrl.trim().isNotEmpty
        ? Uri.parse(_evaluationApiUrl.trim())
        : kIsWeb
        ? Uri.base.resolve('/evaluation-api/evaluate')
        : Uri.parse('http://localhost:8001/evaluate');
    return EvaluationApi(evaluateUrl: url);
  }

  Future<void> _evaluateResult() async {
    final response = _analysisResponse;
    if (!_canAcceptResult ||
        _exitInProgress ||
        _isPreparingCsv ||
        _isSaving ||
        !_showReview ||
        response == null) {
      return;
    }
    setState(() => _showEvaluation = true);
    if (_evaluationResult != null || _isEvaluating) return;
    ScaffoldMessenger.of(context).hideCurrentSnackBar();
    setState(() {
      _isEvaluating = true;
      _evaluationError = null;
    });
    try {
      final request = EvaluationRequest.fromAnalysis(response);
      final api = widget.evaluationApi ?? _createEvaluationApi();
      final result = await api.evaluate(request);
      if (!_canAcceptResult) return;
      setState(() => _evaluationResult = result);
    } on EvaluationApiException catch (error) {
      if (_canAcceptResult) setState(() => _evaluationError = error.message);
    } on FormatException {
      if (_canAcceptResult) {
        setState(
          () => _evaluationError =
              'This analysis result is missing valid information for evaluation. '
              'Your review and CSV download are still available.',
        );
      }
    } on ArgumentError {
      if (_canAcceptResult) {
        setState(
          () => _evaluationError =
              'The evaluation address is not configured correctly.',
        );
      }
    } catch (_) {
      if (_canAcceptResult) {
        setState(
          () => _evaluationError =
              'Evaluation could not finish. You can try again or return to review.',
        );
      }
    } finally {
      if (_canAcceptResult) setState(() => _isEvaluating = false);
    }
  }

  void _backFromEvaluation() {
    if (!_canAcceptResult || _exitInProgress || _isPreparingCsv || _isSaving) {
      return;
    }
    setState(() {
      _showEvaluation = false;
      _showDownload = false;
    });
  }

  Future<void> _prepareDownload() async {
    final proposal = _proposal;
    final downloadId = _downloadId;
    if (!_canAcceptResult ||
        _exitInProgress ||
        _isPreparingCsv ||
        _isSaving ||
        _downloadExpired ||
        !_showReview ||
        proposal == null ||
        downloadId == null) {
      return;
    }
    if (_csv != null) {
      setState(() {
        _showDownload = true;
        _showEvaluation = false;
      });
      return;
    }
    ScaffoldMessenger.of(context).hideCurrentSnackBar();
    setState(() => _isPreparingCsv = true);
    try {
      final api =
          widget.normalizationApi ??
          NormalizationApi(normalizeUrl: _backendUrl('normalize'));
      final csv = await api.normalize(
        downloadId: downloadId,
        fileName: widget.file.name,
      );
      if (!_canAcceptResult) return;
      setState(() {
        _csv = csv;
        _showDownload = true;
        _showEvaluation = false;
      });
    } on NormalizationApiException catch (error) {
      if (_canAcceptResult && error.statusCode == 404) {
        setState(() => _downloadExpired = true);
      }
      _showMessage(error.message);
    } on AnalysisApiException catch (error) {
      _showMessage(error.message);
    } catch (_) {
      _showMessage(
        'Could not download the CSV. Your mapping results are still available.',
      );
    } finally {
      if (_canAcceptResult) setState(() => _isPreparingCsv = false);
    }
  }

  void _showMessage(String message) {
    if (!_canAcceptResult) return;
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(SnackBar(content: Text(message)));
  }

  Future<void> _downloadCsv() async {
    final csv = _csv;
    if (!_canAcceptResult || _exitInProgress || _isSaving || csv == null) {
      return;
    }
    ScaffoldMessenger.of(context).hideCurrentSnackBar();
    setState(() => _isSaving = true);
    try {
      final saved = await (widget.saveCsv?.call(csv) ?? _saveFile(csv));
      if (!_canAcceptResult || !saved) return;
      setState(() => _downloadRequested = true);
      if (kIsWeb) {
        _showMessage('Download requested. Check your browser’s downloads.');
      }
    } catch (_) {
      _showMessage('Could not save the file. Please try Download file again.');
    } finally {
      if (_canAcceptResult) setState(() => _isSaving = false);
    }
  }

  Future<bool> _saveFile(NormalizedCsv csv) async {
    final output = XFile.fromData(
      csv.bytes,
      name: csv.fileName,
      mimeType: 'text/csv',
    );
    if (kIsWeb) {
      // Browsers report the request, not whether the file reached the disk.
      await output.saveTo(csv.fileName);
      return true;
    }
    final location = await getSaveLocation(
      suggestedName: csv.fileName,
      acceptedTypeGroups: const [
        XTypeGroup(label: 'CSV files', extensions: ['csv']),
      ],
    );
    if (location == null) return false;
    await output.saveTo(location.path);
    return true;
  }

  void _backToReview() {
    if (!_canAcceptResult || _isSaving || _exitInProgress) return;
    setState(() => _showDownload = false);
  }

  Future<void> _returnToUpload({bool goHome = false}) async {
    if (!mounted || _exitInProgress || _didPop || _isSaving) return;
    final route = ModalRoute.of(context);
    final navigator = Navigator.of(context);
    if (route == null || !route.isCurrent || !navigator.canPop()) return;

    setState(() => _exitInProgress = true);
    var leave = _status == ProcessingStatus.failed || _downloadRequested;
    if (!leave) {
      final pending =
          _status == ProcessingStatus.analyzing ||
          _isPreparingCsv ||
          _isEvaluating;
      leave =
          await showDialog<bool>(
            context: context,
            builder: (dialogContext) => AlertDialog(
              title: Text(goHome ? 'Return to home?' : 'Return to upload?'),
              content: Text(
                pending
                    ? 'Leaving will discard this run from the screen. '
                          'The backend may continue processing your file. '
                          'Starting another run sends a new request.'
                    : _csv != null
                    ? 'Leaving will discard these results and the CSV that has not been downloaded. '
                          'Your original file will stay unchanged.'
                    : 'Leaving will discard these mapping suggestions. '
                          'Your original file will stay unchanged.',
              ),
              actions: [
                TextButton(
                  onPressed: () => Navigator.of(dialogContext).pop(false),
                  child: const Text('Stay here'),
                ),
                FilledButton(
                  onPressed: () => Navigator.of(dialogContext).pop(true),
                  child: Text(goHome ? 'Return to home' : 'Return to upload'),
                ),
              ],
            ),
          ) ??
          false;
    }
    if (!mounted || _didPop) return;
    if (!leave) {
      setState(() => _exitInProgress = false);
      return;
    }

    // Let PopScope rebuild before asking Navigator to pop. The same guard
    // handles both Start a new run and system Back without stacking dialogs.
    setState(() => _allowPop = true);
    await WidgetsBinding.instance.endOfFrame;
    if (!mounted || _didPop) return;
    if (route.isCurrent && navigator.canPop()) {
      if (goHome) {
        navigator.popUntil((route) => route.isFirst);
      } else {
        await navigator.maybePop<void>();
      }
    }
    // A different route or navigation guard can prevent the pop. Keep this
    // screen usable in that case instead of leaving its actions disabled.
    if (mounted && !_didPop) {
      setState(() {
        _allowPop = false;
        _exitInProgress = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final proposal = _proposal;
    final csv = _csv;
    final busy = _exitInProgress || _isPreparingCsv || _isSaving;
    final Widget screen;
    if (_showEvaluation) {
      screen = EvaluationResultsScreen(
        fileName: widget.file.name,
        result: _evaluationResult,
        isLoading: _isEvaluating,
        errorMessage: _evaluationError,
        isPreparingDownload: _isPreparingCsv,
        downloadError: _downloadExpired
            ? 'This download has expired. Start a new run to generate it again.'
            : null,
        onRetry: busy || _isEvaluating ? null : _evaluateResult,
        onBackToReview: busy ? null : _backFromEvaluation,
        onDownload: busy || _isEvaluating || _downloadExpired
            ? null
            : _prepareDownload,
        onStartNewRun: busy ? null : _returnToUpload,
        onHome: busy ? null : () => _returnToUpload(goHome: true),
      );
    } else if (_showDownload && csv != null && proposal != null) {
      screen = DownloadScreen(
        sourceFileName: widget.file.name,
        outputFileName: csv.fileName,
        outputFileSize: csv.bytes.length,
        // Normalization can add columns, such as a separate currency field.
        fieldCount: _outputColumnCount,
        reviewRequiredCount: proposal.fields
            .where((field) => field.reviewRequired)
            .length,
        isSaving: _isSaving,
        downloaded: _downloadRequested,
        onDownload: busy ? null : _downloadCsv,
        onBack: busy ? null : _backToReview,
        onHome: busy ? null : () => _returnToUpload(goHome: true),
        onStartNewRun: busy ? null : _returnToUpload,
        onEvaluate: busy || _isEvaluating ? null : _evaluateResult,
      );
    } else if (_showReview && proposal != null) {
      screen = ReviewScreen(
        fileName: widget.file.name,
        fileSize: _fileSize,
        fields: proposal.fields,
        warnings: [
          ...proposal.warnings,
          if (_downloadExpired)
            'This download has expired or is no longer available. '
                'Start a new run to generate it again.',
        ],
        previewNote: 'The download uses the normalized data from this run.',
        reviewThreshold: proposal.reviewThreshold,
        onStartNewRun: busy ? null : _returnToUpload,
        onContinueToDownload: busy || _downloadExpired
            ? null
            : _prepareDownload,
        onEvaluateResult: busy || _isEvaluating ? null : _evaluateResult,
        onEvaluate: busy || _isEvaluating ? null : _evaluateResult,
      );
    } else {
      screen = ProcessingScreen(
        fileName: widget.file.name,
        fileSize: _fileSize,
        status: _status,
        errorMessage: _errorMessage,
        onContinue:
            _status == ProcessingStatus.complete && proposal != null && !busy
            ? _continueToReview
            : null,
        onStartNewRun: busy ? null : _returnToUpload,
      );
    }
    return PopScope<void>(
      canPop: _allowPop,
      onPopInvokedWithResult: (didPop, result) {
        if (didPop) {
          _didPop = true;
        } else if (_showEvaluation && !_isPreparingCsv && !_isSaving) {
          _backFromEvaluation();
        } else if (_showDownload && !_isSaving) {
          _backToReview();
        } else {
          _returnToUpload();
        }
      },
      child: Stack(
        children: [
          screen,
          if (_isPreparingCsv) ...[
            const ModalBarrier(dismissible: false, color: Color(0x33000000)),
            const Center(
              child: Card(
                child: Padding(
                  padding: EdgeInsets.all(28),
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      CircularProgressIndicator(color: Color(0xFF00858A)),
                      SizedBox(height: 16),
                      Text('Preparing your download…'),
                    ],
                  ),
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }
}
