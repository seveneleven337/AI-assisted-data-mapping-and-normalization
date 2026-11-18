import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'normalize_screen.dart';
import 'evaluation_upload_screen.dart';

enum AppSection { home, normalize, evaluate }

class AppNavigationScope extends InheritedWidget {
  const AppNavigationScope({
    super.key,
    required this.section,
    required this.navigate,
    required super.child,
    this.enabled = true,
  });
  final AppSection section;
  final Future<void> Function(AppSection) navigate;
  final bool enabled;
  static AppNavigationScope? of(BuildContext context) =>
      context.dependOnInheritedWidgetOfExactType<AppNavigationScope>();
  @override
  bool updateShouldNotify(AppNavigationScope oldWidget) =>
      section != oldWidget.section ||
      navigate != oldWidget.navigate ||
      enabled != oldWidget.enabled;
}

Future<bool> confirmSectionChange(
  BuildContext context,
  AppSection target, {
  required bool hasProgress,
  bool running = false,
}) async {
  if (!hasProgress) return true;
  final title = switch (target) {
    AppSection.home => 'Return to home?',
    AppSection.normalize => 'Switch to normalization?',
    AppSection.evaluate => 'Switch to evaluation?',
  };
  return await showDialog<bool>(
        context: context,
        builder: (dialogContext) => AlertDialog(
          title: Text(title),
          content: Text(
            'Your current progress and results will be cleared. Downloaded files stay unchanged.${running ? ' The backend may continue processing the current request.' : ''}',
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(dialogContext, false),
              child: const Text('Stay'),
            ),
            FilledButton(
              onPressed: () => Navigator.pop(dialogContext, true),
              child: Text(
                target == AppSection.home ? 'Return to home' : 'Switch',
              ),
            ),
          ],
        ),
      ) ??
      false;
}

// Called only after the route owner has confirmed leaving and released its guard.
void openAppSection(BuildContext context, AppSection target) {
  final navigator = Navigator.of(context);
  navigator.popUntil((route) => route.isFirst);
  if (target == AppSection.home) return;
  navigator.push<void>(
    MaterialPageRoute(
      builder: (_) => target == AppSection.normalize
          ? const NormalizeScreen()
          : const EvaluationUploadScreen(),
    ),
  );
}

class AppBrand extends StatelessWidget {
  const AppBrand({super.key});
  @override
  Widget build(BuildContext context) {
    final navigation = AppNavigationScope.of(context);
    return Semantics(
      button: true,
      label: 'NormAlign — return to home',
      child: Tooltip(
        message: 'Return to home',
        child: InkWell(
          key: const ValueKey('home-logo'),
          borderRadius: BorderRadius.circular(8),
          onTap: navigation?.enabled == false
              ? null
              : () {
                  navigation?.navigate(AppSection.home);
                },
          child: Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Image.asset(
                'assets/brand/normalign.png',
                width: 40,
                height: 40,
                excludeFromSemantics: true,
              ),
              const SizedBox(width: 10),
              const Text(
                'NormAlign',
                style: TextStyle(
                  fontFamily: 'Inter',
                  fontSize: 25,
                  fontWeight: FontWeight.w700,
                  color: Color(0xFF142B3A),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class AppNavigationLinks extends StatelessWidget {
  const AppNavigationLinks({super.key, this.horizontal = false});
  final bool horizontal;
  @override
  Widget build(BuildContext context) {
    final navigation = AppNavigationScope.of(context);
    Widget item(AppSection section, String label, String icon) {
      final selected = navigation?.section == section;
      return TextButton(
        key: ValueKey('nav-${section.name}'),
        onPressed: navigation?.enabled == false
            ? null
            : () {
                if (navigation != null && navigation.section != section) {
                  navigation.navigate(section);
                }
              },
        style: TextButton.styleFrom(
          backgroundColor: selected
              ? const Color(0xFFE8F5F3)
              : Colors.transparent,
          foregroundColor: const Color(0xFF00858A),
          alignment: Alignment.centerLeft,
          minimumSize: const Size(0, 48),
          padding: const EdgeInsets.all(12),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
        ),
        child: Row(
          children: [
            SvgPicture.asset('assets/icons/$icon.svg', width: 20, height: 20),
            const SizedBox(width: 10),
            Expanded(
              child: Text(
                label,
                style: TextStyle(
                  fontFamily: 'Inter',
                  fontSize: 13,
                  fontWeight: FontWeight.w600,
                  color: selected
                      ? const Color(0xFF00666D)
                      : const Color(0xFF617583),
                ),
              ),
            ),
          ],
        ),
      );
    }

    final normalize = item(
      AppSection.normalize,
      'Normalize data',
      'file_up_sidebar',
    );
    final evaluate = item(
      AppSection.evaluate,
      'Evaluate results',
      'list_checks',
    );
    return horizontal
        ? Row(
            children: [
              Expanded(child: normalize),
              const SizedBox(width: 8),
              Expanded(child: evaluate),
            ],
          )
        : Column(
            mainAxisSize: MainAxisSize.min,
            children: [normalize, const SizedBox(height: 8), evaluate],
          );
  }
}
