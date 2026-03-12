// main.dart
import 'package:flutter/material.dart';
import 'package:flutter/cupertino.dart';
import 'package:flutter/services.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'dart:math';
import 'dart:async';
import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:provider/provider.dart';

import 'localization/app_strings.dart';
import 'providers/users_provider.dart';
import 'screens/recent_events_page.dart';
import 'config/ui_flags.dart';

// Battery icon based on Cupertino icons
class BatteryIcon extends StatelessWidget {
  final double charge; // 0.0 - 1.0
  final bool isCharging;

  const BatteryIcon({Key? key, required this.charge, this.isCharging = false})
      : super(key: key);

  @override
  Widget build(BuildContext context) {
    IconData batteryIcon;
    Color iconColor = Colors.white;

    if (isCharging) {
      batteryIcon = CupertinoIcons.battery_charging;
    } else if (charge <= 0.0) {
      batteryIcon = CupertinoIcons.battery_0;
      iconColor = Color(0xFFFF3B30);
    } else if (charge <= 0.25) {
      batteryIcon = CupertinoIcons.battery_25;
      iconColor = charge <= 0.2 ? Color(0xFFFF3B30) : Colors.white;
    } else if (charge < 1.0) {
      batteryIcon = CupertinoIcons.battery_75_percent;
    } else {
      batteryIcon = CupertinoIcons.battery_100;
    }

    return Icon(
      batteryIcon,
      color: iconColor,
      size: 28,
    );
  }
}

enum AvatarType { initials, photo, emoji }

class InviteLink {
  final String link;
  final String title;
  final int usageCount;
  final int usageLimit;
  final String createdDate;
  final bool isActive;
  final String? expireDate;
  final int usersInDb;
  final int? creatorId;
  final String creatorName;
  final String creatorUsername;
  final String? creatorAvatar;
  final int? channelId;
  final String channelTitle;

  InviteLink({
    required this.link,
    required this.title,
    required this.usageCount,
    required this.usageLimit,
    required this.createdDate,
    required this.isActive,
    this.expireDate,
    required this.usersInDb,
    this.creatorId,
    required this.creatorName,
    required this.creatorUsername,
    this.creatorAvatar,
    this.channelId,
    required this.channelTitle,
  });

  factory InviteLink.fromJson(Map<String, dynamic> json) {
    return InviteLink(
      link: json['link'] ?? '',
      title: json['title'] ?? '',
      usageCount: json['usageCount'] ?? 0,
      usageLimit: json['usageLimit'] ?? 0,
      createdDate: json['createdDate'] ?? '',
      isActive: json['isActive'] ?? true,
      expireDate: json['expireDate'],
      usersInDb: json['usersInDb'] ?? 0,
      creatorId: json['creatorId'],
      creatorName: json['creatorName'] ?? 'Unknown',
      creatorUsername: json['creatorUsername'] ?? '',
      creatorAvatar: json['creatorAvatar'],
      channelId: json['channelId'],
      channelTitle: json['channelTitle'] ?? '',
    );
  }

  String get displayTitle {
    return title.isNotEmpty ? title : 'For friends';
  }

  String get channelName {
    if (channelTitle.isNotEmpty) return channelTitle;
    return displayTitle;
  }

  int get totalUsers {
    return usersInDb;
  }
}

class Admin {
  final int id;
  final String name;
  final String username;
  final String? avatarPath;
  final String joinDate;

  Admin({
    required this.id,
    required this.name,
    required this.username,
    this.avatarPath,
    required this.joinDate,
  });

  factory Admin.fromJson(Map<String, dynamic> json) {
    return Admin(
      id: json['id'],
      name: json['name'] ?? '',
      username: json['username'] ?? '',
      avatarPath: json['avatarPath'],
      joinDate: json['joinDate'] ?? '',
    );
  }

  String get displayName {
    if (name.isNotEmpty) return name;
    if (username.isNotEmpty) return '@$username';
    return 'Admin #$id';
  }

  String get initials {
    if (name.isEmpty)
      return username.isNotEmpty ? username[0].toUpperCase() : 'A';

    List<String> parts = name.split(' ');
    String initials = '';

    for (int i = 0; i < parts.length && i < 2; i++) {
      if (parts[i].isNotEmpty) {
        initials += parts[i][0].toUpperCase();
      }
    }

    return initials.isEmpty ? 'A' : initials;
  }

  String get avatarUrl {
    if (avatarPath == null || avatarPath!.isEmpty) return '';
    return TelegramApiService.getAvatarUrl(avatarPath);
  }
}

class User {
  final int id;
  final String name;
  final String username;
  final String joinDate;
  final String? avatarPath;
  final bool isPremium;
  final bool isBot;
  final bool isAdmin;
  final String inviteLink;
  final Color avatarColor;
  final String? lastSeen;

  User({
    required this.id,
    required this.name,
    required this.username,
    required this.joinDate,
    this.avatarPath,
    required this.isPremium,
    required this.isBot,
    required this.isAdmin,
    required this.inviteLink,
    required this.avatarColor,
    this.lastSeen,
  });

  factory User.fromJson(Map<String, dynamic> json) {
    return User(
      id: json['id'] ?? 0,
      name: json['name'] ?? 'Unknown',
      username: json['username'] ?? '',
      joinDate: json['joinDate'] ?? '',
      avatarPath: json['avatarPath'],
      isPremium: json['isPremium'] ?? false,
      isBot: json['isBot'] ?? false,
      isAdmin: json['isAdmin'] ?? false,
      inviteLink: json['inviteLink'] ?? '',
      avatarColor: _generateColorFromId(json['id'] ?? 0),
      lastSeen: json['lastSeen'],
    );
  }

  static Color _generateColorFromId(int id) {
    final colors = [
      Color(0xFF5BA0F2),
      Color(0xFF4CD964),
      Color(0xFFFF3B30),
      Color(0xFFFF9500),
      Color(0xFFFFCC00),
      Color(0xFF007AFF),
      Color(0xFF5856D6),
      Color(0xFFAF52DE),
      Color(0xFFFF2D92),
      Color(0xFF00C7BE),
      Color(0xFF34C759),
      Color(0xFF8E8E93),
      Color(0xFFA2845E),
    ];
    return colors[id % colors.length];
  }

  String get displayName {
    if (name.isNotEmpty && name != 'Unknown') return name;
    if (username.isNotEmpty) return '@$username';
    return 'User #$id';
  }

  String get initials {
    if (name.isNotEmpty && name != 'Unknown') {
      List<String> parts = name.split(' ');
      String initials = '';

      for (int i = 0; i < parts.length && i < 2; i++) {
        if (parts[i].isNotEmpty) {
          initials += parts[i][0].toUpperCase();
        }
      }

      return initials.isEmpty ? '?' : initials;
    }

    if (username.isNotEmpty) {
      return username[0].toUpperCase();
    }

    return '?';
  }

  String get avatarUrl {
    if (avatarPath == null || avatarPath!.isEmpty) return '';
    return TelegramApiService.getAvatarUrl(avatarPath);
  }

  User.legacy(String name, String joinDate, Color avatarColor)
      : this(
          id: DateTime.now().millisecondsSinceEpoch % 1000000,
          name: name,
          username: '',
          joinDate: joinDate,
          avatarPath: null,
          isPremium: false,
          isBot: false,
          isAdmin: false,
          inviteLink: '',
          avatarColor: avatarColor,
        );

