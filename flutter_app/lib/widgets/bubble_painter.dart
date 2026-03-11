import 'package:flutter/material.dart';

import '../theme/app_colors.dart';

class BubblePainter extends CustomPainter {
  final TextSpan textSpan;
  final bool isPositive;

  BubblePainter(this.textSpan, {this.isPositive = true});

  @override
  void paint(Canvas canvas, Size size) {
    final textPainter = TextPainter(
      text: textSpan,
      textAlign: TextAlign.center,
      textDirection: TextDirection.ltr,
      maxLines: null,
    )..layout(maxWidth: size.width);

    final fillPaint = Paint()
      ..color = AppColors.containerColor.withValues(alpha: 0.92)
      ..style = PaintingStyle.fill;

    final borderPaint = Paint()
      ..color = (isPositive ? AppColors.accentGreen : AppColors.accentRed)
          .withValues(alpha: 0.28)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.2;

    final lineMetrics = textPainter.computeLineMetrics();
    if (lineMetrics.isEmpty) {
      return;
    }

    for (final line in lineMetrics) {
      final dx = (textPainter.width - line.width) / 2;

      final rect = RRect.fromRectAndRadius(
        Rect.fromLTWH(
          dx - 8,
          line.baseline - line.ascent - 4,
          line.width + 16,
          line.height + 8,
        ),
        const Radius.circular(14),
      );

      final shadowPaint = Paint()
        ..color = Colors.black.withValues(alpha: 0.25)
        ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 4);

      canvas.drawRRect(rect.shift(const Offset(0, 1)), shadowPaint);
      canvas.drawRRect(rect, fillPaint);
      canvas.drawRRect(rect, borderPaint);
    }

    textPainter.paint(canvas, Offset.zero);
  }

  @override
  bool shouldRepaint(covariant BubblePainter oldDelegate) {
    return oldDelegate.textSpan != textSpan ||
        oldDelegate.isPositive != isPositive;
  }
}
