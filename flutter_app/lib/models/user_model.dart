class UserModel {
  final String id;
  final String userName;
  final String inviteLink;
  final String? linkOwner;
  final DateTime joinedAt;
  final String? avatarPath;
  final bool isPremium;
  final String emojiUrl;

  const UserModel({
    required this.id,
    required this.userName,
    required this.inviteLink,
    required this.joinedAt,
    this.linkOwner,
    this.avatarPath,
    this.isPremium = false,
    this.emojiUrl = '',
  });

  factory UserModel.fromJson(Map<String, dynamic> json) {
    return UserModel(
      id: json['id'].toString(),
      userName: json['name'] ?? json['username'] ?? 'Unknown',
      inviteLink: json['inviteLink'] ?? '-',
      linkOwner: json['creatorName'],
      joinedAt: DateTime.tryParse(json['joinDate'] ?? '') ?? DateTime.now(),
      avatarPath: json['avatarPath'],
      isPremium: json['isPremium'] ?? false,
      emojiUrl: (json['emojiUrl'] ?? '').toString(),
    );
  }

  String get avatarUrl {
    if (avatarPath != null && avatarPath!.isNotEmpty) return avatarPath!;
    return 'https://api.dicebear.com/7.x/thumbs/png?seed=${Uri.encodeComponent(id)}';
  }
}
