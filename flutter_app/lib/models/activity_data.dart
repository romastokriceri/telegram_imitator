class ActivityData {
  final String userName;
  final String action;
  final String? link;
  final String? linkOwner;
  final DateTime dateTime;
  final bool isDateSeparator;
  final String? emoji;

  const ActivityData({
    required this.userName,
    required this.action,
    this.link,
    this.linkOwner,
    required this.dateTime,
    this.isDateSeparator = false,
    this.emoji,
  });

  factory ActivityData.separator(String date) => ActivityData(
    userName: date,
    action: '',
    dateTime: DateTime.now(),
    isDateSeparator: true,
  );

  factory ActivityData.joined(
    String userName, {
    String? link,
    String? linkOwner,
    String? emoji,
    required DateTime dateTime,
  }) => ActivityData(
    userName: userName,
    action: 'joined via invite link',
    link: link,
    linkOwner: linkOwner,
    emoji: emoji,
    dateTime: dateTime,
  );

  factory ActivityData.left(String userName, {required DateTime dateTime}) =>
      ActivityData(
        userName: userName,
        action: 'left channel',
        dateTime: dateTime,
      );
}
