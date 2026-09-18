import 'package:flutter/material.dart';

import '../theme/telegram_theme.dart';

class StubPage extends StatelessWidget {
  const StubPage({super.key, required this.title, required this.message});

  final String title;
  final String message;

  @override
  Widget build(BuildContext context) {
    final colors = context.tg;
    return Scaffold(
      backgroundColor: colors.groupedBackground,
      appBar: AppBar(
        backgroundColor: colors.groupedBackground,
        leading: const BackButton(color: TelegramColors.iosBlue),
        title: Text(title),
        centerTitle: true,
      ),
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(32),
          child: Text(
            message,
            textAlign: TextAlign.center,
            style: TextStyle(
              color: colors.secondaryText,
              fontSize: 16,
              height: 1.35,
            ),
          ),
        ),
      ),
    );
  }
}
