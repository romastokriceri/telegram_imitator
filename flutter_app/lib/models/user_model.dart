class UserModel {
  final String id;
  final String userName;
  final String inviteLink;
  final String? linkOwner;
  final DateTime joinedAt;

  const UserModel({
    required this.id,
    required this.userName,
    required this.inviteLink,
    required this.joinedAt,
    this.linkOwner,
  });
}
