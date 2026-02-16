import 'package:flutter_test/flutter_test.dart';
import 'package:telegram_channel_analytics/main.dart';

void main() {
  testWidgets('Users list is shown on app start', (WidgetTester tester) async {
    await tester.pumpWidget(const MyApp());
    expect(find.text('Список користувачів'), findsOneWidget);
  });
}
