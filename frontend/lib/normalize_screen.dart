import 'dart:async';
import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:file_selector/file_selector.dart';
import 'package:http/http.dart' as http;
import 'analysis_flow.dart';
import 'api_service.dart';

// Loads upload settings and starts one analysis with the selected CSV.
class NormalizeScreen extends StatefulWidget {
  const NormalizeScreen({
    super.key,
    this.pickFile,
    this.settingsClientFactory,
    this.analysisApi,
  });

  // Normally uses the system file picker. A callback also allows offline checks.
  final Future<XFile?> Function()? pickFile;
  // Optional injections allow checks without sending any data to Gemini.
  final http.Client Function()? settingsClientFactory;
  final AnalysisApi? analysisApi;

  @override
  State<NormalizeScreen> createState() => _NormalizeScreenState();
}

class _NormalizeScreenState extends State<NormalizeScreen> {
  // This changes when the user chooses an item in the dropdown.
  String _selectedDomain = 'none';
  XFile? _selectedFile;
  int? _fileSize;
  bool _isChoosingFile = false;
  bool _runIsOpen = false;
  bool _loadingSettings = false;
  int? _maxFileBytes;
  List<String> _domains = const [];
  String? _settingsError;

  static const _apiBaseUrl = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: 'http://localhost:8000',
  );

  bool get _settingsReady =>
      !_loadingSettings && _settingsError == null && _maxFileBytes != null;
  bool get _canChooseFile => _settingsReady && !_isChoosingFile && !_runIsOpen;
  bool get _canAnalyze =>
      _canChooseFile && _selectedFile != null && _fileSize != null;
  String get _limitLabel {
    final limit = _maxFileBytes;
    if (limit == null) return 'Upload limit unavailable';
    if (limit % (1024 * 1024) == 0) return '${limit ~/ (1024 * 1024)} MB';
    return '$limit bytes';
  }

  @override
  void initState() {
    super.initState();
    _loadSettings();
  }

  Future<void> _loadSettings() async {
    if (_loadingSettings || _runIsOpen) return;
    setState(() {
      _loadingSettings = true;
      _settingsError = null;
    });
    final client = widget.settingsClientFactory?.call() ?? http.Client();
    try {
      final base = Uri.parse(_apiBaseUrl.trim());
      if (!['http', 'https'].contains(base.scheme) ||
          base.host.isEmpty ||
          base.userInfo.isNotEmpty ||
          base.hasQuery ||
          base.hasFragment) {
        throw const FormatException(
          'The backend address is not configured correctly.',
        );
      }
      final url = base.replace(
        path: '${base.path.replaceFirst(RegExp(r'/+$'), '')}/settings',
      );
      final response = await client
          .get(url, headers: {'Accept': 'application/json'})
          .timeout(const Duration(seconds: 15));
      final dynamic body;
      try {
        body = jsonDecode(utf8.decode(response.bodyBytes));
      } on FormatException {
        throw const FormatException(
          'The backend returned unreadable upload settings.',
        );
      }
      if (response.statusCode < 200 ||
          response.statusCode >= 300 ||
          body is! Map ||
          body['status'] != true) {
        final message = body is Map ? body['message'] : null;
        throw FormatException(
          message is String && message.trim().isNotEmpty
              ? message
              : 'Could not load upload settings. Please try again.',
        );
      }
      final data = body['data'];
      final limit = data is Map ? data['max_file_size_bytes'] : null;
      final domains = data is Map ? data['domains'] : null;
      if (limit is! int ||
          limit <= 0 ||
          domains is! List ||
          domains.any((item) => item is! String || item.trim().isEmpty)) {
        throw const FormatException(
          'The backend returned incomplete upload settings.',
        );
      }
      if (!mounted) return;
      setState(() {
        _maxFileBytes = limit;
        _domains = domains
            .cast<String>()
            .where((domain) => domain != 'none')
            .toSet()
            .toList();
        if (!_domains.contains(_selectedDomain)) _selectedDomain = 'none';
      });
    } on TimeoutException {
      if (mounted) {
        setState(
          () => _settingsError =
              'The backend is taking too long to respond. Please try again.',
        );
      }
    } on FormatException catch (error) {
      if (mounted) setState(() => _settingsError = error.message);
    } catch (_) {
      if (mounted) {
        setState(
          () => _settingsError =
              'Could not reach the backend. Check that it is running, then try again.',
        );
      }
    } finally {
      client.close();
      if (mounted) setState(() => _loadingSettings = false);
    }
  }

  Future<void> _startAnalysis() async {
    if (!_canAnalyze) return;
    final file = _selectedFile!;
    final size = _fileSize!;
    final domain = _selectedDomain == 'none' ? null : _selectedDomain;
    ScaffoldMessenger.of(context).hideCurrentSnackBar();
    setState(() => _runIsOpen = true);
    try {
      await Navigator.of(context).push<void>(
        MaterialPageRoute<void>(
          builder: (_) => AnalysisFlowScreen(
            file: file,
            fileSize: size,
            domain: domain,
            api: widget.analysisApi,
          ),
        ),
      );
    } finally {
      if (mounted) {
        setState(() {
          _runIsOpen = false;
          _selectedFile = null;
          _fileSize = null;
          _selectedDomain = 'none';
        });
      }
    }
  }

  static const teal = Color(0xFF00858A);
  static const darkTeal = Color(0xFF00666D);
  static const textColor = Color(0xFF142B3A);
  static const mutedColor = Color(0xFF617583);
  static const borderColor = Color(0xFFDCE7EB);
  static const tintColor = Color(0xFFE8F5F3);
  static const backgroundColor = Color(0xFFEEF5F5);

  void _showMessage(String message) {
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(SnackBar(content: Text(message)));
  }

  Future<void> _chooseFile() async {
    if (!_canChooseFile) return;
    setState(() => _isChoosingFile = true);
    try {
      final file =
          await (widget.pickFile?.call() ??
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
      // Cancelling leaves any previously selected file unchanged.
      if (!mounted || file == null) return;
      if (!file.name.toLowerCase().endsWith('.csv')) {
        _showMessage('Please choose a file with a .csv extension.');
        return;
      }
      final bytes = await file.length();
      if (!mounted) return;
      if (bytes <= 0) {
        _showMessage('This file is empty. Choose a CSV file with data.');
        return;
      }
      if (bytes > _maxFileBytes!) {
        _showMessage(
          'The file exceeds $_limitLabel. Please choose a smaller file.',
        );
        return;
      }
      // Check a small part can be read, without loading the whole file.
      // The backend validates the complete CSV structure.
      final sampleSize = bytes < 1024 ? bytes : 1024;
      var bytesRead = 0;
      await for (final chunk in file.openRead(0, sampleSize)) {
        bytesRead += chunk.length;
      }
      if (!mounted) return;
      if (bytesRead != sampleSize) {
        _showMessage('The file could not be read. Please select it again.');
        return;
      }
      // Only replace the old selection after the checks have passed.
      ScaffoldMessenger.of(context).hideCurrentSnackBar();
      setState(() {
        _selectedFile = file;
        _fileSize = bytes;
      });
    } catch (_) {
      if (mounted) {
        _showMessage('The file could not be opened. Please try again.');
      }
    } finally {
      if (mounted) setState(() => _isChoosingFile = false);
    }
  }

  void _removeFile() {
    if (_isChoosingFile || _runIsOpen) return;
    ScaffoldMessenger.of(context).hideCurrentSnackBar();
    setState(() {
      _selectedFile = null;
      _fileSize = null;
    });
  }

  String _formatFileSize(int bytes) {
    if (bytes >= 1024 * 1024) {
      return '${(bytes / (1024 * 1024)).toStringAsFixed(2)} MB';
    }
    if (bytes >= 1024) return '${(bytes / 1024).toStringAsFixed(1)} KB';
    return '$bytes bytes';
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
                        Expanded(
                          child: _buildNavigationButton(
                            context: context,
                            label: 'Normalize data',
                            iconName: 'file_up_sidebar',
                            selected: true,
                            onPressed: () {},
                          ),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: _buildNavigationButton(
                            context: context,
                            label: 'Evaluate results',
                            iconName: 'list_checks',
                            onPressed: () => _showMessage(
                              'Normalize your CSV first, then choose Evaluate this result on the review screen.',
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                Expanded(
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      if (!smallScreen) _buildSidebar(context),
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

  // Header: original logo, project name and description.
  Widget _buildHeader(bool isSmallScreen) {
    return Padding(
      padding: EdgeInsets.symmetric(
        horizontal: isSmallScreen ? 20 : 30,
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
          if (!isSmallScreen) ...[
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

  // Sidebar for wider screens.
  Widget _buildSidebar(BuildContext context) {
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
          _buildNavigationButton(
            context: context,
            label: 'Normalize data',
            iconName: 'file_up_sidebar',
            onPressed: () {},
            selected: true,
          ),
          const SizedBox(height: 8),
          _buildNavigationButton(
            context: context,
            label: 'Evaluate results',
            iconName: 'list_checks',
            onPressed: () => _showMessage(
              'Normalize your CSV first, then choose Evaluate this result on the review screen.',
            ),
          ),
          const Spacer(),
          const Divider(color: borderColor),
          const SizedBox(height: 8),
          Text(
            _settingsReady
                ? 'One CSV file at a time.\nUp to $_limitLabel.'
                : 'One CSV file at a time.',
            style: _textStyle(12, color: mutedColor),
          ),
        ],
      ),
    );
  }

  // Reusable navigation button.
  Widget _buildNavigationButton({
    required BuildContext context,
    required String label,
    required String iconName,
    VoidCallback? onPressed,
    bool selected = false,
  }) {
    return TextButton(
      onPressed: () {
        if (onPressed != null) {
          onPressed();
        } else {
          ScaffoldMessenger.of(context)
            ..hideCurrentSnackBar()
            ..showSnackBar(
              SnackBar(content: Text('$label screen is not connected yet.')),
            );
        }
      },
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

  // Use less vertical space on a laptop, without shrinking the text.
  // Scrolling remains available for narrow windows or enlarged text.
  Widget _buildContent(bool smallScreen) {
    return LayoutBuilder(
      builder: (context, constraints) {
        final compact = constraints.maxHeight < 700;
        return ColoredBox(
          color: backgroundColor,
          child: SingleChildScrollView(
            padding: EdgeInsets.symmetric(
              horizontal: smallScreen ? 16 : 24,
              vertical: compact
                  ? 8
                  : smallScreen
                  ? 16
                  : 24,
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                _buildProgress(),
                SizedBox(height: compact ? 6 : 16),
                Text(
                  'Normalize data',
                  style: _textStyle(
                    smallScreen ? 26 : 28,
                    weight: FontWeight.w700,
                  ),
                ),
                SizedBox(height: compact ? 4 : 8),
                Text(
                  'Choose a file and an optional domain to get started.',
                  style: _textStyle(14, color: mutedColor),
                ),
                SizedBox(height: compact ? 8 : 24),
                Container(
                  width: double.infinity,
                  padding: EdgeInsets.all(
                    compact
                        ? 12
                        : smallScreen
                        ? 16
                        : 24,
                  ),
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(16),
                    border: Border.all(color: borderColor),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      _buildUploadArea(compact),
                      SizedBox(height: compact ? 8 : 20),
                      if (_loadingSettings || _settingsError != null) ...[
                        _buildSettingsNotice(),
                        SizedBox(height: compact ? 8 : 20),
                      ],
                      _buildDomainSelector(compact),
                      SizedBox(height: compact ? 8 : 20),
                      _buildActions(),
                    ],
                  ),
                ),
              ],
            ),
          ),
        );
      },
    );
  }

  Widget _buildProgress() {
    const steps = ['Upload', 'Processing', 'Review', 'Download'];
    return Semantics(
      label: 'Step 1 of 4: Upload',
      child: ExcludeSemantics(
        // Wrap keeps every step visible on smaller screens.
        child: Wrap(
          spacing: 18,
          runSpacing: 12,
          crossAxisAlignment: WrapCrossAlignment.center,
          children: List.generate(steps.length, (index) {
            final current = index == 0;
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
                    color: current ? teal : const Color(0xFFE1EBED),
                  ),
                  child: Text(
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

  Widget _buildUploadArea(bool compact) {
    // Preserve the centered layout at every window size.
    return CustomPaint(
      foregroundPainter: _DashedBorder(),
      child: Padding(
        padding: EdgeInsets.symmetric(
          horizontal: 20,
          vertical: compact ? 6 : 24,
        ),
        child: Column(
          children: [
            _buildUploadIcon(compact: compact),
            SizedBox(height: compact ? 4 : 12),
            _buildFileName(centered: true),
            SizedBox(height: compact ? 2 : 4),
            Text(
              _fileSize == null
                  ? 'Select a file from your computer'
                  : '${_formatFileSize(_fileSize!)} · Selected',
              textAlign: TextAlign.center,
              style: _textStyle(12, color: mutedColor),
            ),
            SizedBox(height: compact ? 6 : 12),
            _buildFileButtons(),
            SizedBox(height: compact ? 4 : 12),
            _buildFileLimit(),
          ],
        ),
      ),
    );
  }

  Widget _buildUploadIcon({bool compact = false}) => Container(
    width: compact ? 32 : 48,
    height: compact ? 32 : 48,
    decoration: BoxDecoration(
      color: tintColor,
      borderRadius: BorderRadius.circular(12),
    ),
    child: Center(
      child: SvgPicture.asset(
        _selectedFile == null
            ? 'assets/icons/file_up.svg'
            : 'assets/icons/file_spreadsheet.svg',
        width: 24,
        height: 24,
        excludeFromSemantics: true,
      ),
    ),
  );

  Widget _buildFileName({bool centered = false}) => Tooltip(
    message: _selectedFile?.name ?? 'Choose a CSV file',
    child: Text(
      _selectedFile?.name ?? 'Choose a CSV file',
      maxLines: 1,
      overflow: TextOverflow.ellipsis,
      textAlign: centered ? TextAlign.center : TextAlign.start,
      style: _textStyle(16, weight: FontWeight.w600),
    ),
  );

  Widget _buildFileButtons() => Row(
    mainAxisSize: MainAxisSize.min,
    children: [
      FilledButton(
        onPressed: _canChooseFile ? _chooseFile : null,
        style: _buttonStyle(),
        child: Text(
          _isChoosingFile
              ? 'Selecting…'
              : _selectedFile == null
              ? 'Choose CSV file'
              : 'Change file',
        ),
      ),
      if (_selectedFile != null) ...[
        const SizedBox(width: 8),
        IconButton(
          tooltip: 'Remove file',
          onPressed: _canChooseFile ? _removeFile : null,
          color: mutedColor,
          icon: const Icon(Icons.close, size: 20),
        ),
      ],
    ],
  );

  Widget _buildFileLimit() => Text(
    _loadingSettings
        ? 'Loading upload limit…'
        : 'Maximum file size: $_limitLabel',
    textAlign: TextAlign.center,
    style: _textStyle(
      11,
      color: const Color(0xFF49616F),
      weight: FontWeight.w600,
    ),
  );

  Widget _buildSettingsNotice() {
    return Semantics(
      liveRegion: true,
      child: Row(
        children: [
          if (_loadingSettings)
            const SizedBox(
              width: 16,
              height: 16,
              child: CircularProgressIndicator(strokeWidth: 2, color: teal),
            )
          else
            const Icon(Icons.error_outline, size: 20, color: Color(0xFFB42318)),
          const SizedBox(width: 10),
          Expanded(
            child: Text(
              _loadingSettings ? 'Loading upload settings…' : _settingsError!,
              style: _textStyle(
                12,
                color: _loadingSettings ? mutedColor : const Color(0xFFB42318),
              ),
            ),
          ),
          if (!_loadingSettings)
            TextButton(
              onPressed: _loadSettings,
              child: const Text('Try again'),
            ),
        ],
      ),
    );
  }

  Widget _buildDomainSelector(bool compact) {
    final hasDomain = _selectedDomain != 'none';
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(
          'Domain (optional)',
          style: _textStyle(14, weight: FontWeight.w600),
        ),
        SizedBox(height: compact ? 6 : 8),
        DropdownButtonFormField<String>(
          value: _selectedDomain,
          isExpanded: true,
          style: _textStyle(14),
          dropdownColor: Colors.white,
          icon: SvgPicture.asset(
            'assets/icons/chevron_down.svg',
            width: 18,
            height: 18,
            excludeFromSemantics: true,
          ),
          decoration: InputDecoration(
            isDense: true,
            filled: true,
            fillColor: Colors.white,
            contentPadding: const EdgeInsets.symmetric(
              horizontal: 16,
              vertical: 13,
            ),
            enabledBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(8),
              borderSide: const BorderSide(color: Color(0xFFB8CDD1)),
            ),
            focusedBorder: OutlineInputBorder(
              borderRadius: BorderRadius.circular(8),
              borderSide: const BorderSide(color: teal, width: 2),
            ),
          ),
          items: [
            const DropdownMenuItem(
              value: 'none',
              child: Text('No domain selected'),
            ),
            for (final domain in _domains)
              DropdownMenuItem(
                value: domain,
                child: Text(domain == 'hr' ? 'Human resources (HR)' : domain),
              ),
          ],
          onChanged: !_canChooseFile
              ? null
              : (value) {
                  if (value != null) setState(() => _selectedDomain = value);
                },
        ),
        SizedBox(height: compact ? 6 : 8),
        Semantics(
          liveRegion: true,
          child: Container(
            padding: EdgeInsets.symmetric(
              horizontal: 12,
              vertical: compact ? 6 : 8,
            ),
            decoration: BoxDecoration(
              color: hasDomain ? tintColor : const Color(0xFFFFF7E8),
              borderRadius: BorderRadius.circular(8),
            ),
            child: Text(
              hasDomain
                  ? 'Domain knowledge helps the AI understand your field names.'
                  : 'Without a domain, suggestions may be less accurate.',
              style: _textStyle(
                12,
                color: hasDomain ? darkTeal : const Color(0xFF80570B),
              ),
            ),
          ),
        ),
      ],
    );
  }

  Widget _buildActions() {
    return LayoutBuilder(
      builder: (context, constraints) {
        final hint = Text(
          !_settingsReady
              ? 'Upload settings must load before you can continue.'
              : _isChoosingFile
              ? 'Selecting your file…'
              : _selectedFile == null
              ? 'Choose a file to continue.'
              : 'Your file is selected.',
          style: _textStyle(12, color: mutedColor),
        );
        final button = FilledButton(
          onPressed: _canAnalyze ? _startAnalysis : null,
          style: _buttonStyle(),
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Text('Normalize data'),
              const SizedBox(width: 8),
              SvgPicture.asset(
                !_canAnalyze
                    ? 'assets/icons/arrow_right_disabled.svg'
                    : 'assets/icons/arrow_right.svg',
                width: 15,
                height: 15,
                excludeFromSemantics: true,
              ),
            ],
          ),
        );
        if (constraints.maxWidth < 500) {
          return Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [hint, const SizedBox(height: 12), button],
          );
        }
        return Row(
          children: [
            Expanded(child: hint),
            const SizedBox(width: 16),
            button,
          ],
        );
      },
    );
  }

  ButtonStyle _buttonStyle() => FilledButton.styleFrom(
    backgroundColor: teal,
    foregroundColor: Colors.white,
    disabledBackgroundColor: const Color(0xFFE5ECEF),
    disabledForegroundColor: const Color(0xFF7B8D98),
    minimumSize: const Size(0, 44),
    padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 12),
    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
    textStyle: _textStyle(13, weight: FontWeight.w600),
  );

  // Footer.
  Widget _buildFooter() {
    return Padding(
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
  }

  // Shared text styling.
  TextStyle _textStyle(
    double size, {
    Color color = textColor,
    FontWeight weight = FontWeight.w400,
  }) {
    return TextStyle(
      fontFamily: 'Inter',
      fontSize: size,
      color: color,
      fontWeight: weight,
      height: 1.4,
    );
  }
}

// Draws the dashed border around the upload area.
class _DashedBorder extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final path = Path()
      ..addRRect(
        RRect.fromRectAndRadius(
          (Offset.zero & size).deflate(0.5),
          const Radius.circular(16),
        ),
      );
    final paint = Paint()
      ..color = const Color(0xFFB5D7D8)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1;
    for (final metric in path.computeMetrics()) {
      for (double start = 0; start < metric.length; start += 8) {
        canvas.drawPath(
          metric.extractPath(start, (start + 4).clamp(0, metric.length)),
          paint,
        );
      }
    }
  }

  @override
  bool shouldRepaint(covariant _DashedBorder oldDelegate) => false;
}
