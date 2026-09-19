import 'package:flutter/widgets.dart';

import '../app_scope.dart';

class L10n {
  const L10n(this.locale);

  final Locale locale;

  static L10n of(BuildContext context) {
    return L10n(AppScope.of(context).locale);
  }

  bool get en => locale.languageCode == 'en';

  String get languageCode => en ? 'en' : 'ru';

  String get edit => en ? 'Edit' : 'Изменить';
  String get done => en ? 'Done' : 'Готово';
  String get cancel => en ? 'Cancel' : 'Отмена';
  String get back => en ? 'Back' : 'Назад';
  String get settings => en ? 'Settings' : 'Настройки';
  String get copy => en ? 'Copy' : 'Копировать';
  String get share => en ? 'Share' : 'Поделиться';
  String get forward => en ? 'Forward' : 'Переслать';
  String get reply => en ? 'Reply' : 'Ответить';
  String get ok => 'OK';
  String get copied => en ? 'Link copied' : 'Ссылка скопирована';
  String get ready => en ? 'Done' : 'Готово';
  String get more => en ? 'more' : 'ещё';
  String get description => en ? 'description' : 'описание';
  String get live => en ? 'live' : 'трансляция';
  String get sound => en ? 'sound' : 'звук';
  String get search => en ? 'Search' : 'Поиск';
  String get moreShort => en ? 'more' : 'ещё';
  String get administrators => en ? 'Administrators' : 'Администраторы';
  String get subscribers => en ? 'Subscribers' : 'Подписчики';
  String get subscribersOf => en ? 'subscribers' : 'подписчиков';
  String get balance => en ? 'Balance' : 'Баланс';
  String get channelSettings => en ? 'Channel settings' : 'Настройки канала';
  String get gifts => en ? 'Gifts' : 'Подарки';
  String get media => en ? 'Media' : 'Медиа';
  String get saved => en ? 'Saved' : 'Избранное';
  String get voice => en ? 'Voice' : 'Голосовые';
  String get noMedia => en ? 'No media' : 'Нет медиа';
  String get noSaved => en ? 'No saved messages' : 'Нет избранного';
  String get noVoice => en ? 'No voice messages' : 'Нет голосовых';
  String get setPhoto => en ? 'Change Photo' : 'Изменить фотографию';
  String get editShort => en ? 'Ed.' : 'Изм.';
  String get channelType => en ? 'Channel type' : 'Тип канала';
  String get private => en ? 'Private' : 'Частный';
  String get inviteLinks => en ? 'Invite Links' : 'Пригласительные ссылки';
  String get discussion => en ? 'Discussion' : 'Обсуждение';
  String get add => en ? 'Add' : 'Добавить';
  String get reactions => en ? 'Reactions' : 'Реакции';
  String get appearance => en ? 'Appearance' : 'Оформление';
  String get autoTranslate => en ? 'Auto-Translate' : 'Автоперевод сообщений';
  String get channelMessages => en ? 'Channel Messages' : 'Сообщения каналу';
  String get isNew => en ? 'NEW' : 'НОВОЕ';
  String get statistics => en ? 'Statistics' : 'Статистика';
  String get blacklist => en ? 'Removed Users' : 'Чёрный список';
  String get recentActions => en ? 'Recent Actions' : 'Недавние действия';
  String get allActions => en ? 'All events' : 'Все действия';
  String get affiliate => en ? 'Affiliate Programs' : 'Партнёрские программы';
  String get inviteLinksTitle => en ? 'Invite Links' : 'Пригласительные ссылки';
  String get inviteHint => en
      ? 'Anyone on Telegram can join your channel by following this link.'
      : 'Любой пользователь Telegram может подписаться на канал при помощи этой ссылки.';
  String get primaryLink => en ? 'INVITE LINK' : 'ССЫЛКА-ПРИГЛАШЕНИЕ';
  String get extraLinks => en ? 'ADDITIONAL LINKS' : 'ДОПОЛНИТЕЛЬНЫЕ ССЫЛКИ';
  String get createLink => en ? 'Create Link' : 'Создать ссылку';
  String get linkCreated => en ? 'LINK CREATED BY' : 'ССЫЛКА СОЗДАНА';
  String get joinedCount => en ? 'JOINED' : 'ПРИСОЕДИНИЛИСЬ';
  String joinedPeople(int n) => en ? '$n joined' : '$n присоединились';
  String get language => en ? 'Language' : 'Язык';
  String get theme => en ? 'Theme' : 'Тема';
  String get dark => en ? 'Dark' : 'Тёмная';
  String get light => en ? 'Light' : 'Светлая';
  String get russian => 'Русский';
  String get english => 'English';
  String get copyLink => en ? 'Copy Link' : 'Скопировать ссылку';
  String get shareLink => en ? 'Share Link' : 'Поделиться ссылкой';
  String get delete => en ? 'Delete' : 'Удалить';
  String get joinedVia =>
      en ? ' joined via invite link ' : ' вступил(а) по ссылке-приглашению ';
  String get leftChannel => en ? ' left the channel' : ' покинул(а) канал';
  String get joinedLink =>
      en ? ' joined via invite link ' : ' вступил(а) по ссылке-приглашению ';
  String get requestApproved =>
      en ? ', request approved by ' : ', заявка принята ';
  String get balanceStub => en
      ? '1,795 Telegram Stars. Withdrawal is disabled in the imitator.'
      : '1 795 звёзд Telegram Stars. Вывод в имитаторе отключён.';
  String get notConnected => en ? 'Not connected.' : 'Не подключено.';
  String get noBlocked => en ? 'No removed users.' : 'Заблокированных нет.';
  String get createLinkStub => en
      ? 'New links are not created in the imitator.'
      : 'В имитаторе новые ссылки не создаются.';
  String get dateUnknown => en ? 'Unknown date' : 'Дата неизвестна';
  String get tryAgain => en ? 'Try again' : 'Попробовать ещё раз';
  String get owner => en ? 'Owner' : 'Владелец';
  String get administrator => en ? 'Administrator' : 'Администратор';
  String get online => en ? 'online' : 'в сети';
  String get lastSeenRecently => en ? 'last seen recently' : 'был(а) недавно';
  String subscriberCountLabel(String formatted) =>
      en ? '$formatted subscribers' : '$formatted подписчиков';
  String get pinnedMessage => en ? 'Pinned Message' : 'Закреплённое сообщение';
  String get leaveComment => en ? 'Leave a comment' : 'Оставить комментарий';
  String get unmute => en ? 'Unmute' : 'Включить звук';
  String statsStub(String formatted, int links) => en
      ? '$formatted subscribers · $links invite links.'
      : '$formatted подписчиков · $links пригласительных ссылок.';
  String get reactionsStub => en
      ? '6 reactions enabled, as in the reference channel.'
      : 'Включено 6 реакций, как в канале с референса.';
  String get appearanceStub => en
      ? 'Channel header color: coral red.'
      : 'Цвет шапки канала: кораллово-красный.';
  String get channelMessagesStub => en
      ? 'Direct messages from subscribers are disabled.'
      : 'Прямые сообщения подписчиков выключены.';
  String get channelTypeStub => en
      ? 'The channel is private. Public @username is not set.'
      : 'Канал частный. Публичный @username не задан.';
  String get discussionStub => en
      ? 'No comments group connected.'
      : 'Группа для комментариев ещё не подключена.';

  String datePattern() =>
      en ? "d MMMM yyyy 'at' HH:mm" : "d MMMM yyyy 'в' HH:mm";
}
