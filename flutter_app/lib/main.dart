// main.dart
import 'package:flutter/material.dart';
import 'package:flutter/cupertino.dart';
import 'package:flutter/services.dart';
import 'dart:math';
import 'dart:async';
import 'dart:convert';
import 'package:http/http.dart' as http;

// РќРѕРІРёР№ РєР»Р°СЃ Р±Р°С‚Р°СЂРµС— Р· Cupertino Icons
class BatteryIcon extends StatelessWidget {
  final double charge; // 0.0 - 1.0
  final bool isCharging;

  const BatteryIcon({Key? key, required this.charge, this.isCharging = false}) : super(key: key);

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
    return title.isNotEmpty ? title : 'Р”Р»СЏ РґСЂСѓР·РµР№';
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
    if (name.isEmpty) return username.isNotEmpty ? username[0].toUpperCase() : 'A';
    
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
      Color(0xFF5BA0F2), Color(0xFF4CD964), Color(0xFFFF3B30), Color(0xFFFF9500),
      Color(0xFFFFCC00), Color(0xFF007AFF), Color(0xFF5856D6), Color(0xFFAF52DE),
      Color(0xFFFF2D92), Color(0xFF00C7BE), Color(0xFF34C759), Color(0xFF8E8E93),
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

  User.legacy(String name, String joinDate, Color avatarColor) : 
    this(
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
      return "Р±С‹Р»(Р°) РЅРµРґР°РІРЅРѕ";
    }
    
    try {
      final lastSeenDate = DateTime.parse(lastSeen!);
      final now = DateTime.now();
      final difference = now.difference(lastSeenDate);
      
      if (difference.inMinutes < 5) {
        return "РІ СЃРµС‚Рё";
      } else if (difference.inMinutes < 60) {
        return "Р±С‹Р»(Р°) ${difference.inMinutes} РјРёРЅ РЅР°Р·Р°Рґ";
      } else if (difference.inHours < 24) {
        return "Р±С‹Р»(Р°) ${difference.inHours} С‡Р°СЃРѕРІ РЅР°Р·Р°Рґ";
      } else {
        final months = [
          'СЏРЅРІ', 'С„РµРІ', 'РјР°СЂ', 'Р°РїСЂ', 'РјР°Р№', 'РёСЋРЅ',
          'РёСЋР»', 'Р°РІРі', 'СЃРµРЅ', 'РѕРєС‚', 'РЅРѕСЏ', 'РґРµРє'
        ];
        return "Р±С‹Р»(Р°) ${lastSeenDate.day} ${months[lastSeenDate.month - 1]}";
      }
    } catch (e) {
      return "Р±С‹Р»(Р°) РЅРµРґР°РІРЅРѕ";
    }
  }
}

class TelegramApiService {
  static const String baseUrl = 'http://127.0.0.1:8000/api';
  
