import 'package:flutter/cupertino.dart';
import 'package:provider/provider.dart';

import 'providers/users_provider.dart';
import 'theme/app_colors.dart';
import 'screens/users_list_page.dart';

Future<void> main() async {
  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return ChangeNotifierProvider(
      create: (_) => UsersProvider(),
      child: const CupertinoApp(
        title: 'Telegram Imitator',
        theme: CupertinoThemeData(
          brightness: Brightness.dark,
          primaryColor: AppColors.blue,
          scaffoldBackgroundColor: AppColors.black,
          barBackgroundColor: AppColors.darkGray,
        ),
        home: UsersListPage(),
      ),
    );
  }
}
