import '../models/channel_models.dart';
import '../models/user_model.dart';

final _may7 = DateTime(2026, 5, 7, 17, 9);
final _now = DateTime(2026, 5, 8, 20, 15);

class MockStore {
  static const channel = ChannelModel(
    title: 'VALERIY LONG/SHORT',
    subscriberCount: 24623,
    adminCount: 9,
    starBalance: 1795,
    contactUsername: '@valera_crypto2777',
    inviteLinkCount: 171,
    reactionCount: 6,
    description:
        'По всем вопросам — @valera_crypto2777\n'
        '— Мои сделки\n'
        '— Новости по рынку\n'
        '— Разборы альткоинов\n\n'
        'Для настоящих друзей — https://t.me/+mNlYPZfXRwcxZjly\n\n'
        'Сугубо мой взгляд на рынок. Не является финансовой рекомендацией!',
  );

  static const descriptionShort =
      'По всем вопросам — @valera_crypto2777\n— Мои сделки';

  static const primaryLink = 't.me/+V9fOe_RxKxQ5NDQy';
  static const marathonLink = 't.me/+mNlYPZfXRwcxZjly';
  static const commonLink = 't.me/+V3Ue265Xgww2Yzdi';

  static final List<InviteLinkModel> inviteLinks = [
    InviteLinkModel(
      id: 'primary',
      link: primaryLink,
      joinCount: 126,
      createdBy: 'Валерий',
      createdAt: DateTime(2025, 11, 2, 14, 10),
      isPrimary: true,
    ),
    InviteLinkModel(
      id: 'dot',
      title: '.',
      link: 't.me/+KXkz6eUPfcowNDM6',
      joinCount: 23,
      createdBy: 'Валерий',
      createdAt: _may7,
    ),
    InviteLinkModel(
      id: 'xaz',
      link: 't.me/+XAzQbMwi0aE4YTQ6',
      joinCount: 10,
      createdBy: 'Валерий',
      createdAt: DateTime(2026, 4, 21, 11, 2),
    ),
    InviteLinkModel(
      id: 'plus',
      title: '+',
      link: 't.me/+9ft0MaiQ2Fo4ZmRi',
      joinCount: 29,
      createdBy: 'Валерий',
      createdAt: DateTime(2026, 3, 8, 9, 40),
    ),
    InviteLinkModel(
      id: 'check',
      title: 'Проверка',
      link: 't.me/+checkInvite12',
      joinCount: 1,
      createdBy: 'Валерий',
      createdAt: DateTime(2026, 5, 1, 18, 22),
    ),
  ];

  static final List<MemberInfo> admins = [
    MemberInfo(
      id: '1',
      name: 'Валерий',
      role: 'Владелец',
      joinedAt: DateTime(2024, 2, 11),
      lastSeen: 'в сети',
      isPremium: true,
    ),
    MemberInfo(
      id: '2',
      name: 'Игорь Федоров',
      role: 'Администратор',
      joinedAt: DateTime(2025, 8, 3),
      lastSeen: 'был недавно',
    ),
    MemberInfo(
      id: '3',
      name: 'Кристина Линдт',
      role: 'Администратор',
      joinedAt: DateTime(2025, 9, 14),
      lastSeen: 'была в сети в 19:56',
      isPremium: true,
    ),
    MemberInfo(
      id: '4',
      name: 'Владислав Vladislavik',
      role: 'Администратор',
      joinedAt: DateTime(2025, 10, 2),
      lastSeen: 'был в сети в 20:02',
    ),
    MemberInfo(
      id: '5',
      name: 'Alexander',
      role: 'Администратор',
      joinedAt: DateTime(2026, 1, 19),
      lastSeen: 'был недавно',
    ),
    MemberInfo(
      id: '6',
      name: 'Рысбек',
      role: 'Администратор',
      joinedAt: DateTime(2026, 2, 4),
      lastSeen: 'был в сети в 18:06',
    ),
    MemberInfo(
      id: '7',
      name: 'Target',
      role: 'Администратор',
      joinedAt: DateTime(2026, 3, 22),
      lastSeen: 'в сети',
    ),
    MemberInfo(
      id: '8',
      name: 'IMMORTAL',
      role: 'Администратор',
      joinedAt: DateTime(2026, 4, 9),
      lastSeen: 'был недавно',
    ),
    MemberInfo(
      id: '9',
      name: 'Антон Поршнев',
      role: 'Администратор',
      joinedAt: DateTime(2026, 4, 18),
      lastSeen: 'был недавно',
    ),
  ];

