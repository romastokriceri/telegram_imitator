import 'package:flutter/cupertino.dart';
import 'package:flutter/material.dart';

@immutable
class TelegramColors extends ThemeExtension<TelegramColors> {
  const TelegramColors({
    required this.primaryText,
    required this.secondaryText,
    required this.tertiaryText,
    required this.groupedBackground,
    required this.cellBackground,
    required this.separator,
    required this.softShadow,
    required this.joinBubble,
    required this.leaveBubble,
    required this.wallpaperGreen,
    required this.linkBlue,
    required this.barBackground,
    required this.sheetFill,
  });

  static const Color iosBlue = Color(0xFF007AFF);
  static const Color telegramBlue = Color(0xFF2481CC);
  static const Color destructive = Color(0xFFFF3B30);
  static const Color headerRed = Color(0xFFC45C5E);
  static const Color starGold = Color(0xFFE6A817);

  /// Vertical fill for iOS settings tint icons: same hue, slightly darker at the bottom.
  static LinearGradient iconBadgeGradient(Color color) {
    final hsl = HSLColor.fromColor(color);
    final bottom = hsl
        .withLightness((hsl.lightness - 0.12).clamp(0.0, 1.0))
        .withSaturation((hsl.saturation + 0.06).clamp(0.0, 1.0))
        .toColor();
    return LinearGradient(
      begin: Alignment.topCenter,
      end: Alignment.bottomCenter,
      colors: [color, bottom],
    );
  }

  final Color primaryText;
  final Color secondaryText;
  final Color tertiaryText;
  final Color groupedBackground;
  final Color cellBackground;
  final Color separator;
  final Color softShadow;
  final Color joinBubble;
  final Color leaveBubble;
  final Color wallpaperGreen;
  final Color linkBlue;
  final Color barBackground;
  final Color sheetFill;

  static const night = TelegramColors(
    primaryText: Color(0xFFFFFFFF),
    secondaryText: Color(0xFF8E8E93),
    tertiaryText: Color(0xFF636366),
    groupedBackground: Color(0xFF000000),
    cellBackground: Color(0xFF1C1C1E),
    separator: Color(0xFF3A3A3C),
    softShadow: Color(0x66000000),
    joinBubble: Color(0xFF3F6B50),
    leaveBubble: Color(0xFF3F6B50),
    wallpaperGreen: Color(0xFF000000),
    linkBlue: Color(0xFF5AC8FA),
    barBackground: Color(0xF21C1C1E),
    sheetFill: Color(0xCC1C1C1E),
  );

  static const day = TelegramColors(
    primaryText: Color(0xFF000000),
    secondaryText: Color(0xFF8E8E93),
    tertiaryText: Color(0xFFAEAEB2),
    groupedBackground: Color(0xFFF2F2F7),
    cellBackground: Color(0xFFFFFFFF),
    separator: Color(0xFFC6C6C8),
    softShadow: Color(0x14000000),
    joinBubble: Color(0xFF5A9E6F),
    leaveBubble: Color(0xFF5A9E6F),
    wallpaperGreen: Color(0xFFD5E6C4),
    linkBlue: Color(0xFF2481CC),
    barBackground: Color(0xF7F9F9F9),
    sheetFill: Color(0xF2F2F2F7),
  );

  @override
  TelegramColors copyWith({
    Color? primaryText,
    Color? secondaryText,
    Color? tertiaryText,
    Color? groupedBackground,
    Color? cellBackground,
    Color? separator,
    Color? softShadow,
    Color? joinBubble,
    Color? leaveBubble,
    Color? wallpaperGreen,
    Color? linkBlue,
    Color? barBackground,
    Color? sheetFill,
  }) {
    return TelegramColors(
      primaryText: primaryText ?? this.primaryText,
      secondaryText: secondaryText ?? this.secondaryText,
      tertiaryText: tertiaryText ?? this.tertiaryText,
      groupedBackground: groupedBackground ?? this.groupedBackground,
      cellBackground: cellBackground ?? this.cellBackground,
      separator: separator ?? this.separator,
      softShadow: softShadow ?? this.softShadow,
      joinBubble: joinBubble ?? this.joinBubble,
      leaveBubble: leaveBubble ?? this.leaveBubble,
      wallpaperGreen: wallpaperGreen ?? this.wallpaperGreen,
      linkBlue: linkBlue ?? this.linkBlue,
      barBackground: barBackground ?? this.barBackground,
      sheetFill: sheetFill ?? this.sheetFill,
    );
  }

