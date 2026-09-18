import 'package:flutter/material.dart';

import 'telegram_theme.dart';

class AppTextStyles {
  static TextStyle get bodyMedium => TextStyle(
    fontSize: 15,
    color: TelegramColors.night.primaryText,
    fontFamily: '.SF Pro Text',
  );

  static TextStyle get caption => TextStyle(
    fontSize: 13,
    color: TelegramColors.night.cellBackground,
    fontFamily: '.SF Pro Text',
    height: 1.25,
  );

  static const button = TextStyle(
    fontSize: 17,
    color: TelegramColors.iosBlue,
    fontWeight: FontWeight.w400,
  );
}
