import 'package:flutter/material.dart';

import 'telegram_theme.dart';

/// Night-palette aliases for leftover call sites.
class AppColors {
  static Color get black => TelegramColors.night.primaryText;
  static Color get darkGray => TelegramColors.night.secondaryText;
  static Color get borderGray => TelegramColors.night.separator;
  static Color get white => TelegramColors.night.cellBackground;
  static const blue = TelegramColors.iosBlue;
  static Color get lightBlue => TelegramColors.night.linkBlue;
  static Color get containerColor => TelegramColors.night.joinBubble;
}
