import '../config/api_config.dart';

class ChannelInfo {
  const ChannelInfo({
    required this.id,
    required this.title,
    required this.username,
    required this.description,
    required this.avatarUrl,
    required this.participantsCount,
    required this.adminCount,
    required this.subscribersInDb,
    required this.activeLinksCount,
    required this.starsBalance,
    required this.isPrivate,
    required this.linkedChatId,
  });

  final int id;
  final String title;
  final String username;
  final String description;
  final String avatarUrl;
  final int participantsCount;
  final int adminCount;
  final int subscribersInDb;
  final int activeLinksCount;
  final int starsBalance;
  final bool isPrivate;
  final int? linkedChatId;

  factory ChannelInfo.fromJson(Map<String, dynamic> json) {
    final info = json['info'] is Map
        ? Map<String, dynamic>.from(json['info'] as Map)
        : json;

    return ChannelInfo(
      id: (info['id'] as num?)?.toInt() ?? 0,
      title: (info['title'] ?? '') as String,
      username: (info['username'] ?? '') as String,
      description: (info['description'] ?? '') as String,
      avatarUrl: ApiConfig.resolveUrl(info['avatarUrl'] as String?),
      participantsCount: (info['participantsCount'] as num?)?.toInt() ?? 0,
      adminCount: (info['adminCount'] as num?)?.toInt() ?? 0,
      subscribersInDb: (info['subscribersInDb'] as num?)?.toInt() ?? 0,
      activeLinksCount: (info['activeLinksCount'] as num?)?.toInt() ?? 0,
      starsBalance: (info['starsBalance'] as num?)?.toInt() ?? 0,
      isPrivate: info['isPrivate'] == true,
      linkedChatId: (info['linkedChatId'] as num?)?.toInt(),
    );
  }
}

class AdminUser {
  const AdminUser({
    required this.id,
    required this.name,
    required this.username,
    required this.avatarUrl,
    required this.joinDate,
    required this.isPremium,
    required this.emojiStatusId,
  });

  final int id;
  final String name;
  final String username;
  final String avatarUrl;
  final String joinDate;
  final bool isPremium;
  final int? emojiStatusId;

  factory AdminUser.fromJson(Map<String, dynamic> json) {
    return AdminUser(
      id: (json['id'] as num?)?.toInt() ?? 0,
      name: (json['name'] ?? '') as String,
      username: (json['username'] ?? '') as String,
      avatarUrl: ApiConfig.avatarUrl(json['avatarPath'] as String?),
      joinDate: (json['joinDate'] ?? '') as String,
      isPremium: json['isPremium'] == true,
      emojiStatusId: (json['emojiStatusId'] as num?)?.toInt(),
    );
  }
}

class ApiUser {
  const ApiUser({
    required this.id,
    required this.name,
    required this.username,
    required this.avatarUrl,
    required this.joinDate,
    required this.lastSeen,
    required this.isPremium,
    required this.isAdmin,
    required this.inviteLink,
    required this.emojiStatusId,
  });

  final int id;
  final String name;
  final String username;
  final String avatarUrl;
  final String joinDate;
  final String lastSeen;
  final bool isPremium;
  final bool isAdmin;
  final String inviteLink;
  final int? emojiStatusId;

  factory ApiUser.fromJson(Map<String, dynamic> json) {
    return ApiUser(
      id: (json['id'] as num?)?.toInt() ?? 0,
      name: (json['name'] ?? '') as String,
      username: (json['username'] ?? '') as String,
      avatarUrl: ApiConfig.avatarUrl(json['avatarPath'] as String?),
      joinDate: (json['joinDate'] ?? '') as String,
      lastSeen: (json['lastSeen'] ?? '') as String,
      isPremium: json['isPremium'] == true,
      isAdmin: json['isAdmin'] == true,
      inviteLink: (json['inviteLink'] ?? '') as String,
      emojiStatusId: (json['emojiStatusId'] as num?)?.toInt(),
    );
  }
}

class InviteLink {
  const InviteLink({
    required this.link,
    required this.title,
    required this.usageCount,
    required this.displayCount,
    required this.isActive,
    required this.creatorName,
    required this.creatorAvatar,
    required this.channelId,
    required this.createdDate,
  });

  final String link;
  final String title;
  final int usageCount;
  final int displayCount;
  final bool isActive;
  final String creatorName;
  final String creatorAvatar;
  final int? channelId;
  final String createdDate;

  factory InviteLink.fromJson(Map<String, dynamic> json) {
    return InviteLink(
      link: (json['link'] ?? '') as String,
      title: (json['title'] ?? '') as String,
      usageCount: (json['usageCount'] as num?)?.toInt() ?? 0,
      displayCount: (json['displayCount'] as num?)?.toInt() ?? 0,
      isActive: json['isActive'] != false,
      creatorName: (json['creatorName'] ?? '') as String,
      creatorAvatar: ApiConfig.avatarUrl(json['creatorAvatar'] as String?),
      channelId: (json['channelId'] as num?)?.toInt(),
      createdDate: (json['createdDate'] ?? '') as String,
    );
  }
}

class LinkMember {
  const LinkMember({
    required this.id,
    required this.name,
    required this.username,
    required this.joinDate,
    required this.avatarUrl,
    required this.isPremium,
    required this.emojiStatusId,
    required this.emojiUrl,
  });

  final int id;
  final String name;
  final String username;
  final String joinDate;
  final String avatarUrl;
  final bool isPremium;
  final int? emojiStatusId;
  final String emojiUrl;

  factory LinkMember.fromJson(Map<String, dynamic> json) {
    return LinkMember(
      id: (json['id'] as num?)?.toInt() ?? 0,
      name: (json['name'] ?? '') as String,
      username: (json['username'] ?? '') as String,
      joinDate: (json['joinDate'] ?? '') as String,
      avatarUrl: ApiConfig.resolveUrl(json['avatarUrl'] as String?),
      isPremium: json['isPremium'] == true,
      emojiStatusId: (json['emojiStatusId'] as num?)?.toInt(),
      emojiUrl: ApiConfig.resolveUrl(json['emojiUrl'] as String?),
    );
  }

  String get displayName {
    if (name.trim().isNotEmpty) {
      return name.trim();
    }
    if (username.trim().isNotEmpty) {
      return '@${username.trim()}';
    }
    return 'User $id';
  }
}

class RecentAction {
  const RecentAction({
    required this.id,
    required this.channelId,
    required this.actionType,
    required this.userId,
    required this.targetId,
    required this.date,
    required this.data,
  });

  final int id;
  final int? channelId;
  final String actionType;
  final int? userId;
  final int? targetId;
  final String date;
  final String data;

  factory RecentAction.fromJson(Map<String, dynamic> json) {
    return RecentAction(
      id: (json['id'] as num?)?.toInt() ?? 0,
      channelId: (json['channel_id'] as num?)?.toInt(),
      actionType: (json['action_type'] ?? json['actionType'] ?? '') as String,
      userId:
          (json['user_id'] as num?)?.toInt() ??
          (json['userId'] as num?)?.toInt(),
      targetId:
          (json['target_id'] as num?)?.toInt() ??
          (json['targetId'] as num?)?.toInt(),
      date: (json['date'] ?? '') as String,
      data: (json['data'] ?? '') as String,
    );
  }
}