  String get displayLastSeen {
    if (lastSeen == null || lastSeen!.isEmpty) {
      return 'last seen recently';
    }

    try {
      final lastSeenDate = DateTime.parse(lastSeen!);
      final now = DateTime.now();
      final difference = now.difference(lastSeenDate);

      if (difference.inMinutes < 5) {
        return 'online';
      } else if (difference.inMinutes < 60) {
        return 'last seen ${difference.inMinutes} min ago';
      } else if (difference.inHours < 24) {
        return 'last seen ${difference.inHours} h ago';
      } else {
        const months = [
          'Jan',
          'Feb',
          'Mar',
          'Apr',
          'May',
          'Jun',
          'Jul',
          'Aug',
          'Sep',
          'Oct',
          'Nov',
          'Dec',
        ];
        return 'last seen on ${months[lastSeenDate.month - 1]} ${lastSeenDate.day}';
      }
    } catch (e) {
      return 'last seen recently';
    }
  }
}

class TelegramApiService {
  static const String _defaultBaseUrl =
      'https://lophophoral-billye-overhastily.ngrok-free.dev/api';
  static const String _baseUrlFromEnv = String.fromEnvironment(
    'API_BASE_URL',
    defaultValue: _defaultBaseUrl,
  );
  static String get baseUrl => _baseUrlFromEnv.endsWith('/')
      ? _baseUrlFromEnv.substring(0, _baseUrlFromEnv.length - 1)
      : _baseUrlFromEnv;

  static const Map<String, String> _headers = {
    'Content-Type': 'application/json',
    'ngrok-skip-browser-warning': 'true',
  };

  static Future<List<Map<String, dynamic>>> getAdminChannels() async {
    try {
      final response =
          await http.get(Uri.parse('$baseUrl/channels'), headers: _headers);

      if (response.statusCode == 200) {
        final data = json.decode(response.body);
        if (data['success']) {
          return List<Map<String, dynamic>>.from(data['channels']);
        }
      }
      throw Exception('Failed to load channels');
    } catch (e) {
      print('Error loading channels: $e');
      return [];
    }
  }

  static Future<List<Admin>> getAdmins() async {
    try {
      final response =
          await http.get(Uri.parse('$baseUrl/admins'), headers: _headers);

      if (response.statusCode == 200) {
        final data = json.decode(response.body);
        if (data['success']) {
          return (data['admins'] as List)
              .map((admin) => Admin.fromJson(admin))
              .toList();
        }
      }
      throw Exception('Failed to load admins');
    } catch (e) {
      print('Error loading admins: $e');
      return [];
    }
  }

  static Future<List<InviteLink>> getInviteLinks({int? channelId}) async {
    try {
      String url = '$baseUrl/invite-links';
      if (channelId != null) {
        url += '?channel_id=$channelId';
      }

      final response = await http.get(Uri.parse(url), headers: _headers);

      if (response.statusCode == 200) {
        final data = json.decode(response.body);
        if (data['success']) {
          return (data['links'] as List)
              .map((link) => InviteLink.fromJson(link))
              .toList();
        }
      }
      throw Exception('Failed to load invite links');
    } catch (e) {
      print('Error loading invite links: $e');
      return [];
    }
  }

  static Future<List<User>> getChannelUsers(
      {String? inviteLink, int? channelId, int limit = 100}) async {
    try {
      String url = '$baseUrl/users?limit=$limit';
      if (inviteLink != null && inviteLink.isNotEmpty) {
        url += '&invite_link=${Uri.encodeComponent(inviteLink)}';
      }
      if (channelId != null) {
        url += '&channel_id=$channelId';
      }

      print('Fetching users from: $url');
      final response = await http.get(Uri.parse(url), headers: _headers);

      print('Response status: ${response.statusCode}');
      print(
          'Response body: ${response.body.substring(0, response.body.length > 200 ? 200 : response.body.length)}...');

      if (response.statusCode == 200) {
        final data = json.decode(response.body);
        if (data['success']) {
          final usersJson = data['users'] as List;
          print('Found ${usersJson.length} users in API response');

          final users = usersJson.map((user) {
            print('Processing user: ${user['name']} (ID: ${user['id']})');
            return User.fromJson(user);
          }).toList();

          print('Successfully parsed ${users.length} users');
          return users;
        }
      }
      throw Exception('Failed to load users');
    } catch (e) {
      print('Error loading users: $e');
      return [];
    }
  }

  static Future<List<User>> getUsersByInviteLink(String inviteLink,
      {int? channelId}) async {
    return getChannelUsers(inviteLink: inviteLink, channelId: channelId);
  }

  static Future<bool> updateLinkAdmin(String inviteLink, int adminId) async {
    try {
      final response = await http.put(
        Uri.parse(
            '$baseUrl/invite-links/${Uri.encodeComponent(inviteLink)}/admin'),
        headers: _headers,
        body: json.encode({'admin_id': adminId}),
      );

      if (response.statusCode == 200) {
        final data = json.decode(response.body);
        return data['success'] == true;
      }
      return false;
    } catch (e) {
      print('Error updating admin: $e');
      return false;
    }
  }

  static Future<Map<String, dynamic>> getAnalytics() async {
    try {
      final response =
          await http.get(Uri.parse('$baseUrl/analytics'), headers: _headers);

      if (response.statusCode == 200) {
        final data = json.decode(response.body);
        if (data['success']) {
          return data;
        }
      }
      throw Exception('Failed to load analytics');
    } catch (e) {
      print('Error loading analytics: $e');
      return {};
    }
  }

  static Future<bool> syncInviteStats() async {
    try {
      final response = await http.post(
        Uri.parse('$baseUrl/sync-invite-stats'),
        headers: _headers,
      );

      if (response.statusCode == 200) {
        final data = json.decode(response.body);
        return data['success'] == true;
      }
      return false;
    } catch (e) {
      print('Error syncing invite stats: $e');
      return false;
    }
  }

  static Future<bool> syncTelegramData() async {
    try {
      final response = await http.post(
        Uri.parse('$baseUrl/sync-telegram'),
        headers: _headers,
      );

      if (response.statusCode == 200) {
        final data = json.decode(response.body);
        return data['success'] == true;
      }
      return false;
    } catch (e) {
      print('Error syncing telegram data: $e');
      return false;
    }
  }

  static Future<bool> assignUsersManually() async {
    try {
      final response = await http.post(
        Uri.parse('$baseUrl/assign-users'),
        headers: _headers,
      );

      if (response.statusCode == 200) {
        final data = json.decode(response.body);
        return data['success'] == true;
      }
      return false;
    } catch (e) {
      print('Error assigning users: $e');
      return false;
    }
  }

  static String getAvatarUrl(String? avatarPath) {
    if (avatarPath == null || avatarPath.isEmpty) return '';
    return '$baseUrl/avatars/$avatarPath';
  }
}

class RealisticUserGenerator {
  static final Random _random = Random();

