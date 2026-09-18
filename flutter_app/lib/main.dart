import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:intl/date_symbol_data_local.dart';

import 'app_scope.dart';
import 'screens/channel_profile_page.dart';
import 'theme/telegram_theme.dart';
import 'widgets/phone_shell.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  SemanticsBinding.instance.ensureSemantics();
  await Future.wait([
    initializeDateFormatting('ru'),
    initializeDateFormatting('en'),
  ]);
  runApp(const TelegramImitatorApp());
}

class TelegramImitatorApp extends StatefulWidget {
  const TelegramImitatorApp({super.key});

  @override
  State<TelegramImitatorApp> createState() => _TelegramImitatorAppState();
}

class _TelegramImitatorAppState extends State<TelegramImitatorApp> {
  final AppController controller = AppController();

  @override
  void initState() {
    super.initState();
    if (!WidgetsBinding.instance.runtimeType.toString().contains('Test')) {
      unawaited(controller.refresh());
    }
  }

  @override
  void dispose() {
    controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AppScope(
      controller: controller,
      child: AnimatedBuilder(
        animation: controller,
        builder: (context, _) {
          return MaterialApp(
            title: 'Telegram',
            debugShowCheckedModeBanner: false,
            theme: TelegramTheme.of(dark: false),
            darkTheme: TelegramTheme.of(dark: true),
            themeMode: controller.dark ? ThemeMode.dark : ThemeMode.light,
            locale: controller.locale,
            supportedLocales: const [Locale('ru'), Locale('en')],
            localizationsDelegates: const [
              GlobalMaterialLocalizations.delegate,
              GlobalWidgetsLocalizations.delegate,
              GlobalCupertinoLocalizations.delegate,
            ],
            builder: (context, child) {
              return PhoneShell(child: child ?? const SizedBox.shrink());
            },
            home: const ChannelProfilePage(),
          );
        },
      ),
    );
  }
}
