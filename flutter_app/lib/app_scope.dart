import 'dart:convert';

import 'package:flutter/material.dart';

import 'config/api_config.dart';
import 'data/mock_store.dart';
import 'models/channel_models.dart';
import 'models/telegram_admin_models.dart';
import 'models/user_model.dart';
import 'services/telegram_admin_api.dart';

class AppController extends ChangeNotifier {
  AppController({this.dark = true, this.locale = const Locale('ru')});

  bool dark;
  Locale locale;
  bool live = false;
  final Set<String> removedSubscriberIds = <String>{};
  final TelegramAdminApi api = TelegramAdminApi();
  final Map<String, List<UserModel>> _linkMembers = {};

  ChannelModel channel = MockStore.channel;
  List<MemberInfo> admins = List<MemberInfo>.from(MockStore.admins);
  List<MemberInfo> subscribers = List<MemberInfo>.from(MockStore.subscribers);
  List<InviteLinkModel> inviteLinks = List<InviteLinkModel>.from(
    MockStore.inviteLinks,
  );
  List<ActivityEvent> activities = List<ActivityEvent>.from(
    MockStore.activities,
  );

  List<MemberInfo> get visibleSubscribers => subscribers
      .where((member) => !removedSubscriberIds.contains(member.id))
      .toList();

  String get descriptionShort {
    if (channel.description == MockStore.channel.description) {
      return MockStore.descriptionShort;
    }
    return channel.descriptionShort;
  }

  void setDark(bool value) {
    if (dark == value) return;
    dark = value;
    notifyListeners();
  }

  void toggleDark() {
    dark = !dark;
    notifyListeners();
  }

  void setLocale(Locale value) {
    if (locale == value) return;
    locale = value;
    notifyListeners();
  }

  void removeSubscriber(String id) {
    if (!removedSubscriberIds.add(id)) return;
    notifyListeners();
  }

  final Map<String, String> postReactions = <String, String>{};

  void setPostReaction(String postId, String emoji) {
    if (postReactions[postId] == emoji) return;
    postReactions[postId] = emoji;
    notifyListeners();
  }

  List<UserModel> membersForLink(InviteLinkModel link) {
    final cached = _linkMembers[_linkKey(link)];
    if (cached != null && cached.isNotEmpty) {
      return cached;
    }
    if (!live) {
      return MockStore.membersForLink(link);
    }
    final wanted = link.joinCount.clamp(1, 80);
    final matches = visibleSubscribers
        .where(
          (member) =>
              (member.inviteLink ?? '').isNotEmpty &&
              _sameLink(member.inviteLink!, link.link),
        )
        .toList();
    final out = <UserModel>[
      for (final member in matches)
        UserModel(
          id: member.id,
          userName: member.name,
          inviteLink: link.link,
          joinedAt: member.joinedAt,
          linkOwner: link.createdBy,
          avatarPath: member.imageUrl,
          isPremium: member.isPremium,
          emojiUrl: member.emojiUrl,
        ),
    ];
    if (out.isNotEmpty) {
      return out.take(wanted).toList();
    }
    return MockStore.membersForLink(link);
  }

  Future<void> loadLinkMembers(InviteLinkModel link) async {
    if (!live) return;
    final key = _linkKey(link);
    if (_linkMembers.containsKey(key)) return;
    try {
      final candidates = <String>{
        link.link,
        link.id,
        if (!link.link.startsWith('http')) 'https://${link.link}',
      };
      var rows = <LinkMember>[];
      for (final candidate in candidates.where((value) => value.isNotEmpty)) {
        rows = await api.getLinkMembers(candidate);
        if (rows.isNotEmpty) break;
      }
      if (rows.isEmpty) return;
      _linkMembers[key] = [
        for (final member in rows)
          UserModel(
            id: '${member.id}',
            userName: member.displayName,
            inviteLink: link.link,
            joinedAt: _parseDate(member.joinDate),
            linkOwner: link.createdBy,
            avatarPath: member.avatarUrl,
            isPremium: member.isPremium,
            emojiUrl: member.emojiUrl,
          ),
      ];
      notifyListeners();
    } catch (_) {}
  }

  Future<void> refresh() async {
    final ok = await api.health();
    if (!ok) {
      live = false;
      return;
    }

    try {
      final info = await api.getChannelInfo();
      final adminRows = await api.getAdmins();
      final userRows = await api.getUsers(
        channelId: info.id == 0 ? null : info.id,
        includeAdmins: false,
        limit: 400,
      );
      final linkRows = await api.getInviteLinks(
        channelId: info.id == 0 ? null : info.id,
      );
      final actionRows = await api.getRecentActions();

      final subscriberCount = info.participantsCount > 0
          ? info.participantsCount
          : (info.subscribersInDb > 0
                ? info.subscribersInDb
                : MockStore.channel.subscriberCount);

      channel = ChannelModel(
        title: info.title.isEmpty ? MockStore.channel.title : info.title,
        subscriberCount: subscriberCount,
        adminCount: info.adminCount > 0 ? info.adminCount : adminRows.length,
        starBalance: info.starsBalance > 0
            ? info.starsBalance
            : MockStore.channel.starBalance,
        description: info.description.isEmpty
            ? MockStore.channel.description
            : info.description,
        contactUsername: info.username.isEmpty
            ? MockStore.channel.contactUsername
            : '@${info.username.replaceAll('@', '')}',
        inviteLinkCount: info.activeLinksCount > 0
            ? info.activeLinksCount
            : linkRows.length,
        reactionCount: MockStore.channel.reactionCount,
        isPrivate: info.isPrivate,
        avatarUrl: info.avatarUrl,
      );

      admins = [
        for (var i = 0; i < adminRows.length; i++)
          _memberFromAdmin(adminRows[i], owner: i == 0),
      ];
      if (admins.isEmpty) {
        admins = List<MemberInfo>.from(MockStore.admins);
      }

      final liveSubscribers = [
        ...admins,
        for (final user in userRows) _memberFromApiUser(user),
      ];
      subscribers = liveSubscribers.isEmpty
          ? List<MemberInfo>.from(MockStore.subscribers)
          : liveSubscribers;

      final mappedLinks = [
        for (var i = 0; i < linkRows.length; i++)
          _inviteFromApi(linkRows[i], primary: i == 0),
      ];
      inviteLinks = mappedLinks.isEmpty
          ? List<InviteLinkModel>.from(MockStore.inviteLinks)
          : mappedLinks;

      final namesById = <String, String>{
        for (final member in subscribers) member.id: member.name,
      };
      final mappedActions = [
        for (final action in actionRows)
          _activityFromApi(action, namesById: namesById),
      ].whereType<ActivityEvent>().toList();
      activities = mappedActions.isNotEmpty
          ? mappedActions
          : _joinsFromSubscribers(subscribers);

      live = true;
      _linkMembers.clear();
      notifyListeners();
    } catch (_) {
      live = false;
    }
  }