  @override
  TelegramColors lerp(ThemeExtension<TelegramColors>? other, double t) {
    if (other is! TelegramColors) return this;
    return TelegramColors(
      primaryText: Color.lerp(primaryText, other.primaryText, t)!,
      secondaryText: Color.lerp(secondaryText, other.secondaryText, t)!,
      tertiaryText: Color.lerp(tertiaryText, other.tertiaryText, t)!,
      groupedBackground: Color.lerp(
        groupedBackground,
        other.groupedBackground,
        t,
      )!,
      cellBackground: Color.lerp(cellBackground, other.cellBackground, t)!,
      separator: Color.lerp(separator, other.separator, t)!,
      softShadow: Color.lerp(softShadow, other.softShadow, t)!,
      joinBubble: Color.lerp(joinBubble, other.joinBubble, t)!,
      leaveBubble: Color.lerp(leaveBubble, other.leaveBubble, t)!,
      wallpaperGreen: Color.lerp(wallpaperGreen, other.wallpaperGreen, t)!,
      linkBlue: Color.lerp(linkBlue, other.linkBlue, t)!,
      barBackground: Color.lerp(barBackground, other.barBackground, t)!,
      sheetFill: Color.lerp(sheetFill, other.sheetFill, t)!,
    );
  }
}

extension TelegramThemeX on BuildContext {
  TelegramColors get tg =>
      Theme.of(this).extension<TelegramColors>() ?? TelegramColors.night;
}

class TelegramTheme {
  static ThemeData of({required bool dark}) {
    final palette = dark ? TelegramColors.night : TelegramColors.day;
    final brightness = dark ? Brightness.dark : Brightness.light;
    final textTheme = TextTheme(
      bodyLarge: TextStyle(
        fontSize: 17,
        color: palette.primaryText,
        fontWeight: FontWeight.w400,
      ),
      bodyMedium: TextStyle(fontSize: 15, color: palette.primaryText),
      bodySmall: TextStyle(fontSize: 13, color: palette.secondaryText),
      titleMedium: TextStyle(
        fontSize: 17,
        fontWeight: FontWeight.w600,
        color: palette.primaryText,
      ),
      labelMedium: TextStyle(
        fontSize: 13,
        fontWeight: FontWeight.w600,
        color: palette.secondaryText,
      ),
      labelSmall: TextStyle(
        fontSize: 11,
        fontWeight: FontWeight.w600,
        color: palette.secondaryText,
      ),
    );

    return ThemeData(
      useMaterial3: false,
      brightness: brightness,
      scaffoldBackgroundColor: palette.groupedBackground,
      canvasColor: palette.groupedBackground,
      splashFactory: NoSplash.splashFactory,
      highlightColor: const Color(0x14007AFF),
      colorScheme: ColorScheme(
        brightness: brightness,
        primary: TelegramColors.iosBlue,
        onPrimary: Colors.white,
        secondary: TelegramColors.telegramBlue,
        onSecondary: Colors.white,
        error: TelegramColors.destructive,
        onError: Colors.white,
        surface: palette.cellBackground,
        onSurface: palette.primaryText,
      ),
      textTheme: textTheme,
      extensions: [palette],
      cupertinoOverrideTheme: CupertinoThemeData(
        brightness: brightness,
        primaryColor: TelegramColors.iosBlue,
        barBackgroundColor: palette.barBackground,
        scaffoldBackgroundColor: palette.groupedBackground,
        textTheme: CupertinoTextThemeData(
          primaryColor: TelegramColors.iosBlue,
          textStyle: TextStyle(
            fontFamily: '.SF Pro Text',
            fontSize: 17,
            color: palette.primaryText,
          ),
        ),
      ),
      dividerColor: palette.separator,
      appBarTheme: AppBarTheme(
        elevation: 0,
        backgroundColor: palette.barBackground,
        foregroundColor: TelegramColors.iosBlue,
        titleTextStyle: TextStyle(
          color: palette.primaryText,
          fontSize: 17,
          fontWeight: FontWeight.w600,
        ),
        iconTheme: const IconThemeData(color: TelegramColors.iosBlue),
      ),
    );
  }
}
