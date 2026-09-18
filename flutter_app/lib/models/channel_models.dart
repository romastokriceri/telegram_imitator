class ChannelModel {
  const ChannelModel({
    required this.title,
    required this.subscriberCount,
    required this.adminCount,
    required this.starBalance,
    required this.description,
    required this.contactUsername,
    required this.inviteLinkCount,
    required this.reactionCount,
    this.isPrivate = true,
    this.avatarUrl = '',
  });

  final String title;
  final int subscriberCount;
  final int adminCount;
  final int starBalance;
  final String description;
  final String contactUsername;
  final int inviteLinkCount;
  final int reactionCount;
  final bool isPrivate;
  final String avatarUrl;

  String get descriptionShort {
    final lines = description
        .split('\n')
        .where((line) => line.trim().isNotEmpty)
        .take(2);
    return lines.join('\n');
  }

  ChannelModel copyWith({
    String? title,
    int? subscriberCount,
    int? adminCount,
    int? starBalance,
    String? description,
    String? contactUsername,
    int? inviteLinkCount,
    int? reactionCount,
    bool? isPrivate,
    String? avatarUrl,
  }) {
    return ChannelModel(
      title: title ?? this.title,
      subscriberCount: subscriberCount ?? this.subscriberCount,
      adminCount: adminCount ?? this.adminCount,
      starBalance: starBalance ?? this.starBalance,
      description: description ?? this.description,
      contactUsername: contactUsername ?? this.contactUsername,
      inviteLinkCount: inviteLinkCount ?? this.inviteLinkCount,
      reactionCount: reactionCount ?? this.reactionCount,
      isPrivate: isPrivate ?? this.isPrivate,
      avatarUrl: avatarUrl ?? this.avatarUrl,
    );
  }
}

class InviteLinkModel {
  const InviteLinkModel({
    required this.id,
    required this.link,
    required this.joinCount,
    required this.createdBy,
    required this.createdAt,
    this.title = '',
    this.isPrimary = false,
  });

  final String id;
  final String title;
  final String link;
  final int joinCount;
  final String createdBy;
  final DateTime createdAt;
  final bool isPrimary;

  String get displayTitle {
    if (title.isNotEmpty) return title;
    return link;
  }
}

enum ActivityKind { joined, left, approved }

class ActivityEvent {
  const ActivityEvent({
    required this.userName,
    required this.kind,
    required this.dateTime,
    this.link,
    this.requestName,
    this.emoji = '',
  });

  final String userName;
  final ActivityKind kind;
  final DateTime dateTime;
  final String? link;
  final String? requestName;
  final String emoji;

  bool get isPositive => kind != ActivityKind.left;
}

class MemberInfo {
  const MemberInfo({
    required this.id,
    required this.name,
    required this.joinedAt,
    this.lastSeen = 'был(а) недавно',
    this.role,
    this.isPremium = false,
    this.inviteLink,
    this.imageUrl = '',
    this.emojiUrl = '',
  });

  final String id;
  final String name;
  final DateTime joinedAt;
  final String lastSeen;
  final String? role;
  final bool isPremium;
  final String? inviteLink;
  final String imageUrl;
  final String emojiUrl;

  bool get isOwner => role == 'Владелец' || role == 'Owner';

  String get avatarUrl => imageUrl.isNotEmpty
      ? imageUrl
      : 'https://api.dicebear.com/7.x/thumbs/png?seed=${Uri.encodeComponent(id)}';
}
