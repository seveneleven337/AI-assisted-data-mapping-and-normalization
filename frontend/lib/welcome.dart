import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';

class WelcomeScreen extends StatelessWidget {
  const WelcomeScreen({super.key, this.onNormalize, this.onEvaluate});

  // We will connect these to the other screens later.
  final VoidCallback? onNormalize;
  final VoidCallback? onEvaluate;

  static const teal = Color(0xFF00858A);
  static const darkTeal = Color(0xFF00666D);
  static const textColor = Color(0xFF142B3A);
  static const mutedColor = Color(0xFF617583);
  static const borderColor = Color(0xFFDCE7EB);

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      body: SafeArea(
        child: LayoutBuilder(
          builder: (context, constraints) {
            final isSmallScreen = constraints.maxWidth < 760;
            // Use tighter spacing when the browser window is short.
            final compactHeight = constraints.maxHeight < 700;

            return Column(
              children: [
                _buildHeader(isSmallScreen),

                // On smaller screens, show navigation above the content.
                if (isSmallScreen)
                  Padding(
                    padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
                    child: Row(
                      children: [
                        Expanded(
                          child: _buildNavigationButton(
                            context: context,
                            label: 'Normalize data',
                            iconName: 'file_up_sidebar',
                            onPressed: onNormalize,
                          ),
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: _buildNavigationButton(
                            context: context,
                            label: 'Evaluate results',
                            iconName: 'list_checks',
                            onPressed: onEvaluate,
                          ),
                        ),
                      ],
                    ),
                  ),

                Expanded(
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      if (!isSmallScreen) _buildSidebar(context),

                      Expanded(
                        child: _buildContent(isSmallScreen, compactHeight),
                      ),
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
            onPressed: onNormalize,
          ),
          const SizedBox(height: 8),
          _buildNavigationButton(
            context: context,
            label: 'Evaluate results',
            iconName: 'list_checks',
            onPressed: onEvaluate,
          ),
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

  // Reusable navigation button.
  Widget _buildNavigationButton({
    required BuildContext context,
    required String label,
    required String iconName,
    VoidCallback? onPressed,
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
              style: _textStyle(13, color: mutedColor, weight: FontWeight.w600),
            ),
          ),
        ],
      ),
    );
  }

  // Main welcome content.
  Widget _buildContent(bool isSmallScreen, bool compactHeight) {
    final contentPadding = isSmallScreen || compactHeight ? 24.0 : 40.0;
    final sectionGap = compactHeight ? 20.0 : 40.0;
    return SingleChildScrollView(
      // Keep a clear gutter between the sidebar and the main content.
      padding: EdgeInsets.symmetric(horizontal: isSmallScreen ? 16 : 24),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          _buildWelcomeBanner(compactHeight),
          Padding(
            padding: EdgeInsets.all(contentPadding),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'GET STARTED',
                  style: _textStyle(12, color: teal, weight: FontWeight.w600),
                ),
                const SizedBox(height: 8),
                Text(
                  isSmallScreen
                      ? 'Use the menu above to choose what you would like to do.'
                      : 'Use the menu on the left to choose what you would like to do.',
                  style: _textStyle(14, color: mutedColor),
                ),
                SizedBox(height: sectionGap),
                _buildIntroduction(
                  title: 'Normalize data',
                  description:
                      'Upload a CSV file to standardize its fields and values.',
                ),
                SizedBox(height: sectionGap),
                _buildIntroduction(
                  title: 'Evaluate results',
                  description:
                      'After normalization, check mappings against the built-in HR reference.',
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  // Teal welcome banner.
  Widget _buildWelcomeBanner(bool compactHeight) {
    return LayoutBuilder(
      builder: (context, constraints) {
        final showIllustration = constraints.maxWidth >= 900;
        final bannerHeight = compactHeight ? 190.0 : 294.0;
        final illustrationWidth = 426.0 * bannerHeight / 294.0;

        return Container(
          // A minimum height lets larger text wrap without being clipped.
          constraints: BoxConstraints(minHeight: bannerHeight),
          clipBehavior: Clip.antiAlias,
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(16),
            gradient: const LinearGradient(
              colors: [Color(0xFFDCF5EF), Color(0xFFB9E7DF), Color(0xFF70CBC6)],
              stops: [0, 0.52, 1],
            ),
          ),
          child: Row(
            children: [
              Expanded(
                child: Padding(
                  padding: EdgeInsets.symmetric(
                    horizontal: showIllustration ? 48 : 24,
                    vertical: compactHeight ? 24 : 40,
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(
                        'WELCOME',
                        style: _textStyle(
                          12,
                          color: teal,
                          weight: FontWeight.w600,
                        ),
                      ),
                      const SizedBox(height: 8),
                      Text(
                        'Welcome to NormAlign',
                        style: _textStyle(
                          showIllustration ? 28 : 26,
                          weight: FontWeight.w700,
                        ),
                      ),
                      const SizedBox(height: 8),
                      Text(
                        'Bring consistency to your data.',
                        style: _textStyle(16, color: darkTeal),
                      ),
                    ],
                  ),
                ),
              ),
              if (showIllustration)
                SizedBox(
                  width: illustrationWidth,
                  height: bannerHeight,
                  child: FittedBox(
                    fit: BoxFit.contain,
                    child: SvgPicture.asset(
                      'assets/icons/welcome.svg',
                      width: 426,
                      height: 294,
                      fit: BoxFit.contain,
                      excludeFromSemantics: true,
                    ),
                  ),
                ),
            ],
          ),
        );
      },
    );
  }

  // Reusable heading and description.
  Widget _buildIntroduction({
    required String title,
    required String description,
  }) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(title, style: _textStyle(18, weight: FontWeight.w600)),
        const SizedBox(height: 6),
        Text(description, style: _textStyle(14, color: mutedColor)),
      ],
    );
  }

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