  static MemberInfo _memberFromAdmin(AdminUser user, {required bool owner}) {
    return MemberInfo(
      id: '${user.id}',
      name: user.name.isEmpty ? user.username : user.name,
      joinedAt: _parseDate(user.joinDate),
      lastSeen: owner ? 'в сети' : 'был недавно',
      role: owner ? 'Владелец' : 'Администратор',
      isPremium: user.isPremium,
      imageUrl: user.avatarUrl,
      emojiUrl: ApiConfig.emojiUrl(user.emojiStatusId),
    );
  }

  static MemberInfo _memberFromApiUser(ApiUser user) {
    return MemberInfo(
      id: '${user.id}',
      name: user.name.isEmpty ? user.username : user.name,
      joinedAt: _parseDate(user.joinDate),
      lastSeen: user.lastSeen.isEmpty ? 'был(а) недавно' : user.lastSeen,
      isPremium: user.isPremium,
      inviteLink: user.inviteLink,
      imageUrl: user.avatarUrl,
      emojiUrl: ApiConfig.emojiUrl(user.emojiStatusId),
    );
  }

  static InviteLinkModel _inviteFromApi(
    InviteLink link, {
    required bool primary,
  }) {
    return InviteLinkModel(
      id: link.link,
      title: link.title,
      link: link.link.replaceFirst('https://', ''),
      joinCount: link.displayCount > 0 ? link.displayCount : link.usageCount,
      createdBy: link.creatorName.isEmpty ? 'Валерий' : link.creatorName,
      createdAt: _parseDate(link.createdDate),
      isPrimary: primary,
    );
  }

  static ActivityEvent? _activityFromApi(
    RecentAction action, {
    required Map<String, String> namesById,
  }) {
    final payload = _decodeData(action.data);
    var name =
        (payload['userName'] ??
                payload['name'] ??
                payload['user'] ??
                payload['first_name'] ??
                '')
            .toString()
            .trim();
    name = name.isNotEmpty
        ? name
        : (namesById['${action.userId}'] ??
              namesById['${action.targetId}'] ??
              '');
    if (name.isEmpty && action.userId != null) {
      name = 'User ${action.userId}';
    }
    if (name.isEmpty) {
      return null;
    }
    final type = '${action.actionType} ${payload['type'] ?? ''}'.toLowerCase();
    final kind = type.contains('leave') || type.contains('kick')
        ? ActivityKind.left
        : type.contains('approv') || type.contains('request')
        ? ActivityKind.approved
        : ActivityKind.joined;
    return ActivityEvent(
      userName: name,
      kind: kind,
      dateTime: _parseDate(action.date),
      link: (payload['link'] ?? payload['invite_link'])?.toString(),
      requestName: payload['requestName']?.toString(),
      emoji: (payload['emoji'] ?? '').toString(),
    );
  }

  static List<ActivityEvent> _joinsFromSubscribers(List<MemberInfo> members) {
    final events = [
      for (final member in members)
        if (member.role == null)
          ActivityEvent(
            userName: member.name,
            kind: ActivityKind.joined,
            dateTime: member.joinedAt,
            link: member.inviteLink,
          ),
    ];
    events.sort((a, b) => b.dateTime.compareTo(a.dateTime));
    if (events.isEmpty) {
      return List<ActivityEvent>.from(MockStore.activities);
    }
    return events.take(80).toList();
  }

  static Map<String, dynamic> _decodeData(String raw) {
    if (raw.trim().isEmpty) return const {};
    try {
      final decoded = jsonDecode(raw);
      if (decoded is Map<String, dynamic>) return decoded;
      if (decoded is Map) return Map<String, dynamic>.from(decoded);
    } catch (_) {}
    return const {};
  }

  static DateTime _parseDate(String raw) {
    return DateTime.tryParse(raw.replaceFirst(' ', 'T')) ??
        DateTime(2026, 5, 8, 20, 15);
  }

  static bool _sameLink(String a, String b) {
    String norm(String value) =>
        value.replaceAll('https://', '').replaceAll('http://', '');
    return norm(a) == norm(b);
  }

  static String _linkKey(InviteLinkModel link) {
    return link.link.isNotEmpty ? link.link : link.id;
  }
}

class AppScope extends InheritedNotifier<AppController> {
  const AppScope({
    super.key,
    required AppController controller,
    required super.child,
  }) : super(notifier: controller);

  static AppController of(BuildContext context) {
    final scope = context.dependOnInheritedWidgetOfExactType<AppScope>();
    assert(scope != null, 'AppScope missing');
    return scope!.notifier!;
  }
}