  static final List<MemberInfo> subscribers = [
    ...admins,
    MemberInfo(
      id: '10',
      name: 'Игорь Федоров',
      joinedAt: DateTime(2026, 5, 7, 23, 18),
      lastSeen: 'был в сети в 23:18',
      inviteLink: 't.me/+KXkz6eUPfcowNDM6',
    ),
    MemberInfo(
      id: '11',
      name: 'Jorge Valentine',
      joinedAt: DateTime(2026, 5, 8, 20, 10),
      isPremium: true,
      inviteLink: commonLink,
    ),
    MemberInfo(
      id: '12',
      name: 'Michelle Walter',
      joinedAt: DateTime(2026, 5, 8, 19, 40),
      inviteLink: commonLink,
    ),
    MemberInfo(
      id: '13',
      name: 'Todd Sims',
      joinedAt: DateTime(2026, 5, 8, 18, 12),
      inviteLink: commonLink,
    ),
    MemberInfo(
      id: '14',
      name: 'Sally Clark',
      joinedAt: DateTime(2026, 5, 8, 18, 01),
      inviteLink: commonLink,
    ),
    MemberInfo(
      id: '15',
      name: 'Kathy Weber',
      joinedAt: DateTime(2026, 5, 8, 17, 44),
      inviteLink: commonLink,
    ),
    MemberInfo(
      id: '16',
      name: 'Judy Johnson',
      joinedAt: DateTime(2026, 5, 8, 16, 20),
      inviteLink: commonLink,
    ),
    MemberInfo(
      id: '17',
      name: 'Mark Lawson',
      joinedAt: DateTime(2026, 5, 8, 15, 55),
      inviteLink: commonLink,
    ),
    MemberInfo(
      id: '18',
      name: 'Thomas Baker',
      joinedAt: DateTime(2026, 5, 8, 15, 40),
      inviteLink: commonLink,
    ),
    MemberInfo(
      id: '19',
      name: 'Frank Brown',
      joinedAt: DateTime(2026, 5, 8, 15, 11),
      inviteLink: commonLink,
    ),
    MemberInfo(
      id: '20',
      name: 'Eka Hidayat',
      joinedAt: DateTime(2026, 5, 8, 14, 3),
      inviteLink: commonLink,
    ),
  ];

  static List<UserModel> membersForLink(InviteLinkModel link) {
    final base = <UserModel>[
      UserModel(
        id: 'c1',
        userName: 'Валерий',
        inviteLink: link.link,
        joinedAt: link.createdAt,
        linkOwner: link.createdBy,
        isPremium: true,
      ),
      UserModel(
        id: 'c2',
        userName: 'Игорь Федоров',
        inviteLink: link.link,
        joinedAt: DateTime(2026, 5, 7, 23, 18),
        linkOwner: link.createdBy,
      ),
      UserModel(
        id: 'c3',
        userName: 'Владислав Vladislavik',
        inviteLink: link.link,
        joinedAt: DateTime(2026, 5, 7, 20, 2),
        linkOwner: link.createdBy,
      ),
      UserModel(
        id: 'c4',
        userName: 'Кристина Линдт',
        inviteLink: link.link,
        joinedAt: DateTime(2026, 5, 7, 19, 56),
        linkOwner: link.createdBy,
        isPremium: true,
      ),
      UserModel(
        id: 'c5',
        userName: 'Alexander',
        inviteLink: link.link,
        joinedAt: DateTime(2026, 5, 7, 19, 41),
        linkOwner: link.createdBy,
      ),
      UserModel(
        id: 'c6',
        userName: 'Рысбек',
        inviteLink: link.link,
        joinedAt: DateTime(2026, 5, 7, 18, 6),
        linkOwner: link.createdBy,
      ),
    ];
    final extras = subscribers
        .where((m) => base.every((b) => b.userName != m.name))
        .toList();
    final wanted = link.joinCount.clamp(1, 40);
    final out = [...base];
    if (extras.isEmpty) {
      return out.take(wanted).toList();
    }
    for (var i = 0; out.length < wanted; i++) {
      final src = extras[i % extras.length];
      out.add(
        UserModel(
          id: 'c${out.length + 1}',
          userName: src.name,
          inviteLink: link.link,
          joinedAt: src.joinedAt,
          linkOwner: link.createdBy,
          isPremium: src.isPremium,
        ),
      );
    }
    return out.take(wanted).toList();
  }

