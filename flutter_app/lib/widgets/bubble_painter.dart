import 'dart:math' as math;

import 'package:flutter/material.dart';

/// Per-line service capsules: Telegram Desktop `msgServicePadding`
/// ~12h / 3–4v, radius = half of that line's height.
class ServiceMessageChip extends StatelessWidget {
  const ServiceMessageChip({
    super.key,
    required this.text,
    required this.color,
    this.maxWidth = 280,
  });

  final TextSpan text;
  final Color color;
  final double maxWidth;

  @override
  Widget build(BuildContext context) {
    return LayoutBuilder(
      builder: (context, constraints) {
        final width = math.min(maxWidth, constraints.maxWidth);
        return CustomPaint(
          painter: _ServiceChipPainter(
            text: text,
            color: color,
            maxWidth: width,
          ),
          child: Opacity(
            opacity: 0,
            child: ConstrainedBox(
              constraints: BoxConstraints(maxWidth: width),
              child: Padding(
                padding: const EdgeInsets.symmetric(
                  horizontal: 12,
                  vertical: 3.5,
                ),
                child: Text.rich(text, textAlign: TextAlign.center),
              ),
            ),
          ),
        );
      },
    );
  }
}

class _ServiceChipPainter extends CustomPainter {
  _ServiceChipPainter({
    required this.text,
    required this.color,
    required this.maxWidth,
  });

  final TextSpan text;
  final Color color;
  final double maxWidth;

  static const _padH = 12.0;
  static const _padV = 3.5;

  @override
  void paint(Canvas canvas, Size size) {
    final painter = TextPainter(
      text: text,
      textAlign: TextAlign.center,
      textDirection: TextDirection.ltr,
    )..layout(maxWidth: math.max(8, maxWidth - _padH * 2));

    final metrics = painter.computeLineMetrics();
    if (metrics.isEmpty) return;

    final paint = Paint()..color = color;
    const textTop = _padV;
    final textLeft = (size.width - painter.width) / 2;

    for (final line in metrics) {
      final chipW = line.width + _padH * 2;
      final chipH = line.height + _padV * 2;
      final left = (size.width - chipW) / 2;
      final top = textTop + line.baseline - line.ascent - _padV;
      canvas.drawRRect(
        RRect.fromLTRBR(
          left,
          top,
          left + chipW,
          top + chipH,
          Radius.circular(chipH / 2),
        ),
        paint,
      );
    }

    painter.paint(canvas, Offset(textLeft, textTop));
  }

  @override
  bool shouldRepaint(covariant _ServiceChipPainter oldDelegate) {
    return oldDelegate.color != color ||
        oldDelegate.text != text ||
        oldDelegate.maxWidth != maxWidth;
  }
}

class BubblePainter extends CustomPainter {
  BubblePainter(this.textSpan, {required this.isPositive, required this.color});

  final TextSpan textSpan;
  final bool isPositive;
  final Color color;

  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()..color = color;
    final radius = math.min(13.0, size.height / 2);
    canvas.drawRRect(
      RRect.fromLTRBR(0, 0, size.width, size.height, Radius.circular(radius)),
      paint,
    );
  }

  @override
  bool shouldRepaint(covariant BubblePainter oldDelegate) {
    return oldDelegate.color != color || oldDelegate.textSpan != textSpan;
  }
}
