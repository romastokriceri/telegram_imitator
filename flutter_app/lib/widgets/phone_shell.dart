import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

class PhoneShell extends StatelessWidget {
  const PhoneShell({super.key, required this.child});

  final Widget child;

  static bool get isDesktop {
    if (kIsWeb) return true;
    return defaultTargetPlatform == TargetPlatform.windows ||
        defaultTargetPlatform == TargetPlatform.linux ||
        defaultTargetPlatform == TargetPlatform.macOS;
  }

  @override
  Widget build(BuildContext context) {
    if (!isDesktop) {
      return child;
    }

    return ColoredBox(
      color: const Color(0xFF111113),
      child: Center(
        child: FittedBox(
          child: Container(
            width: 390,
            height: 844,
            decoration: BoxDecoration(
              color: Colors.black,
              borderRadius: BorderRadius.circular(46),
              border: Border.all(color: const Color(0xFF2C2C2E), width: 10),
            ),
            child: ClipRRect(
              borderRadius: BorderRadius.circular(36),
              child: child,
            ),
          ),
        ),
      ),
    );
  }
}