  static final List<ActivityEvent> activities = [
    ActivityEvent(
      userName: 'Jorge',
      emoji: '💚',
      kind: ActivityKind.joined,
      link: commonLink,
      dateTime: _now,
    ),
    ActivityEvent(
      userName: 'Vadim Koldyn',
      kind: ActivityKind.left,
      dateTime: DateTime(2026, 5, 8, 20, 8),
    ),
    ActivityEvent(
      userName: 'Duffle',
      emoji: '🚨',
      kind: ActivityKind.left,
      dateTime: DateTime(2026, 5, 8, 20, 6),
    ),
    ActivityEvent(
      userName: 'Paul83',
      emoji: '✅',
      kind: ActivityKind.left,
      dateTime: DateTime(2026, 5, 8, 20, 4),
    ),
    ActivityEvent(
      userName: 'Michelle Walter',
      kind: ActivityKind.joined,
      link: commonLink,
      dateTime: DateTime(2026, 5, 8, 19, 58),
    ),
    ActivityEvent(
      userName: 'Виктор',
      kind: ActivityKind.left,
      dateTime: DateTime(2026, 5, 8, 19, 50),
    ),
    ActivityEvent(
      userName: 'Mark Lawson',
      kind: ActivityKind.joined,
      link: commonLink,
      dateTime: DateTime(2026, 5, 8, 19, 44),
    ),
    ActivityEvent(
      userName: 'Thomas Baker',
      kind: ActivityKind.joined,
      link: commonLink,
      dateTime: DateTime(2026, 5, 8, 19, 40),
    ),
    ActivityEvent(
      userName: 'Frank Brown',
      kind: ActivityKind.joined,
      link: commonLink,
      dateTime: DateTime(2026, 5, 8, 19, 36),
    ),
    ActivityEvent(
      userName: 'Olga',
      kind: ActivityKind.left,
      dateTime: DateTime(2026, 5, 8, 19, 30),
    ),
    ActivityEvent(
      userName: 'Игорь',
      kind: ActivityKind.approved,
      link: 't.me/+9ft0MaiQ2Fo4ZmRi',
      requestName: 'LONG/SHORT МАРАФОН',
      dateTime: DateTime(2026, 5, 8, 19, 22),
    ),
    ActivityEvent(
      userName: 'David',
      emoji: '🤍',
      kind: ActivityKind.left,
      dateTime: DateTime(2026, 5, 8, 19, 18),
    ),
    ActivityEvent(
      userName: 'Айгуль',
      kind: ActivityKind.left,
      dateTime: DateTime(2026, 5, 8, 19, 12),
    ),
    ActivityEvent(
      userName: 'Andrey Kuznetsov',
      kind: ActivityKind.left,
      dateTime: DateTime(2026, 5, 8, 19, 8),
    ),
    ActivityEvent(
      userName: 'Derick Monair',
      kind: ActivityKind.left,
      dateTime: DateTime(2026, 5, 8, 19, 2),
    ),
    ActivityEvent(
      userName: 'Judy Johnson',
      kind: ActivityKind.joined,
      link: commonLink,
      dateTime: DateTime(2026, 5, 8, 18, 50),
    ),
    ActivityEvent(
      userName: 'yucheng',
      kind: ActivityKind.joined,
      link: commonLink,
      dateTime: DateTime(2026, 5, 8, 18, 44),
    ),
    ActivityEvent(
      userName: 'Makt13',
      kind: ActivityKind.joined,
      link: marathonLink,
      requestName: 'LONG/SHORT МАРАФОН',
      dateTime: DateTime(2026, 5, 8, 18, 30),
    ),
    ActivityEvent(
      userName: 'Тема',
      kind: ActivityKind.joined,
      link: commonLink,
      dateTime: DateTime(2026, 5, 8, 18, 12),
    ),
    ActivityEvent(
      userName: 'Женя',
      kind: ActivityKind.joined,
      link: commonLink,
      dateTime: DateTime(2026, 5, 8, 18, 8),
    ),
    ActivityEvent(
      userName: 'Garou',
      emoji: '💀',
      kind: ActivityKind.joined,
      link: commonLink,
      dateTime: DateTime(2026, 5, 8, 18, 4),
    ),
    ActivityEvent(
      userName: 'Екатерина Яценко',
      kind: ActivityKind.left,
      dateTime: DateTime(2026, 5, 8, 17, 58),
    ),
    ActivityEvent(
      userName: 'AWG',
      kind: ActivityKind.left,
      dateTime: DateTime(2026, 5, 8, 17, 50),
    ),
    ActivityEvent(
      userName: 'Богдан Ткачук',
      kind: ActivityKind.left,
      dateTime: DateTime(2026, 5, 8, 17, 44),
    ),
    ActivityEvent(
      userName: 'Саша Шейкин',
      kind: ActivityKind.left,
      dateTime: DateTime(2026, 5, 8, 17, 40),
    ),
    ActivityEvent(
      userName: 'SD',
      kind: ActivityKind.left,
      dateTime: DateTime(2026, 5, 8, 17, 36),
    ),
    ActivityEvent(
      userName: 'Valeri',
      kind: ActivityKind.left,
      dateTime: DateTime(2026, 5, 8, 17, 30),
    ),
    ActivityEvent(
      userName: 'Дима',
      kind: ActivityKind.left,
      dateTime: DateTime(2026, 5, 8, 17, 24),
    ),
    ActivityEvent(
      userName: 'Illya Zhygalenko',
      kind: ActivityKind.left,
      dateTime: DateTime(2026, 5, 8, 17, 18),
    ),
    ActivityEvent(
      userName: 'Target',
      kind: ActivityKind.approved,
      link: marathonLink,
      requestName: 'LONG/SHORT МАРАФОН',
      dateTime: DateTime(2026, 5, 8, 17, 10),
    ),
    ActivityEvent(
      userName: 'Todd Sims',
      kind: ActivityKind.joined,
      link: commonLink,
      dateTime: DateTime(2026, 5, 8, 16, 55),
    ),
    ActivityEvent(
      userName: 'Sally Clark',
      kind: ActivityKind.joined,
      link: commonLink,
      dateTime: DateTime(2026, 5, 8, 16, 48),
    ),
    ActivityEvent(
      userName: 'Eka Hidayat',
      kind: ActivityKind.joined,
      link: commonLink,
      dateTime: DateTime(2026, 5, 8, 16, 40),
    ),
    ActivityEvent(
      userName: 'IMMORTAL',
      kind: ActivityKind.joined,
      link: commonLink,
      dateTime: DateTime(2026, 5, 8, 16, 32),
    ),
    ActivityEvent(
      userName: 'Антон Поршнев',
      kind: ActivityKind.approved,
      link: 't.me/+3WjZi0km6g82YjAy',
      requestName: 'LONG/SHORT МАРАФОН',
      dateTime: DateTime(2026, 5, 8, 16, 20),
    ),
    ActivityEvent(
      userName: 'A',
      kind: ActivityKind.joined,
      link: commonLink,
      dateTime: DateTime(2026, 5, 8, 16, 12),
    ),
    ActivityEvent(
      userName: 'mahri dc',
      kind: ActivityKind.left,
      dateTime: DateTime(2026, 5, 8, 16, 4),
    ),
    ActivityEvent(
      userName: 'Kathy Weber',
      kind: ActivityKind.joined,
      link: commonLink,
      dateTime: DateTime(2026, 5, 8, 15, 50),
    ),
  ];

  static const channelPost =
      'В ближайшее время ожидать буду на падение до первых отмеченных таргетов в виде сильного уровня и ниже накопления ликвидности с дневным имбалансом.';
}
