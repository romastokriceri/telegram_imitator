import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:intl/date_symbol_data_local.dart';
import 'package:telegram_imitator/main.dart';

Future<void> _pumpApp(WidgetTester tester) async {
  await tester.pumpWidget(const TelegramImitatorApp());
  await tester.pump();
  await tester.pump(const Duration(milliseconds: 400));
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  setUpAll(() async {
    await Future.wait([
      initializeDateFormatting('ru'),
      initializeDateFormatting('en'),
    ]);
  });

  testWidgets('channel profile opens', (tester) async {
    await _pumpApp(tester);
    expect(find.text('VALERIY LONG/SHORT'), findsOneWidget);
    expect(find.text('Изменить'), findsOneWidget);
    expect(find.text('Администраторы'), findsOneWidget);
  });

  testWidgets('walk edit invites and recent actions', (tester) async {
    await _pumpApp(tester);

    await tester.tap(find.text('Изменить'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 400));
    expect(find.text('Пригласительные ссылки'), findsOneWidget);

    await tester.tap(find.text('Пригласительные ссылки'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 400));
    expect(find.text('Копировать'), findsWidgets);
    expect(find.textContaining('присоединились'), findsWidgets);

    await tester.tap(find.byType(BackButton));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 400));

    final recent = find.text('Недавние действия');
    await tester.scrollUntilVisible(
      recent,
      400,
      scrollable: find.byType(Scrollable).last,
    );
    await tester.ensureVisible(recent);
    await tester.pump();
    await tester.tap(recent);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 400));
    expect(find.text('Все действия'), findsOneWidget);
    expect(find.text('Настройки'), findsOneWidget);
    expect(find.byType(RichText), findsWidgets);
  });

  testWidgets('double tap last channel setting toggles theme', (tester) async {
    await _pumpApp(tester);

    await tester.tap(find.text('Изменить'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 400));

    final affiliate = find.text('Партнёрские программы');
    await tester.scrollUntilVisible(
      affiliate,
      400,
      scrollable: find.byType(Scrollable).last,
    );
    await tester.pump();

    expect(
      tester.widget<MaterialApp>(find.byType(MaterialApp)).themeMode,
      ThemeMode.dark,
    );

    await tester.tap(affiliate);
    await tester.pump(const Duration(milliseconds: 50));
    await tester.tap(affiliate);
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 400));

    expect(
      tester.widget<MaterialApp>(find.byType(MaterialApp)).themeMode,
      ThemeMode.light,
    );
    expect(find.text('Не подключено.'), findsNothing);
  });

  testWidgets('swipe deletes a subscriber locally', (tester) async {
    await _pumpApp(tester);

    await tester.tap(find.text('Подписчики'));
    await tester.pump();
    await tester.pump(const Duration(milliseconds: 400));

    final name = find.text('Jorge Valentine');
    await tester.scrollUntilVisible(
      name,
      300,
      scrollable: find.byType(Scrollable).last,
    );
    await tester.pump();
    expect(name, findsOneWidget);

    await tester.drag(name, const Offset(-400, 0));
    await tester.pumpAndSettle();
    expect(find.text('Jorge Valentine'), findsNothing);
  });
}