  static final List<String> _realNames = [
    'Sergey Nikolaevich',
    'Qudrat Obidjonov',
    'Liza',
    'Elena',
    'Yazgeldiyew777',
    'Ser',
    'David',
    'NotSimple001',
    'Lev',
    'Roman',
    'Artem',
    'Eduard Eremeev',
    'Bora',
    'Vitalii',
    'Max',
    'Denis',
    'Kirill Tarasyuk',
    'Marina',
    'Yuriy Lupinos',
    'Konstantin Smirnov',
    'Rusik',
    'HOLIWOOD',
    'Anerakko',
    'Grigoriy',
    'Yura',
    'Nazar Zavalniuk',
    'Xansaxatov02',
    'Ruslan',
    'Olya',
    'Nadya',
    'alisa',
    'Evgeniy Dmitrovich',
    'Tanya Ivanishyna',
    'Dias Nazymbekovich',
    'Rostik',
    'Farxad',
    'Oleksandr Bondarenko',
    'mediknka',
    'Eugene K',
    'Andrey',
    'Aleksandr Malyshev',
    'FREAKHEAD',
    'Lekha Bylin',
    'SkyFoxy',
    'Letych',
    'Rashford',
    'Yuriy L',
    'Jury Eresmann',
    'Kaddafi',
    'Zooro2',
    'Kilmer Kilmerov',
    'EVGENII',
    'VARI',
    'Destiny',
    'Islam',
    'Nikolay Kovalenko',
    'Murat SARI',
    'Oleksiy',
    'Anna Kovalenko',
    'Dmitro',
    'Irina Petrova',
    'Maksim Savchenko',
    'Katerina',
    'Vladislav',
    'Sofia Ivanova',
    'Artur',
    'Mariya Levchenko',
    'Bogdan',
    'Nataliya',
    'Kirilo',
    'Viktoriya Melnyk',
    'Roman Gritsenko'
  ];

  static final List<String> _nicknames = [
    'KSV',
    'Oleksiy',
    'ALM',
    'pro_gamer',
    'crypto_king',
    'ua_patriot',
    'night_owl',
    'code_master',
    'music_lover',
    'travel_bug',
    'foodie_life',
    'sport_fan',
    'book_worm',
    'movie_buff',
    'tech_geek',
    'art_soul',
    'dreamer777',
    'rebel_heart',
    'free_spirit',
    'urban_legend'
  ];

  static final List<String> _profileEmojis = [
    'в­ђ',
    'рџ”Ґ',
    'вљЎ',
    'рџ’Ћ',
    'рџљЂ',
    'рџЊџ',
    'рџ’«',
    'рџЋЇ',
    'рџЏ†',
    'рџҐ‡',
    'рџ’Є',
    'рџЋЄ',
    'рџЋЁ',
    'рџЋµ',
    'рџЋё',
    'рџЋ®',
    'рџ“±',
    'рџ’»',
    'рџЊЌ',
    'рџЋ­',
    'рџЋ¬',
    'рџ“ё',
    'рџЋ¤',
    'рџЏЂ',
    'рџЊє',
    'рџЊё',
    'рџ¦‹',
    'вќ„пёЏ',
    'вЂпёЏ',
    'рџЊ™'
  ];

  static final List<Color> _telegramColors = [
    Color(0xFF5BA0F2),
    Color(0xFF4CD964),
    Color(0xFFFF3B30),
    Color(0xFFFF9500),
    Color(0xFFFFCC00),
    Color(0xFF007AFF),
    Color(0xFF5856D6),
    Color(0xFFAF52DE),
    Color(0xFFFF2D92),
    Color(0xFF00C7BE),
    Color(0xFF34C759),
    Color(0xFF8E8E93),
    Color(0xFFA2845E),
  ];

  static List<User> generateRealisticUsers(int count) {
    List<User> users = [];
    for (int i = 0; i < count; i++) {
      users.add(_generateRealisticUser());
    }
    return users;
  }

  static User _generateRealisticUser() {
    String name = _generateRealisticName();
    Color avatarColor =
        _telegramColors[_random.nextInt(_telegramColors.length)];
    String joinDate = _generateRealisticDate();

    return User.legacy(name, joinDate, avatarColor);
  }

  static String _generateRealisticName() {
    double nameType = _random.nextDouble();

    if (nameType < 0.7) {
      String baseName = _realNames[_random.nextInt(_realNames.length)];
      if (_random.nextDouble() < 0.15) {
        baseName +=
            ' ${_profileEmojis[_random.nextInt(_profileEmojis.length)]}';
      }
      return baseName;
    } else if (nameType < 0.85) {
      return _nicknames[_random.nextInt(_nicknames.length)];
    } else {
      String nick = _nicknames[_random.nextInt(_nicknames.length)];
      if (_random.nextBool()) {
        nick += (_random.nextInt(999) + 1).toString();
      } else {
        nick += ' ${_profileEmojis[_random.nextInt(_profileEmojis.length)]}';
      }
      return nick;
    }
  }

  static String _generateRealisticDate() {
    int daysAgo = _random.nextInt(45);
    DateTime date = DateTime.now().subtract(Duration(days: daysAgo));

    List<String> months = [
      'Jan',
      'Feb',
      'Mar',
      'Apr',
      'May',
      'Jun',
      'Jul',
      'Aug',
      'Sep',
      'Oct',
      'Nov',
      'Dec'
    ];

    int hour = _random.nextDouble() < 0.7
        ? 8 + _random.nextInt(15)
        : _random.nextInt(24);
    int minute = _random.nextInt(60);

    return '${date.day} ${months[date.month - 1]} ${date.year} at ${hour.toString().padLeft(2, '0')}:${minute.toString().padLeft(2, '0')}';
  }
}

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  if (useSimulatedIOSChrome) {
    await SystemChrome.setEnabledSystemUIMode(
      SystemUiMode.manual,
      overlays: [],
    );
  } else {
    await SystemChrome.setEnabledSystemUIMode(SystemUiMode.edgeToEdge);
    await SystemChrome.setSystemUIOverlayStyle(
      const SystemUiOverlayStyle(
        statusBarBrightness: Brightness.dark,
        statusBarIconBrightness: Brightness.light,
      ),
    );
  }
  runApp(const MyApp());
}

class MyApp extends StatelessWidget {
  const MyApp({super.key});

  @override
  Widget build(BuildContext context) {
    return ChangeNotifierProvider(
      create: (_) => UsersProvider(),
      child: MaterialApp(
        title: 'Telegram Style',
        supportedLocales: const [
          Locale('en'),
          Locale('ru'),
        ],
        localeListResolutionCallback: (locales, _) {
          return AppStrings.resolvedLocaleFromList(locales);
        },
        localizationsDelegates: const [
          GlobalMaterialLocalizations.delegate,
          GlobalWidgetsLocalizations.delegate,
          GlobalCupertinoLocalizations.delegate,
        ],
        theme: ThemeData.dark().copyWith(
          primaryColor: Color(0xFF007AFF),
          scaffoldBackgroundColor: Color(0xFF000000),
          appBarTheme: AppBarTheme(
            backgroundColor: Color(0xFF000000),
            elevation: 0,
          ),
          textTheme: TextTheme(
            bodyMedium: TextStyle(color: Colors.white),
          ),
        ),
        home: const TelegramStylePage(),
        debugShowCheckedModeBanner: false,
      ),
    );
  }
}

class TelegramStylePage extends StatefulWidget {
  const TelegramStylePage({super.key});

  @override
  _TelegramStylePageState createState() => _TelegramStylePageState();
}

