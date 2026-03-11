import '../models/activity_data.dart';
import '../models/user_model.dart';

class SampleData {
  static final DateTime _now = DateTime.now();

  static DateTime _ts({
    required int daysAgo,
    required int hour,
    required int minute,
  }) {
    final date = _now.subtract(Duration(days: daysAgo));
    return DateTime(date.year, date.month, date.day, hour, minute);
  }

  static final List<ActivityData> activities = [
    ActivityData.separator('Today'),
    ActivityData.joined(
      'miraK',
      link: 't.me/+QweRtYuIoPaS',
      linkOwner: 'admin',
      emoji: '🌸',
      dateTime: _ts(daysAgo: 0, hour: 9, minute: 30),
    ),
    ActivityData.left(
      'anton88',
      dateTime: _ts(daysAgo: 0, hour: 9, minute: 42),
    ),
    ActivityData.joined(
      'egor77',
      link: 't.me/+AsDfGhJkLzXc',
      linkOwner: 'Evans',
      emoji: '🫡',
      dateTime: _ts(daysAgo: 0, hour: 10, minute: 12),
    ),
    ActivityData.joined(
      'diana34',
      link: 't.me/+PoiUyTrEwQ12',
      linkOwner: 'admin',
      emoji: '🌸',
      dateTime: _ts(daysAgo: 0, hour: 11, minute: 5),
    ),
    ActivityData.left(
      'stasik99',
      dateTime: _ts(daysAgo: 0, hour: 12, minute: 14),
    ),
    ActivityData.joined(
      'nikitaX',
      link: 't.me/+ErTyUiOpQwAs',
      linkOwner: 'admin',
      emoji: '🌎',
      dateTime: _ts(daysAgo: 0, hour: 13, minute: 48),
    ),
    ActivityData.joined(
      'yuraK',
      link: 't.me/+PlOkMnJiUHyT',
      linkOwner: 'Evans',
      emoji: '⚡',
      dateTime: _ts(daysAgo: 0, hour: 15, minute: 2),
    ),
    ActivityData.left(
      'marina07',
      dateTime: _ts(daysAgo: 0, hour: 17, minute: 36),
    ),
    ActivityData.separator('Yesterday'),
    ActivityData.joined(
      'marina',
      link: 't.me/+qWeRtY567890',
      linkOwner: 'moderator',
      emoji: '🍀',
      dateTime: _ts(daysAgo: 1, hour: 8, minute: 17),
    ),
    ActivityData.left(
      'oleksii',
      dateTime: _ts(daysAgo: 1, hour: 9, minute: 10),
    ),
    ActivityData.joined(
      'kateryna',
      link: 't.me/+link001',
      linkOwner: 'bot',
      emoji: '🌙',
      dateTime: _ts(daysAgo: 1, hour: 10, minute: 45),
    ),
    ActivityData.joined(
      'sergey_x',
      link: 't.me/+link003',
      linkOwner: 'Evans',
      emoji: '🫡',
      dateTime: _ts(daysAgo: 1, hour: 12, minute: 3),
    ),
    ActivityData.left('olga', dateTime: _ts(daysAgo: 1, hour: 13, minute: 26)),
    ActivityData.joined(
      'nikita88',
      link: 't.me/+link004',
      linkOwner: 'moderator',
      emoji: '💎',
      dateTime: _ts(daysAgo: 1, hour: 16, minute: 11),
    ),
    ActivityData.separator('25 September'),
    ActivityData.joined(
      'innaCool',
      link: 't.me/+link096',
      linkOwner: 'Evans',
      emoji: '🫡',
      dateTime: _ts(daysAgo: 2, hour: 9, minute: 28),
    ),
    ActivityData.left(
      'dimon23',
      dateTime: _ts(daysAgo: 2, hour: 10, minute: 54),
    ),
    ActivityData.joined(
      'taras87',
      link: 't.me/+link095',
      linkOwner: 'admin',
      emoji: '🌸',
      dateTime: _ts(daysAgo: 2, hour: 12, minute: 37),
    ),
    ActivityData.joined(
      'lera22',
      link: 't.me/+link094',
      linkOwner: 'Evans',
      emoji: '🫡',
      dateTime: _ts(daysAgo: 2, hour: 14, minute: 2),
    ),
    ActivityData.left(
      'bogdan66',
      dateTime: _ts(daysAgo: 2, hour: 16, minute: 25),
    ),
    ActivityData.joined(
      'grisha09',
      link: 't.me/+link093',
      linkOwner: 'admin',
      emoji: '🎯',
      dateTime: _ts(daysAgo: 2, hour: 19, minute: 31),
    ),
  ];

  static List<UserModel> initialUsers() {
    final users = <String, UserModel>{};
    for (final activity in activities) {
      if (activity.isDateSeparator) {
        continue;
      }
      users.putIfAbsent(
        activity.userName,
        () => UserModel(
          id: activity.userName.toLowerCase(),
          userName: activity.userName,
          inviteLink: activity.link ?? '-',
          linkOwner: activity.linkOwner,
          joinedAt: activity.dateTime,
        ),
      );
    }
    return users.values.toList()
      ..sort((a, b) => b.joinedAt.compareTo(a.joinedAt));
  }
}
