import 'package:flutter/widgets.dart';

enum AppLanguage { en, ru }

class AppStrings {
  const AppStrings._(this.language);

  final AppLanguage language;

  bool get isRu => language == AppLanguage.ru;

  static AppStrings of(BuildContext context) {
    final locale = Localizations.maybeLocaleOf(context) ??
        WidgetsBinding.instance.platformDispatcher.locale;
    return AppStrings._(_languageFromLocale(locale));
  }

  static Locale resolvedLocaleFromList(List<Locale>? locales) {
    if (locales != null && locales.isNotEmpty) {
      return resolvedLocale(locales.first);
    }
    return resolvedLocale(WidgetsBinding.instance.platformDispatcher.locale);
  }

  static Locale resolvedLocale(Locale? locale) {
    final language = _languageFromLocale(locale);
    return Locale(language == AppLanguage.ru ? 'ru' : 'en');
  }

  static AppLanguage _languageFromLocale(Locale? locale) {
    final code = (locale?.languageCode ?? '').toLowerCase();
    if (code == 'ru' || code == 'uk') {
      return AppLanguage.ru;
    }
    return AppLanguage.en;
  }

  List<String> get shortMonths => isRu
      ? const [
          'янв',
          'фев',
          'мар',
          'апр',
          'май',
          'июн',
          'июл',
          'авг',
          'сен',
          'окт',
          'ноя',
          'дек',
        ]
      : const [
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

  String formatDateTime(DateTime dateTime) {
    final hh = dateTime.hour.toString().padLeft(2, '0');
    final mm = dateTime.minute.toString().padLeft(2, '0');
    if (isRu) {
      return '${dateTime.day} ${shortMonths[dateTime.month - 1]}. ${dateTime.year} в $hh:$mm';
    }
    return '${shortMonths[dateTime.month - 1]} ${dateTime.day}, ${dateTime.year} at $hh:$mm';
  }

  String get forFriends => isRu ? 'Для друзей' : 'For friends';
  String get editShort => isRu ? 'Изм.' : 'Edit';
  String get done => isRu ? 'Готово' : 'Done';
  String get refreshData => isRu ? 'Обновить данные' : 'Refresh data';
  String get createLink => isRu ? 'Создать ссылку' : 'Create link';
  String get switchChannel => isRu ? 'Сменить канал' : 'Switch channel';
  String get recentEvents => isRu ? 'Недавние события' : 'Recent events';
  String get copy => isRu ? 'Копировать' : 'Copy';
  String get share => isRu ? 'Поделиться' : 'Share';
  String get linkCreated => isRu ? 'ССЫЛКА СОЗДАНА' : 'LINK CREATED';
  String get adminFallback => isRu ? 'Администратор' : 'Administrator';
  String get noUsersToDisplay =>
      isRu ? 'Нет пользователей для отображения' : 'No users to display';
  String get userDeleted => isRu ? 'Пользователь удален' : 'User deleted';
  String get delete => isRu ? 'Удалить' : 'Delete';
  String get linkCopied => isRu ? 'Ссылка скопирована' : 'Link copied';

  String get channelsNotLoaded =>
      isRu ? 'Каналы не загружены' : 'Channels are not loaded';
  String get chooseChannel => isRu ? 'Выберите канал' : 'Choose channel';
  String subscribersCount(int count) =>
      isRu ? '$count подписчиков' : '$count subscribers';
  String get cancel => isRu ? 'Отмена' : 'Cancel';
  String switchedTo(String label) =>
      isRu ? 'Переключено на: $label' : 'Switched to: $label';
  String get switchChannelError =>
      isRu ? 'Ошибка переключения канала' : 'Failed to switch channel';
  String get inviteLinksNotLoaded => isRu
      ? 'Пригласительные ссылки не загружены'
      : 'Invite links are not loaded';
  String get chooseLink => isRu ? 'Выберите ссылку' : 'Choose link';
  String participantsCount(int count) =>
      isRu ? '$count участников' : '$count participants';
  String get loadingDataError =>
      isRu ? 'Ошибка загрузки данных' : 'Failed to load data';
  String get adminsNotLoaded =>
      isRu ? 'Администраторы не загружены' : 'Admins are not loaded';
  String get adminChanged =>
      isRu ? 'Администратор изменен' : 'Administrator changed';
  String get adminChangeError => isRu
      ? 'Ошибка изменения администратора'
      : 'Failed to change administrator';
  String get createLinkPageStub =>
      isRu ? 'Переход на страницу создания ссылки' : 'Opening create-link page';
  String get chooseChannelStub => isRu ? 'Выбор канала' : 'Channel chooser';
  String get chooseAdministrator =>
      isRu ? 'Выберите администратора' : 'Choose administrator';
  String get unknownChannel => isRu ? 'Неизвестный канал' : 'Unknown channel';
  String joinedHeader(int count) =>
      isRu ? '$count ПРИСОЕДИНИЛИСЬ' : '$count JOINED';

  String get lastSeenRecently => isRu ? 'был(а) недавно' : 'last seen recently';
  String get online => isRu ? 'в сети' : 'online';
  String lastSeenMinutes(int minutes) =>
      isRu ? 'был(а) $minutes мин назад' : 'last seen $minutes min ago';
  String lastSeenHours(int hours) =>
      isRu ? 'был(а) $hours ч назад' : 'last seen $hours h ago';
  String lastSeenOn(int day, int month) => isRu
      ? 'был(а) $day ${shortMonths[month - 1]}'
      : 'last seen on ${shortMonths[month - 1]} $day';

  String get allActions => isRu ? 'Все действия' : 'All actions';
  String get noEvents => isRu ? 'Нет событий' : 'No events';
  String get settings => isRu ? 'Настройки' : 'Settings';
  String get activitySettings =>
      isRu ? 'Настройки активности' : 'Activity settings';
  String get chooseEventsToShow => isRu
      ? 'Выберите, какие события отображать'
      : 'Choose which events to show';
  String get allEvents => isRu ? 'Все события' : 'All events';
  String get joinEventsOnly =>
      isRu ? 'Только вступления' : 'Only joined events';
  String get leaveEventsOnly => isRu ? 'Только выходы' : 'Only left events';
  String get activeUsers => isRu ? 'активных пользователей' : 'active users';

  String get joinedViaInvite =>
      isRu ? 'вступил(а) по ссылке-приглашению' : 'joined via invite link';
  String get leftChannel => isRu ? 'покинул(а) канал' : 'left channel';
  String get approvedBy => isRu ? 'заявка принята' : 'approved by';

  String get today => isRu ? 'Сегодня' : 'Today';
  String get yesterday => isRu ? 'Вчера' : 'Yesterday';
}