  static Future<List<Map<String, dynamic>>> getAdminChannels() async {
    try {
      final response = await http.get(Uri.parse('$baseUrl/channels'));
      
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
      final response = await http.get(Uri.parse('$baseUrl/admins'));
      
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

      final response = await http.get(Uri.parse(url));
      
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

  static Future<List<User>> getChannelUsers({String? inviteLink, int? channelId, int limit = 100}) async {
    try {
      String url = '$baseUrl/users?limit=$limit';
      if (inviteLink != null && inviteLink.isNotEmpty) {
        url += '&invite_link=${Uri.encodeComponent(inviteLink)}';
      }
      if (channelId != null) {
        url += '&channel_id=$channelId';
      }
      
      print('Fetching users from: $url');
      final response = await http.get(Uri.parse(url));
      
      print('Response status: ${response.statusCode}');
      print('Response body: ${response.body.substring(0, response.body.length > 200 ? 200 : response.body.length)}...');
      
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

  static Future<List<User>> getUsersByInviteLink(String inviteLink, {int? channelId}) async {
    return getChannelUsers(inviteLink: inviteLink, channelId: channelId);
  }

  static Future<bool> updateLinkAdmin(String inviteLink, int adminId) async {
    try {
      final response = await http.put(
        Uri.parse('$baseUrl/invite-links/${Uri.encodeComponent(inviteLink)}/admin'),
        headers: {'Content-Type': 'application/json'},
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
      final response = await http.get(Uri.parse('$baseUrl/analytics'));
      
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
      final response = await http.post(Uri.parse('$baseUrl/sync-invite-stats'));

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
  
  static Future<bool> assignUsersManually() async {
    try {
      final response = await http.post(Uri.parse('$baseUrl/assign-users'));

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
    return 'http://127.0.0.1:8000/api/avatars/$avatarPath';
  }
}

class RealisticUserGenerator {
  static final Random _random = Random();
  
  static final List<String> _realNames = [
    'РЎРµСЂРіРµР№ РќРёРєРѕР»Р°РµРІРёС‡', 'Qudrat OBIDJONOV', 'Р›РёР·Р°', 'Р•Р»РµРЅР°', 'Yazgeldiyew777',
    'Ser', 'Р”Р°РІРёРґ', 'Not simple001', 'LEV', 'Roman', 'РђСЂС‚РµРј', 'Р•РґСѓР°СЂРґ Р•СЂРµРјРµРµРІ',
    'Bora', 'Vitalii', 'РњР°РєСЃ', 'Р”РµРЅРёСЃ', 'РљРёСЂРёР»Р» РўР°СЂР°СЃСЋРє', 'РњР°СЂРёРЅР°', 'Р®СЂРёР№ Р›СѓРїРёРЅРѕСЃ',
    'РљРѕРЅСЃС‚Р°РЅС‚РёРЅ РЎРјРёСЂРЅРѕРІ', 'Р СѓСЃРёРє', 'HOLIWOOD', 'Anerakko', 'Grigoriy', 'Р®СЂР°',
    'РќР°Р·Р°СЂ Р—Р°РІР°Р»СЊРЅСЋРє', 'Xansaxatov02', 'Р СѓСЃР»Р°РЅ', 'РћР»СЏ', 'РќР°РґСЏ', 'alisa', 
    'Р•РІРіРµРЅРёР№ Р”РјРёС‚СЂРѕРІРёС‡', 'Tanya Ivanishyna', 'Dias Nazymbekovich', 'Р РѕСЃС‚РёРє',
    'Farxad', 'РћР»РµРєСЃР°РЅРґСЂ Р‘РѕРЅРґР°СЂРµРЅРєРѕ', 'mediknka', 'Eugene K', 'РђРЅРґСЂРµР№',
    'РђР»РµРєСЃР°РЅРґСЂ РњР°Р»С‹С€РµРІ', 'FREAKHEAD', 'Р›С‘С…Р° Р‘С‹Р»РёРЅ', 'SkyFoxy', 'Letych',
    'Rashford', 'Р®СЂРёР№ Р›', 'Jury Eresmann', 'Kaddafi', 'Zooro2', 'Kilmer Kilmerov',
    'EVGENII', 'Р’РђР Р', 'Destiny', 'РСЃР»Р°Рј', 'РќРёРєРѕР»Р°Р№ РљРѕРІР°Р»РµРЅРєРѕ', 'Murat SARI',
    'РћР»РµРєСЃС–Р№', 'РђРЅРЅР° РљРѕРІР°Р»РµРЅРєРѕ', 'Р”РјРёС‚СЂРѕ', 'РСЂРёРЅР° РџРµС‚СЂРѕРІР°', 'РњР°РєСЃРёРј РЎР°РІС‡РµРЅРєРѕ',
    'РљР°С‚РµСЂРёРЅР°', 'Р’Р»Р°РґРёСЃР»Р°РІ', 'РЎРѕС„С–СЏ Р†РІР°РЅРѕРІР°', 'РђСЂС‚СѓСЂ', 'РњР°СЂС–СЏ Р›РµРІС‡РµРЅРєРѕ',
    'Р‘РѕРіРґР°РЅ', 'РќР°С‚Р°Р»С–СЏ', 'РљРёСЂРёР»Рѕ', 'Р’С–РєС‚РѕСЂС–СЏ РњРµР»СЊРЅРёРє', 'Р РѕРјР°РЅ Р“СЂРёС†РµРЅРєРѕ'
  ];
  
  static final List<String> _nicknames = [
    'KSV', 'Oleksiy', 'ALM', 'pro_gamer', 'crypto_king', 'ua_patriot',
    'night_owl', 'code_master', 'music_lover', 'travel_bug', 'foodie_life',
    'sport_fan', 'book_worm', 'movie_buff', 'tech_geek', 'art_soul',
    'dreamer777', 'rebel_heart', 'free_spirit', 'urban_legend'
  ];
  
  static final List<String> _profileEmojis = [
    'в­ђ', 'рџ”Ґ', 'вљЎ', 'рџ’Ћ', 'рџљЂ', 'рџЊџ', 'рџ’«', 'рџЋЇ', 'рџЏ†', 'рџҐ‡',
    'рџ’Є', 'рџЋЄ', 'рџЋЁ', 'рџЋµ', 'рџЋё', 'рџЋ®', 'рџ“±', 'рџ’»', 'рџЊЌ', 'рџЋ­',
    'рџЋ¬', 'рџ“ё', 'рџЋ¤', 'рџЏЂ', 'рџЊє', 'рџЊё', 'рџ¦‹', 'вќ„пёЏ', 'вЂпёЏ', 'рџЊ™'
  ];
  
  static final List<Color> _telegramColors = [
    Color(0xFF5BA0F2), Color(0xFF4CD964), Color(0xFFFF3B30), Color(0xFFFF9500),
    Color(0xFFFFCC00), Color(0xFF007AFF), Color(0xFF5856D6), Color(0xFFAF52DE),
    Color(0xFFFF2D92), Color(0xFF00C7BE), Color(0xFF34C759), Color(0xFF8E8E93),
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
    Color avatarColor = _telegramColors[_random.nextInt(_telegramColors.length)];
    String joinDate = _generateRealisticDate();
    
    return User.legacy(name, joinDate, avatarColor);
  }
  
  static String _generateRealisticName() {
    double nameType = _random.nextDouble();
    
    if (nameType < 0.7) {
      String baseName = _realNames[_random.nextInt(_realNames.length)];
      if (_random.nextDouble() < 0.15) {
        baseName += ' ${_profileEmojis[_random.nextInt(_profileEmojis.length)]}';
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
      'СЏРЅРІ', 'С„РµРІ', 'РјР°СЂ', 'Р°РїСЂ', 'РјР°Р№', 'РёСЋРЅ',
      'РёСЋР»', 'Р°РІРі', 'СЃРµРЅ', 'РѕРєС‚', 'РЅРѕСЏ', 'РґРµРє'
    ];
    
    int hour = _random.nextDouble() < 0.7 ? 8 + _random.nextInt(15) : _random.nextInt(24);
    int minute = _random.nextInt(60);
    
    return '${date.day} ${months[date.month - 1]}. ${date.year} РІ ${hour.toString().padLeft(2, '0')}:${minute.toString().padLeft(2, '0')}';
  }
}

void main() {
  runApp(MyApp());
}

class MyApp extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Telegram Style',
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
      home: Center(
        child: Container(
          width: 390,
          height: 844,
          decoration: BoxDecoration(
            color: Color(0xFF000000),
            border: Border.all(color: Colors.grey.shade800, width: 1),
          ),
          child: TelegramStylePage(),
        ),
      ),
      debugShowCheckedModeBanner: false,
    );
  }
}

class TelegramStylePage extends StatefulWidget {
  @override
  _TelegramStylePageState createState() => _TelegramStylePageState();
}

class _TelegramStylePageState extends State<TelegramStylePage> with TickerProviderStateMixin {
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
  
  Color _generateColorFromId(int id) {
    final colors = [
      Color(0xFF5BA0F2), Color(0xFF4CD964), Color(0xFFFF3B30), Color(0xFFFF9500),
      Color(0xFFFFCC00), Color(0xFF007AFF), Color(0xFF5856D6), Color(0xFFAF52DE),
      Color(0xFFFF2D92), Color(0xFF00C7BE), Color(0xFF34C759), Color(0xFF8E8E93),
      Color(0xFFA2845E),
    ];
    return colors[id % colors.length];
  }

  String _getAdminJoinDate() {
    if (currentAdmin?.joinDate == null || currentAdmin!.joinDate.isEmpty) {
      return "Р±С‹Р»(Р°) РЅРµРґР°РІРЅРѕ";
    }
    
    try {
      final joinDate = DateTime.parse(currentAdmin!.joinDate);
      final months = [
        'СЏРЅРІ', 'С„РµРІ', 'РјР°СЂ', 'Р°РїСЂ', 'РјР°Р№', 'РёСЋРЅ',
        'РёСЋР»', 'Р°РІРі', 'СЃРµРЅ', 'РѕРєС‚', 'РЅРѕСЏ', 'РґРµРє'
      ];
      
      return '${joinDate.day} ${months[joinDate.month - 1]}. ${joinDate.year} РІ ${joinDate.hour.toString().padLeft(2, '0')}:${joinDate.minute.toString().padLeft(2, '0')}';
    } catch (e) {
      return "4 РёСЋР». 2025 РІ 03:16";
    }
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
    
    _signalTimer = Timer.periodic(Duration(seconds: 30 + Random().nextInt(31)), (timer) {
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
      currentTime = "${now.hour.toString().padLeft(2, '0')}:${now.minute.toString().padLeft(2, '0')}";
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
            loadedChannels.any((channel) => channel['id'] == resolvedChannel!['id']);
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
          channelName = currentInviteLink!.channelName;
          joinedCount = currentInviteLink!.totalUsers.toString();
        } else if (currentInviteLink != null) {
          final updatedLink = inviteLinks.firstWhere(
            (link) => link.link == currentInviteLink!.link,
            orElse: () => currentInviteLink!,
          );
          currentInviteLink = updatedLink;
          inviteLink = currentInviteLink!.link;
          channelName = currentInviteLink!.channelName;
          joinedCount = currentInviteLink!.totalUsers.toString();
        } else if (inviteLinks.isEmpty) {
          inviteLink = "";
          channelName = currentChannel?['title'] ?? "";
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
        channelName = currentChannel?['title'] ?? "";
        isLoading = false;
      });
    }
  }
  
  Future<void> _loadUsersForCurrentLink() async {
    try {
      print('Loading users for current link...');
      List<User> loadedUsers;
      
      if (currentInviteLink != null && currentInviteLink!.link.isNotEmpty) {
        print('Loading users for specific invite link: ${currentInviteLink!.link}');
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

  static Future<bool> syncTelegramData() async {
    try {
      final response = await http.post(Uri.parse('$baseUrl/sync-telegram'));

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
  
  void _showChannelSelector() async {
    if (adminChannels.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text('РљР°РЅР°Р»Рё РЅРµ Р·Р°РІР°РЅС‚Р°Р¶РµРЅС–'), backgroundColor: Color(0xFF1C1C1E)),
      );
      return;
    }

    final selectedChannel = await showDialog<Map<String, dynamic>>(
      context: context,
      builder: (context) => AlertDialog(
        backgroundColor: Color(0xFF1C1C1E),
        title: Text('Р’РёР±РµСЂС–С‚СЊ РєР°РЅР°Р»', style: TextStyle(color: Colors.white)),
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
                  width: 40, height: 40,
                  decoration: BoxDecoration(color: Color(0xFF007AFF), borderRadius: BorderRadius.circular(8)),
                  child: Icon(CupertinoIcons.chat_bubble_2, color: Colors.white, size: 20),
                ),
                title: Text(channel['title'] ?? 'Unknown Channel', style: TextStyle(color: Colors.white, fontSize: 16)),
                subtitle: Text('${channel['participants_count'] ?? 0} РїС–РґРїРёСЃРЅРёРєС–РІ', style: TextStyle(color: Color(0xFF8E8E93), fontSize: 12)),
                trailing: isSelected ? Icon(Icons.check_circle, color: Color(0xFF007AFF)) : null,
                onTap: () => Navigator.of(context).pop(channel),
              );
            },
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: Text('Р’С–РґРјС–РЅР°', style: TextStyle(color: Color(0xFF8E8E93))),
          ),
        ],
      ),
    );

    if (selectedChannel != null && selectedChannel['id'] != currentChannel?['id']) {
      await _switchToChannel(selectedChannel);
    }
  }

  Future<void> _switchToChannel(Map<String, dynamic> newChannel) async {
    setState(() {
      isLoading = true;
      currentChannel = newChannel;
      channelName = newChannel['title'] ?? 'Unknown Channel';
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
          content: Text('РџРµСЂРµРєР»СЋС‡РµРЅРѕ РЅР°: ${newChannel['title']}'),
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
          content: Text('РћС€РёР±РєР° РїРµСЂРµРєР»СЋС‡РµРЅРёСЏ РєР°РЅР°Р»Р°'),
          backgroundColor: Color(0xFFFF3B30),
        ),
      );
    }
  }

  void _showInviteLinkSelector() async {
    print('Showing invite link selector. Available links: ${inviteLinks.length}');
    
    if (inviteLinks.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text('Р—Р°РїСЂРѕС€СѓРІР°Р»СЊРЅС– РїРѕСЃРёР»Р°РЅРЅСЏ РЅРµ Р·Р°РІР°РЅС‚Р°Р¶РµРЅС–'),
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
      print('Selected new invite link: ${selectedLink.displayTitle}');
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
            'Р’С‹Р±РµСЂРёС‚Рµ СЃСЃС‹Р»РєСѓ',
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
                    link.displayTitle,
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
                        link.channelName,
                        style: TextStyle(
                          color: Color(0xFF8E8E93),
                          fontSize: 14,
                        ),
                      ),
                      Text(
                        '${link.totalUsers} СѓС‡Р°СЃС‚РЅРёРєРѕРІ',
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
                    print('Tapped on link: ${link.displayTitle}');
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
                'РћС‚РјРµРЅР°',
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
      channelName = newLink.channelName;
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
          content: Text('РџРµСЂРµРєР»СЋС‡РµРЅРѕ РЅР°: ${newLink.displayTitle}'),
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
          content: Text('РћС€РёР±РєР° Р·Р°РіСЂСѓР·РєРё РґР°РЅРЅС‹С…'),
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
          content: Text('РђРґРјРёРЅРёСЃС‚СЂР°С‚РѕСЂС‹ РЅРµ Р·Р°РіСЂСѓР¶РµРЅС‹'),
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
      final success = await TelegramApiService.updateLinkAdmin(inviteLink, selectedAdmin.id);
      if (success) {
        setState(() {
          currentAdmin = selectedAdmin;
        });
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('РђРґРјРёРЅРёСЃС‚СЂР°С‚РѕСЂ РёР·РјРµРЅРµРЅ'),
            backgroundColor: Color(0xFF1C1C1E),
          ),
        );
      } else {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text('РћС€РёР±РєР° РёР·РјРµРЅРµРЅРёСЏ Р°РґРјРёРЅРёСЃС‚СЂР°С‚РѕСЂР°'),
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
      case 'create_link':
        _showCreateLinkPage();
        break;
    }
  }

  void _showCreateLinkPage() {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text('РџРµСЂРµС…С–Рґ РЅР° СЃС‚РѕСЂС–РЅРєСѓ СЃС‚РІРѕСЂРµРЅРЅСЏ РїРѕСЃРёР»Р°РЅРЅСЏ'),
        backgroundColor: Color(0xFF007AFF),
      ),
    );
  }

  void _showChannelSwitcher() {
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text('Р’РёР±С–СЂ РєР°РЅР°Р»Сѓ'),
        backgroundColor: Color(0xFF007AFF),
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
            'Р’С‹Р±РµСЂРёС‚Рµ Р°РґРјРёРЅРёСЃС‚СЂР°С‚РѕСЂР°',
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
                'РћС‚РјРµРЅР°',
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
              _buildStatusBar(),
              _buildStickyHeader(),
              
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
              
              Container(
                height: 3,
                width: double.infinity,
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(1.5),
                ),
                margin: EdgeInsets.only(bottom: 8, left: 150, right: 150),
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
                BatteryIcon(charge: batteryLevel / 100.0, isCharging: batteryLevel > 60),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildStickyHeader() {
    return Container(
      decoration: BoxDecoration(
        color: Color(0xFF1C1C1E),
        borderRadius: BorderRadius.only(
          topLeft: Radius.circular(12),
          topRight: Radius.circular(12),
        ),
      ),
      child: Container(
        padding: EdgeInsets.only(
          left: 16,
          right: 16,
          top: 10,
          bottom: 10,
        ),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            PopupMenuButton<String>(
              icon: Text(
                "РР·Рј.",
                style: TextStyle(
                  color: Color(0xFF007AFF),
                  fontSize: 17,
                  fontWeight: FontWeight.w400,
                ),
              ),
              color: Color(0xFF2C2C2E),
              elevation: 8,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(12),
              ),
              offset: Offset(0, 40),
              onSelected: (String value) {
                _handleMenuAction(value);
              },
              itemBuilder: (BuildContext context) => [
                PopupMenuItem<String>(
                  value: 'refresh',
                  child: Row(
                    children: [
                      Icon(CupertinoIcons.refresh, color: Color(0xFF007AFF), size: 20),
                      SizedBox(width: 12),
                      Text('РћРЅРѕРІРёС‚Рё РґР°РЅС–', style: TextStyle(color: Colors.white, fontSize: 16)),
                    ],
                  ),
                ),
                PopupMenuItem<String>(
                  value: 'create_link',
                  child: Row(
                    children: [
                      Icon(CupertinoIcons.link, color: Color(0xFF007AFF), size: 20),
                      SizedBox(width: 12),
                      Text('РЎС‚РІРѕСЂРёС‚Рё РїРѕСЃРёР»Р°РЅРЅСЏ', style: TextStyle(color: Colors.white, fontSize: 16)),
                    ],
                  ),
                ),
                PopupMenuItem<String>(
                  value: 'switch_channel',
                  child: Row(
                    children: [
                      Icon(CupertinoIcons.arrow_2_squarepath, color: Color(0xFF007AFF), size: 20),
                      SizedBox(width: 12),
                      Text('Р—РјС–РЅРёС‚Рё РєР°РЅР°Р»', style: TextStyle(color: Colors.white, fontSize: 16)),
                    ],
                  ),
                ),
                
              ],
            ),
            
            Text(
              channelName.isNotEmpty ? channelName : "Р”Р»СЏ РґСЂСѓР·РµР№",
              style: TextStyle(
                color: Colors.white,
                fontSize: 17,
                fontWeight: FontWeight.w600,
              ),
            ),
            
            Text(
              "Р“РѕС‚РѕРІРѕ",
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
                  child: _buildActionButton("РљРѕРїРёСЂРѕРІР°С‚СЊ", _copyLink),
                ),
                SizedBox(width: 12),
                Expanded(
                  child: _buildActionButton("РџРѕРґРµР»РёС‚СЊСЃСЏ", _shareLink),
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
              "РЎРЎР«Р›РљРђ РЎРћР—Р”РђРќРђ",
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
                color: currentAdmin != null ? _generateColorFromId(currentAdmin!.id) : Color(0xFF007AFF),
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
                        width: 32,
                        height: 32,
                        fit: BoxFit.cover,
                        errorBuilder: (context, error, stackTrace) {
                          return Center(
                            child: Text(
                              currentAdmin?.initials ?? "Рђ",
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
                                value: loadingProgress.expectedTotalBytes != null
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
                        currentAdmin?.initials ?? "Рђ",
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
                    currentAdmin?.displayName ?? "РђРґРјРёРЅРёСЃС‚СЂР°С‚РѕСЂ",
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
    print('Building joined header: ${users.length} total users, ${deletedUserIndexes.length} deleted, $visibleUsersCount visible');
    
    return Container(
      width: double.infinity,
      height: 26,
      margin: EdgeInsets.only(top: 8),
      padding: EdgeInsets.symmetric(horizontal: 16, vertical: 1),
      color: Color(0xFF1C1C1E),
      alignment: Alignment.centerLeft,
      child: Text(
        "$visibleUsersCount РџР РРЎРћР•Р”РРќРР›РРЎР¬",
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
    
    print('Building users list: ${users.length} total users, ${filteredUsers.length} filtered users');
    
    if (filteredUsers.isEmpty) {
      return Container(
        padding: EdgeInsets.all(16),
        child: Center(
          child: Text(
            'РќРµС‚ РїРѕР»СЊР·РѕРІР°С‚РµР»РµР№ РґР»СЏ РѕС‚РѕР±СЂР°Р¶РµРЅРёСЏ',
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
        children: filteredUsers.map((entry) => _buildUserItem(entry.value, entry.key)).toList(),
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
            content: Text('РџРѕР»СЊР·РѕРІР°С‚РµР»СЊ СѓРґР°Р»РµРЅ'),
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
          'Delete',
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
                                    value: loadingProgress.expectedTotalBytes != null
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
                        user.displayLastSeen,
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
        content: Text('РЎСЃС‹Р»РєР° СЃРєРѕРїРёСЂРѕРІР°РЅР°'),
        backgroundColor: Color(0xFF1C1C1E),
      ),
    );
  }

  void _shareLink() {
    print('Share link: $inviteLink');
  }
}