class _TelegramStylePageState extends State<TelegramStylePage>
    with TickerProviderStateMixin {
  String inviteLink = "";
  String channelName = "";
  String joinedCount = "0";
  late List<User> users;
  Set<int> deletedUserIndexes = Set<int>();
  late int batteryLevel;
  String currentTime = "00:00";
  Timer? _timer;
  Timer? _signalTimer;
  late AnimationController _animationController;
  late Animation<double> _pulseAnimation;
  int signalBars = 2;
  String networkType = "LTE";
  bool isLoading = true;
  AppStrings get t => AppStrings.of(context);

  Color _generateColorFromId(int id) {
    final colors = [
      Color(0xFF5BA0F2),
      Color(0xFF4CD964),
      Color(0xFFFF3B30),
      Color(0xFFFF9500),
      Color(0xFFFFCC00),
      Color(0xFF007AFF),
      Color(0xFF5856D6),
      Color(0xFFAF52DE),
      Color(0xFFFF2D92),
      Color(0xFF00C7BE),
      Color(0xFF34C759),
      Color(0xFF8E8E93),
      Color(0xFFA2845E),
    ];
    return colors[id % colors.length];
  }

  String _getAdminJoinDate() {
    if (currentAdmin?.joinDate == null || currentAdmin!.joinDate.isEmpty) {
      return t.lastSeenRecently;
    }

    try {
      final joinDate = DateTime.parse(currentAdmin!.joinDate);
      return t.formatDateTime(joinDate);
    } catch (e) {
      return t.lastSeenRecently;
    }
  }

  String _formatLastSeen(String? lastSeen) {
    if (lastSeen == null || lastSeen.isEmpty) {
      return t.lastSeenRecently;
    }

    try {
      final lastSeenDate = DateTime.parse(lastSeen).toLocal();
      final now = DateTime.now();
      final difference = now.difference(lastSeenDate);

      if (difference.inMinutes < 5) {
        return t.online;
      }
      if (difference.inMinutes < 60) {
        return t.lastSeenMinutes(difference.inMinutes);
      }
      if (difference.inHours < 24) {
        return t.lastSeenHours(difference.inHours);
      }
      return t.lastSeenOn(lastSeenDate.day, lastSeenDate.month);
    } catch (_) {
      return t.lastSeenRecently;
    }
  }

  String _inviteTitle(InviteLink link) {
    return link.title.isNotEmpty ? link.title : t.forFriends;
  }

  String _channelFromInvite(InviteLink link) {
    if (link.channelTitle.isNotEmpty) {
      return link.channelTitle;
    }
    return _inviteTitle(link);
  }

  DateTime _parseUserDate(String rawDate, int fallbackOffsetMinutes) {
    try {
      return DateTime.parse(rawDate).toLocal();
    } catch (_) {
      // Try a manual parser for "4 Jul 2025 at 03:16" and "4 июл 2025 в 03:16".
    }

    final normalized = rawDate
        .toLowerCase()
        .replaceAll(',', ' ')
        .replaceAll('.', ' ')
        .replaceAll(RegExp(r'\s+'), ' ')
        .trim();

    final match = RegExp(
      r'(\d{1,2})\s+([a-zа-яіїєґ]+)\s+(\d{4})(?:\s+(?:at|в)\s*(\d{1,2})[:.](\d{2}))?',
      caseSensitive: false,
    ).firstMatch(normalized);

    if (match != null) {
      final day = int.tryParse(match.group(1) ?? '');
      final token = match.group(2) ?? '';
      final year = int.tryParse(match.group(3) ?? '');
      final hour = int.tryParse(match.group(4) ?? '0') ?? 0;
      final minute = int.tryParse(match.group(5) ?? '0') ?? 0;

      const months = <String, int>{
        'jan': 1,
        'january': 1,
        'янв': 1,
        'январ': 1,
        'feb': 2,
        'february': 2,
        'фев': 2,
        'феврал': 2,
        'mar': 3,
        'march': 3,
        'мар': 3,
        'апр': 4,
        'apr': 4,
        'april': 4,
        'май': 5,
        'may': 5,
        'июн': 6,
        'jun': 6,
        'june': 6,
        'июл': 7,
        'jul': 7,
        'july': 7,
        'aug': 8,
        'august': 8,
        'авг': 8,
        'sep': 9,
        'september': 9,
        'сен': 9,
        'oct': 10,
        'october': 10,
        'окт': 10,
        'nov': 11,
        'november': 11,
        'ноя': 11,
        'dec': 12,
        'december': 12,
        'дек': 12,
      };

      final month = months.entries
          .firstWhere(
            (entry) => token.startsWith(entry.key),
            orElse: () => const MapEntry('', -1),
          )
          .value;

      if (day != null && year != null && month > 0) {
        return DateTime(year, month, day, hour, minute);
      }
    }

    return DateTime.now()
        .subtract(Duration(minutes: fallbackOffsetMinutes + 1));
  }

  List<RecentActivityEvent> _buildRecentActivities() {
    final visibleEntries = users
        .asMap()
        .entries
        .where((entry) => !deletedUserIndexes.contains(entry.key))
        .toList();

    final events = <RecentActivityEvent>[];

    for (final entry in visibleEntries) {
      final user = entry.value;
      final dateTime = _parseUserDate(user.joinDate, entry.key);
      events.add(
        RecentActivityEvent.joined(
          userName: user.displayName,
          dateTime: dateTime,
          link: user.inviteLink.isNotEmpty ? user.inviteLink : null,
          linkOwner: currentAdmin?.displayName,
        ),
      );
    }

    for (final removedIndex in deletedUserIndexes) {
      if (removedIndex < 0 || removedIndex >= users.length) {
        continue;
      }
      final user = users[removedIndex];
      events.add(
        RecentActivityEvent.left(
          userName: user.displayName,
          dateTime:
              DateTime.now().subtract(Duration(minutes: removedIndex + 1)),
        ),
      );
    }

    return events;
  }

  List<Admin> admins = [];
  Admin? currentAdmin;
  List<InviteLink> inviteLinks = [];
  InviteLink? currentInviteLink;

  List<Map<String, dynamic>> adminChannels = [];
  Map<String, dynamic>? currentChannel;

  @override
  void initState() {
    super.initState();
    deletedUserIndexes.clear();
    users = [];
    batteryLevel = Random().nextBool() ? 60 : 19;
    signalBars = Random().nextInt(4) + 1;
    networkType = Random().nextBool() ? "LTE" : "5G";

    _loadData();
    _updateTime();

    _animationController = AnimationController(
      duration: Duration(milliseconds: 1000),
      vsync: this,
    );
    _pulseAnimation = Tween<double>(
      begin: 0.7,
      end: 1.0,
    ).animate(CurvedAnimation(
      parent: _animationController,
      curve: Curves.easeInOut,
    ));
    _animationController.repeat(reverse: true);

    _timer = Timer.periodic(Duration(seconds: 1), (timer) {
      if (mounted) {
        _updateTime();
      }
    });

    _signalTimer =
        Timer.periodic(Duration(seconds: 30 + Random().nextInt(31)), (timer) {
      if (mounted) {
        setState(() {
          signalBars = Random().nextInt(4) + 1;
        });
      }
    });
  }

  @override
  void dispose() {
    _timer?.cancel();
    _signalTimer?.cancel();
    _animationController.dispose();
    super.dispose();
  }

  void _updateTime() {
    setState(() {
      DateTime now = DateTime.now();
      currentTime =
          "${now.hour.toString().padLeft(2, '0')}:${now.minute.toString().padLeft(2, '0')}";
    });
  }

  Future<void> _loadData() async {
    setState(() {
      isLoading = true;
    });

    try {
      print('Loading channels...');
      var loadedChannels = await TelegramApiService.getAdminChannels();
      print('Loaded ${loadedChannels.length} channels');

      if (loadedChannels.isEmpty) {
        print('No channels in DB. Triggering Telegram sync...');
        final synced = await TelegramApiService.syncTelegramData();
        print('Sync finished: $synced');
        if (synced) {
          loadedChannels = await TelegramApiService.getAdminChannels();
          print('Loaded ${loadedChannels.length} channels after sync');
        }
      }

      Map<String, dynamic>? resolvedChannel = currentChannel;
      if (loadedChannels.isNotEmpty) {
        final exists = resolvedChannel != null &&
            loadedChannels
                .any((channel) => channel['id'] == resolvedChannel!['id']);
        if (!exists) {
          resolvedChannel = loadedChannels.first;
        }
      } else {
        resolvedChannel = null;
      }

      print('Loading admins...');
      final loadedAdmins = await TelegramApiService.getAdmins();
      print('Loaded ${loadedAdmins.length} admins');

      print('Loading invite links...');
      final loadedInviteLinks = await TelegramApiService.getInviteLinks(
        channelId: resolvedChannel?['id'],
      );
      print('Loaded ${loadedInviteLinks.length} invite links');

      setState(() {
        adminChannels = loadedChannels;
        currentChannel = resolvedChannel;

        admins = loadedAdmins;
        if (admins.isNotEmpty && currentAdmin == null) {
          currentAdmin = admins.first;
        }

        inviteLinks = loadedInviteLinks;
        if (inviteLinks.isNotEmpty && currentInviteLink == null) {
          currentInviteLink = inviteLinks.first;
          inviteLink = currentInviteLink!.link;
          channelName = _channelFromInvite(currentInviteLink!);
          joinedCount = currentInviteLink!.totalUsers.toString();
        } else if (currentInviteLink != null) {
          final updatedLink = inviteLinks.firstWhere(
            (link) => link.link == currentInviteLink!.link,
            orElse: () => currentInviteLink!,
          );
          currentInviteLink = updatedLink;
          inviteLink = currentInviteLink!.link;
          channelName = _channelFromInvite(currentInviteLink!);
          joinedCount = currentInviteLink!.totalUsers.toString();
        } else if (inviteLinks.isEmpty) {
          inviteLink = "";
          channelName = currentChannel?['title'] ?? t.unknownChannel;
          joinedCount = "0";
        }
      });

      await _loadUsersForCurrentLink();
    } catch (e) {
      print('Error loading data: $e');
      setState(() {
        users = [];
        joinedCount = "0";
        inviteLink = "";
        channelName = currentChannel?['title'] ?? t.unknownChannel;
        isLoading = false;
      });
    }
  }

  Future<void> _loadUsersForCurrentLink() async {
    try {
      print('Loading users for current link...');
      List<User> loadedUsers;

      if (currentInviteLink != null && currentInviteLink!.link.isNotEmpty) {
        print(
            'Loading users for specific invite link: ${currentInviteLink!.link}');
        loadedUsers = await TelegramApiService.getUsersByInviteLink(
          currentInviteLink!.link,
          channelId: currentChannel?['id'],
        );
      } else {
        print('Loading all users (no specific invite link)');
        loadedUsers = await TelegramApiService.getChannelUsers(
          channelId: currentChannel?['id'],
        );
      }

      print('Loaded ${loadedUsers.length} users');

      setState(() {
        users = loadedUsers;
        if (currentInviteLink != null) {
          joinedCount = users.length.toString();
        }
        isLoading = false;
      });

      print('State updated with ${users.length} users. Loading finished.');
    } catch (e) {
      print('Error loading users: $e');
      setState(() {
        users = [];
        isLoading = false;
      });
    }
  }

  void _showChannelSelector() async {
    if (adminChannels.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
            content: Text(t.channelsNotLoaded),
            backgroundColor: Color(0xFF1C1C1E)),
      );
      return;
    }

    final selectedChannel = await showDialog<Map<String, dynamic>>(
      context: context,
      builder: (context) => AlertDialog(
        backgroundColor: Color(0xFF1C1C1E),
        title: Text(t.chooseChannel, style: TextStyle(color: Colors.white)),
        content: SizedBox(
          width: double.maxFinite,
          child: ListView.builder(
            shrinkWrap: true,
            itemCount: adminChannels.length,
            itemBuilder: (context, index) {
              final channel = adminChannels[index];
              final isSelected = currentChannel?['id'] == channel['id'];

              return ListTile(
                leading: Container(
                  width: 40,
                  height: 40,
                  decoration: BoxDecoration(
                      color: Color(0xFF007AFF),
                      borderRadius: BorderRadius.circular(8)),
                  child: Icon(CupertinoIcons.chat_bubble_2,
                      color: Colors.white, size: 20),
                ),
                title: Text(channel['title'] ?? t.unknownChannel,
                    style: TextStyle(color: Colors.white, fontSize: 16)),
                subtitle: Text(
                  t.subscribersCount(channel['participants_count'] ?? 0),
                  style: TextStyle(color: Color(0xFF8E8E93), fontSize: 12),
                ),
                trailing: isSelected
                    ? Icon(Icons.check_circle, color: Color(0xFF007AFF))
                    : null,
                onTap: () => Navigator.of(context).pop(channel),
              );
            },
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: Text(t.cancel, style: TextStyle(color: Color(0xFF8E8E93))),
          ),
        ],
      ),
    );

    if (selectedChannel != null &&
        selectedChannel['id'] != currentChannel?['id']) {
      await _switchToChannel(selectedChannel);
    }
  }

  Future<void> _switchToChannel(Map<String, dynamic> newChannel) async {
    setState(() {
      isLoading = true;
      currentChannel = newChannel;
      channelName = newChannel['title'] ?? t.unknownChannel;
      inviteLinks.clear();
      currentInviteLink = null;
      inviteLink = "";
      joinedCount = "0";
      users.clear();
      deletedUserIndexes.clear();
    });

    try {
      final loadedInviteLinks = await TelegramApiService.getInviteLinks(
        channelId: newChannel['id'],
      );

      setState(() {
        inviteLinks = loadedInviteLinks;
        if (inviteLinks.isNotEmpty) {
          currentInviteLink = inviteLinks.first;
          inviteLink = currentInviteLink!.link;
          joinedCount = currentInviteLink!.totalUsers.toString();
        }
      });

      await _loadUsersForCurrentLink();

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(t.switchedTo(newChannel['title'] ?? t.unknownChannel)),
          backgroundColor: Color(0xFF1C1C1E),
        ),
      );
    } catch (e) {
      print('Error switching channel: $e');
      setState(() {
        isLoading = false;
      });
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(t.switchChannelError),
          backgroundColor: Color(0xFFFF3B30),
        ),
      );
    }
  }

  void _showInviteLinkSelector() async {
    print(
        'Showing invite link selector. Available links: ${inviteLinks.length}');

    if (inviteLinks.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(t.inviteLinksNotLoaded),
          backgroundColor: Color(0xFF1C1C1E),
        ),
      );
      return;
    }

    final selectedLink = await showDialog<InviteLink>(
      context: context,
      builder: (context) => _buildInviteLinkSelectorDialog(),
    );

    if (selectedLink != null && selectedLink.link != currentInviteLink?.link) {
      print('Selected new invite link: ${_inviteTitle(selectedLink)}');
      await _switchToInviteLink(selectedLink);
    }
  }

  Widget _buildInviteLinkSelectorDialog() {
    return StatefulBuilder(
      builder: (context, setDialogState) {
        InviteLink? selectedLink = currentInviteLink;

        return AlertDialog(
          backgroundColor: Color(0xFF1C1C1E),
          title: Text(
            t.chooseLink,
            style: TextStyle(color: Colors.white),
          ),
          content: SizedBox(
            width: double.maxFinite,
            child: ListView.builder(
              shrinkWrap: true,
              itemCount: inviteLinks.length,
              itemBuilder: (context, index) {
                final link = inviteLinks[index];
                final isSelected = selectedLink?.link == link.link;

                return ListTile(
                  leading: Container(
                    width: 40,
                    height: 40,
                    decoration: BoxDecoration(
                      color: Color(0xFF007AFF),
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: Icon(
                      CupertinoIcons.link,
                      color: Colors.white,
                      size: 20,
                    ),
                  ),
                  title: Text(
                    _inviteTitle(link),
                    style: TextStyle(
                      color: Colors.white,
                      fontSize: 16,
                      fontWeight: FontWeight.w500,
                    ),
                  ),
                  subtitle: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        _channelFromInvite(link),
                        style: TextStyle(
                          color: Color(0xFF8E8E93),
                          fontSize: 14,
                        ),
                      ),
                      Text(
                        t.participantsCount(link.totalUsers),
                        style: TextStyle(
                          color: Color(0xFF8E8E93),
                          fontSize: 12,
                        ),
                      ),
                    ],
                  ),
                  trailing: isSelected
                      ? Icon(
                          Icons.check_circle,
                          color: Color(0xFF007AFF),
                        )
                      : null,
                  onTap: () {
                    print('Tapped on link: ${_inviteTitle(link)}');
                    Navigator.of(context).pop(link);
                  },
                );
              },
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(context).pop(),
              child: Text(
                t.cancel,
                style: TextStyle(color: Color(0xFF8E8E93)),
              ),
            ),
          ],
        );
      },
    );
  }

  Future<void> _switchToInviteLink(InviteLink newLink) async {
    setState(() {
      isLoading = true;
      currentInviteLink = newLink;
      inviteLink = newLink.link;
      channelName = _channelFromInvite(newLink);
      joinedCount = newLink.totalUsers.toString();
    });

    try {
      final loadedUsers = await TelegramApiService.getUsersByInviteLink(
        newLink.link,
        channelId: currentChannel?['id'],
      );

      setState(() {
        users = loadedUsers;
        deletedUserIndexes.clear();
        joinedCount = users.length.toString();
        isLoading = false;
      });

      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(t.switchedTo(_inviteTitle(newLink))),
          backgroundColor: Color(0xFF1C1C1E),
        ),
      );
    } catch (e) {
      print('Error switching invite link: $e');
      setState(() {
        isLoading = false;
      });
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(t.loadingDataError),
          backgroundColor: Color(0xFFFF3B30),
        ),
      );
    }
  }

  void _showAdminSelector() async {
    print('Showing admin selector. Available admins: ${admins.length}');

    if (admins.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(t.adminsNotLoaded),
          backgroundColor: Color(0xFF1C1C1E),
        ),
      );
      return;
    }

    final selectedAdmin = await showDialog<Admin>(
      context: context,
      builder: (context) => _buildAdminSelectorDialog(),
    );

    if (selectedAdmin != null && selectedAdmin.id != currentAdmin?.id) {
      print('Selected new admin: ${selectedAdmin.displayName}');
      final success = await TelegramApiService.updateLinkAdmin(
          inviteLink, selectedAdmin.id);
      if (success) {
        setState(() {
          currentAdmin = selectedAdmin;
        });
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(t.adminChanged),
            backgroundColor: Color(0xFF1C1C1E),
          ),
        );
      } else {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(t.adminChangeError),
            backgroundColor: Color(0xFFFF3B30),
          ),
        );
      }
    }
  }

  void _handleMenuAction(String action) {
    switch (action) {
      case 'refresh':
        _loadData();
        break;
      case 'switch_channel':
        _showChannelSelector();
        break;
      case 'recent_events':
        _openRecentEvents();
        break;
    }
  }

  void _showMainActionSheet() {
    showCupertinoModalPopup<void>(
      context: context,
      builder: (sheetContext) => CupertinoActionSheet(
        title: Text(channelName.isNotEmpty ? channelName : t.forFriends),
        actions: [
          CupertinoActionSheetAction(
            onPressed: () {
              Navigator.pop(sheetContext);
              _handleMenuAction('refresh');
            },
            child: Text(t.refreshData),
          ),
          CupertinoActionSheetAction(
            onPressed: () {
              Navigator.pop(sheetContext);
              _handleMenuAction('switch_channel');
            },
            child: Text(t.switchChannel),
          ),
          CupertinoActionSheetAction(
            onPressed: () {
              Navigator.pop(sheetContext);
              _handleMenuAction('recent_events');
            },
            child: Text(t.recentEvents),
          ),
        ],
        cancelButton: CupertinoActionSheetAction(
          isDefaultAction: true,
          onPressed: () => Navigator.pop(sheetContext),
          child: Text(t.cancel),
        ),
      ),
    );
  }

  void _openRecentEvents() {
    Navigator.of(context).push(
      CupertinoPageRoute<void>(
        builder: (_) => RecentActivitiesPage(
          channelName: channelName.isNotEmpty ? channelName : t.forFriends,
          activities: _buildRecentActivities(),
        ),
      ),
    );
  }

  Widget _buildAdminSelectorDialog() {
    return StatefulBuilder(
      builder: (context, setDialogState) {
        Admin? selectedAdmin = currentAdmin;

        return AlertDialog(
          backgroundColor: Color(0xFF1C1C1E),
          title: Text(
            t.chooseAdministrator,
            style: TextStyle(color: Colors.white),
          ),
          content: SizedBox(
            width: double.maxFinite,
            child: ListView.builder(
              shrinkWrap: true,
              itemCount: admins.length,
              itemBuilder: (context, index) {
                final admin = admins[index];
                final isSelected = selectedAdmin?.id == admin.id;

                return ListTile(
                  leading: CircleAvatar(
                    radius: 20,
                    backgroundColor: Color(0xFF007AFF),
                    child: Text(
                      admin.initials,
                      style: TextStyle(
                        color: Colors.white,
                        fontSize: 14,
                        fontWeight: FontWeight.w500,
                      ),
                    ),
                  ),
                  title: Text(
                    admin.displayName,
                    style: TextStyle(
                      color: Colors.white,
                      fontSize: 16,
                    ),
                  ),
                  subtitle: admin.username.isNotEmpty
                      ? Text(
                          '@${admin.username}',
                          style: TextStyle(
                            color: Color(0xFF8E8E93),
                            fontSize: 14,
                          ),
                        )
                      : null,
                  trailing: isSelected
                      ? Icon(
                          Icons.check_circle,
                          color: Color(0xFF007AFF),
                        )
                      : null,
                  onTap: () {
                    print('Tapped on admin: ${admin.displayName}');
                    Navigator.of(context).pop(admin);
                  },
                );
              },
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(context).pop(),
              child: Text(
                t.cancel,
                style: TextStyle(color: Color(0xFF8E8E93)),
              ),
            ),
          ],
        );
      },
    );
  }

  Widget _buildSignalBars() {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.end,
      children: List.generate(4, (index) {
        bool isActive = index < signalBars;
        return Container(
          margin: EdgeInsets.only(right: index < 3 ? 1.5 : 0),
          width: 3,
          height: 4 + (index * 2),
          decoration: BoxDecoration(
            color: isActive ? Colors.white : Colors.white.withOpacity(0.3),
            borderRadius: BorderRadius.circular(2),
          ),
        );
      }),
    );
  }

  @override
  Widget build(BuildContext context) {
    final bool simulateChrome = useSimulatedIOSChrome;
    return Scaffold(
      backgroundColor: Color(0xFF000000),
      body: isLoading
          ? Center(
              child: CircularProgressIndicator(
                color: Color(0xFF007AFF),
              ),
            )
          : Column(
              children: [
                if (simulateChrome) _buildStatusBar(),
                _buildStickyHeader(simulateChrome),
                Expanded(
                  child: RefreshIndicator(
                    onRefresh: _loadData,
                    color: Color(0xFF007AFF),
                    backgroundColor: Color(0xFF1C1C1E),
                    child: SingleChildScrollView(
                      physics: AlwaysScrollableScrollPhysics(),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          _buildScrollableContent(),
                          _buildCreatorInfo(),
                          _buildJoinedHeader(),
                          _buildUsersList(),
                        ],
                      ),
                    ),
                  ),
                ),
                if (simulateChrome)
                  Center(
                    child: Container(
                      height: 3,
                      width: (MediaQuery.of(context).size.width * 0.23)
                          .clamp(80.0, 140.0),
                      decoration: BoxDecoration(
                        color: Colors.white,
                        borderRadius: BorderRadius.circular(1.5),
                      ),
                      margin: EdgeInsets.only(bottom: 8),
                    ),
                  ),
              ],
            ),
    );
  }

  Widget _buildStatusBar() {
    return Container(
      height: 44,
      width: double.infinity,
      color: Color(0xFF000000),
      child: Padding(
        padding: EdgeInsets.symmetric(horizontal: 16),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Text(
              currentTime,
              style: TextStyle(
                color: Colors.white,
                fontSize: 17,
                fontWeight: FontWeight.w500,
              ),
            ),
            Container(
              width: 120,
              height: 32,
              decoration: BoxDecoration(
                color: Color(0xFF1C1C1E),
                borderRadius: BorderRadius.circular(20),
              ),
              child: Align(
                alignment: Alignment.centerLeft,
                child: Padding(
                  padding: EdgeInsets.only(left: 12),
                  child: AnimatedBuilder(
                    animation: _pulseAnimation,
                    builder: (context, child) {
                      return Opacity(
                        opacity: _pulseAnimation.value,
                        child: Container(
                          width: 12,
                          height: 12,
                          decoration: BoxDecoration(
                            color: Color(0xFFFF3B30),
                            shape: BoxShape.circle,
                          ),
                        ),
                      );
                    },
                  ),
                ),
              ),
            ),
            Row(
              children: [
                Text(
                  networkType,
                  style: TextStyle(
                    color: Colors.white,
                    fontSize: 14,
                    fontWeight: FontWeight.w500,
                  ),
                ),
                SizedBox(width: 4),
                _buildSignalBars(),
                SizedBox(width: 8),
                BatteryIcon(
                    charge: batteryLevel / 100.0,
                    isCharging: batteryLevel > 60),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildStickyHeader(bool simulateChrome) {
    final topInset = simulateChrome ? 0.0 : MediaQuery.of(context).padding.top;
    return Container(
      decoration: BoxDecoration(
        color: Color(0xFF1C1C1E),
        borderRadius: simulateChrome
            ? BorderRadius.only(
                topLeft: Radius.circular(12),
                topRight: Radius.circular(12),
              )
            : BorderRadius.zero,
      ),
      child: Container(
        padding: EdgeInsets.only(
          left: 16,
          right: 16,
          top: topInset + 10,
          bottom: 10,
        ),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            GestureDetector(
              onTap: _showMainActionSheet,
              child: Text(
                t.editShort,
                style: TextStyle(
                  color: Color(0xFF007AFF),
                  fontSize: 17,
                  fontWeight: FontWeight.w400,
                ),
              ),
            ),
            Text(
              channelName.isNotEmpty ? channelName : t.forFriends,
              style: TextStyle(
                color: Colors.white,
                fontSize: 17,
                fontWeight: FontWeight.w600,
              ),
            ),
            Text(
              t.done,
              style: TextStyle(
                color: Color(0xFF007AFF),
                fontSize: 17,
                fontWeight: FontWeight.w400,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildScrollableContent() {
    return Container(
      decoration: BoxDecoration(
        color: Color(0xFF1C1C1E),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            padding: EdgeInsets.symmetric(horizontal: 16, vertical: 8),
            child: Container(
              height: 36,
              padding: EdgeInsets.symmetric(horizontal: 12, vertical: 8),
              decoration: BoxDecoration(
                color: Color(0xFF0A0A0A),
                borderRadius: BorderRadius.circular(8),
              ),
              child: Row(
                children: [
                  Expanded(
                    child: Text(
                      inviteLink,
                      style: TextStyle(
                        color: Colors.white,
                        fontSize: 16,
                        fontWeight: FontWeight.w400,
                      ),
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                  GestureDetector(
                    onTap: _showInviteLinkSelector,
                    child: Container(
                      width: 20,
                      height: 20,
                      decoration: BoxDecoration(
                        color: Color(0xFF8E8E93),
                        shape: BoxShape.circle,
                      ),
                      child: Icon(
                        CupertinoIcons.ellipsis,
                        color: Color(0xFF0A0A0A),
                        size: 12,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
          Container(
            padding: EdgeInsets.symmetric(horizontal: 16, vertical: 8),
            child: Row(
              children: [
                Expanded(
                  child: _buildActionButton(t.copy, _copyLink),
                ),
                SizedBox(width: 12),
                Expanded(
                  child: _buildActionButton(t.share, _shareLink),
                ),
              ],
            ),
          ),
          Container(
            width: double.infinity,
            height: 36,
            padding: EdgeInsets.symmetric(horizontal: 16, vertical: 6),
            alignment: Alignment.centerLeft,
            child: Text(
              t.linkCreated,
              style: TextStyle(
                color: Colors.white,
                fontSize: 13,
                fontWeight: FontWeight.w400,
                letterSpacing: 0.5,
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildActionButton(String text, VoidCallback onPressed) {
    return Container(
      height: 36,
      child: ElevatedButton(
        onPressed: onPressed,
        style: ElevatedButton.styleFrom(
          backgroundColor: Color(0xFF007AFF),
          foregroundColor: Colors.white,
          elevation: 0,
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(8),
          ),
        ),
        child: Text(
          text,
          style: TextStyle(
            fontSize: 15,
            fontWeight: FontWeight.w500,
          ),
        ),
      ),
    );
  }

  Widget _buildCreatorInfo() {
    return InkWell(
      onTap: _showAdminSelector,
      child: Container(
        height: 44,
        padding: EdgeInsets.symmetric(horizontal: 16),
        child: Row(
          children: [
            Container(
              width: 32,
              height: 32,
              decoration: BoxDecoration(
                color: currentAdmin != null
                    ? _generateColorFromId(currentAdmin!.id)
                    : Color(0xFF007AFF),
                shape: BoxShape.circle,
                border: Border.all(
                  color: Color(0xFF3A3A3C),
                  width: 0.5,
                ),
              ),
              child: currentAdmin?.avatarUrl.isNotEmpty == true
                  ? ClipOval(
                      child: Image.network(
                        currentAdmin!.avatarUrl,
                        headers: const {
                          'ngrok-skip-browser-warning': 'true',
                        },
                        width: 32,
                        height: 32,
                        fit: BoxFit.cover,
                        errorBuilder: (context, error, stackTrace) {
                          return Center(
                            child: Text(
                              currentAdmin?.initials ?? "A",
                              style: TextStyle(
                                color: Colors.white,
                                fontSize: 14,
                                fontWeight: FontWeight.w500,
                              ),
                            ),
                          );
                        },
                        loadingBuilder: (context, child, loadingProgress) {
                          if (loadingProgress == null) return child;
                          return Center(
                            child: SizedBox(
                              width: 16,
                              height: 16,
                              child: CircularProgressIndicator(
                                strokeWidth: 2,
                                color: Colors.white,
                                value: loadingProgress.expectedTotalBytes !=
                                        null
                                    ? loadingProgress.cumulativeBytesLoaded /
                                        loadingProgress.expectedTotalBytes!
                                    : null,
                              ),
                            ),
                          );
                        },
                      ),
                    )
                  : Center(
                      child: Text(
                        currentAdmin?.initials ?? "A",
                        style: TextStyle(
                          color: Colors.white,
                          fontSize: 14,
                          fontWeight: FontWeight.w500,
                        ),
                      ),
                    ),
            ),
            SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Text(
                    currentAdmin?.displayName ?? t.adminFallback,
                    style: TextStyle(
                      color: Colors.white,
                      fontSize: 16,
                      fontWeight: FontWeight.w400,
                    ),
                  ),
                  Text(
                    _getAdminJoinDate(),
                    style: TextStyle(
                      color: Color(0xFF8E8E93),
                      fontSize: 13,
                      fontWeight: FontWeight.w400,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildJoinedHeader() {
    final visibleUsersCount = users.length - deletedUserIndexes.length;
    print(
        'Building joined header: ${users.length} total users, ${deletedUserIndexes.length} deleted, $visibleUsersCount visible');

    return Container(
      width: double.infinity,
      height: 26,
      margin: EdgeInsets.only(top: 8),
      padding: EdgeInsets.symmetric(horizontal: 16, vertical: 1),
      color: Color(0xFF1C1C1E),
      alignment: Alignment.centerLeft,
      child: Text(
        t.joinedHeader(visibleUsersCount),
        style: TextStyle(
          color: Colors.white,
          fontSize: 13,
          fontWeight: FontWeight.w400,
          letterSpacing: 0.5,
        ),
      ),
    );
  }

  Widget _buildUsersList() {
    List<MapEntry<int, User>> filteredUsers = users
        .asMap()
        .entries
        .where((entry) => !deletedUserIndexes.contains(entry.key))
        .toList();

    print(
        'Building users list: ${users.length} total users, ${filteredUsers.length} filtered users');

    if (filteredUsers.isEmpty) {
      return Container(
        padding: EdgeInsets.all(16),
        child: Center(
          child: Text(
            t.noUsersToDisplay,
            style: TextStyle(
              color: Color(0xFF8E8E93),
              fontSize: 16,
            ),
          ),
        ),
      );
    }

    return Container(
      padding: EdgeInsets.symmetric(horizontal: 16),
      child: Column(
        children: filteredUsers
            .map((entry) => _buildUserItem(entry.value, entry.key))
            .toList(),
      ),
    );
  }

  Widget _buildUserItem(User user, int originalIndex) {
    return Dismissible(
      key: Key('user_$originalIndex'),
      direction: DismissDirection.startToEnd,
      onDismissed: (direction) {
        setState(() {
          deletedUserIndexes.add(originalIndex);
        });
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(t.userDeleted),
            backgroundColor: Color(0xFF1C1C1E),
            duration: Duration(seconds: 2),
          ),
        );
      },
      background: Container(
        alignment: Alignment.centerLeft,
        padding: EdgeInsets.only(left: 20),
        color: Color(0xFFFF3B30),
        child: Text(
          t.delete,
          style: TextStyle(
            color: Colors.white,
            fontSize: 16,
            fontWeight: FontWeight.w500,
          ),
        ),
      ),
      child: Column(
        children: [
          Container(
            height: 44,
            child: Row(
              children: [
                Container(
                  width: 32,
                  height: 32,
                  decoration: BoxDecoration(
                    color: user.avatarColor,
                    shape: BoxShape.circle,
                    border: Border.all(
                      color: Color(0xFF3A3A3C),
                      width: 0.5,
                    ),
                  ),
                  child: user.avatarUrl.isNotEmpty
                      ? ClipOval(
                          child: Image.network(
                            user.avatarUrl,
                            headers: const {
                              'ngrok-skip-browser-warning': 'true',
                            },
                            width: 32,
                            height: 32,
                            fit: BoxFit.cover,
                            errorBuilder: (context, error, stackTrace) {
                              return Center(
                                child: Text(
                                  user.initials,
                                  style: TextStyle(
                                    color: Colors.white,
                                    fontSize: 14,
                                    fontWeight: FontWeight.w500,
                                  ),
                                ),
                              );
                            },
                            loadingBuilder: (context, child, loadingProgress) {
                              if (loadingProgress == null) return child;
                              return Center(
                                child: SizedBox(
                                  width: 16,
                                  height: 16,
                                  child: CircularProgressIndicator(
                                    strokeWidth: 2,
                                    color: Colors.white,
                                    value: loadingProgress.expectedTotalBytes !=
                                            null
                                        ? loadingProgress
                                                .cumulativeBytesLoaded /
                                            loadingProgress.expectedTotalBytes!
                                        : null,
                                  ),
                                ),
                              );
                            },
                          ),
                        )
                      : Center(
                          child: Text(
                            user.initials,
                            style: TextStyle(
                              color: Colors.white,
                              fontSize: 14,
                              fontWeight: FontWeight.w500,
                            ),
                          ),
                        ),
                ),
                SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Row(
                        children: [
                          Expanded(
                            child: Text(
                              user.displayName,
                              style: TextStyle(
                                color: Colors.white,
                                fontSize: 16,
                                fontWeight: FontWeight.w400,
                              ),
                              overflow: TextOverflow.ellipsis,
                            ),
                          ),
                        ],
                      ),
                      Text(
                        _formatLastSeen(user.lastSeen),
                        style: TextStyle(
                          color: Color(0xFF8E8E93),
                          fontSize: 13,
                          fontWeight: FontWeight.w400,
                        ),
                        overflow: TextOverflow.ellipsis,
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          SizedBox(height: 5),
          Container(
            height: 0.5,
            margin: EdgeInsets.only(left: 44),
            color: Color(0xFF3A3A3C),
          ),
        ],
      ),
    );
  }

  void _copyLink() {
    Clipboard.setData(ClipboardData(text: inviteLink));
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text(t.linkCopied),
        backgroundColor: Color(0xFF1C1C1E),
      ),
    );
  }

  void _shareLink() {
    print('Share link: $inviteLink');
  }
}
