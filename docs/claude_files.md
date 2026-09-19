# Карта файлів для Claude (Flutter UI)

Корінь: `D:\Telegram_imitator\flutter_app\lib\`

Живі дані приходять HTTP на локальний Flask (`python_backend/`), не з Telethon у Flutter. Для правок дизайнера бекенд майже ніколи не потрібен.

## Екрани (SCREEN)

| SCREEN | Файл | Що всередині |
|---|---|---|
| Channel profile | `screens/channel_profile_page.dart` | Шапка каналу, аватар, лічильник, біо, Адміністратори / Підписники / Баланс / Настройки канала, таби Подарки–Медиа–Избранное–Голосовые. Стрілка назад **пушить** `ChannelChatPage` |
| Channel feed | `screens/channel_chat_page.dart` | Стрічка каналу: pinned bar, 3 мокові пости, панель «Включить звук». `PostCard` + `PinnedMessageBar` у цьому файлі |
| Edit | `screens/edit_channel_page.dart` | Изменить канал: фото, назва, біо, тип, інвайти, реакції, адміни, підписники, статистика, Чёрный список, Недавние действия, **Партнёрские программы** (подвійний тап = тема) |
| Invites | `screens/invite_links_page.dart` | Качка-герой, основна t.me/+ лінка, Copy/Share, стек аватарів, додаткові лінки, Создать ссылку |
| Link members | `screens/invite_link_members_page.dart` | Шторка: хто зайшов по лінці, хто створив, дати |
| Recent actions | `screens/recent_actions_page.dart` | Шпалери doodle, join/leave чіпи, пост каналу, Настройки, пошук |
| Other → lists | `screens/members_page.dart` | Списки адмінів і підписників, пошук, свайп-видалення підписника |
| Other → stub | `screens/stub_page.dart` | Заглушки (статистика, Чёрный список, один тап по Affiliate) |

Навігація з відео: Profile → Edit → Invites → sheet; Edit → Recent actions. Немає Chats / Calls / Contacts — не пропонуй їх.

## Віджети та тема

| Файл | Що всередині |
|---|---|
| `widgets/telegram_ui.dart` | Рядки Settings, картки, аватар, інвайт-картка, таби, TGS/Lottie подарунок, контекст-меню, `SheetRoute` (блюр) |
| `widgets/bubble_painter.dart` | `ServiceMessageChip` — **построкові** капсули join/leave, не один RRect на абзац |
| `widgets/phone_shell.dart` | Рамка iPhone 390×844 на Windows Chrome |
| `theme/telegram_theme.dart` | `TelegramColors` + dark/light `ThemeData`. Кольори баблів і шпалер. **Не** хардкодити hex у екранах, якщо є токен |
| `theme/app_colors.dart` | Застарілий. Не розширювати |
| `theme/app_text_styles.dart` | Застарілий. Не розширювати |
| `l10n/l10n.dart` | Усі рядки chrome: `ru` / `en`. Новий текст тільки сюди, не українською в UI |

Числа для баблів (якщо дизайнер править чіпи): Desktop `msgServiceFont` 13px semibold, padding ~12h / 3–4v, радіус ≈ половина (висота рядка + вертикальний пад). iOS текстові бабли: insets ~6v / 10–12h, кут 16 standalone / 8 merged.

## Дані (для FILE, якщо тікет випадково data)

| Файл | Що всередині |
|---|---|
| `app_scope.dart` | Тема, locale, `refresh()` на API, mock fallback, свайп-видалені id |
| `data/mock_store.dart` | Фейковий VALERIY LONG/SHORT, коли Flask не запущений |
| `services/telegram_admin_api.dart` | HTTP `/api/...` |
| `config/api_config.dart` | `127.0.0.1:8000/api` |
| `models/channel_models.dart` | Channel / invite / activity / member для UI |
| `models/telegram_admin_models.dart` | JSON з Flask |
| `models/user_model.dart` | Учасник лінки |
| `main.dart` | `MaterialApp`, `PhoneShell`, старт `refresh()` |

Бекенд `python_backend/` і `run.py` — **не** для дизайнерських ui-тікетів.

## Ассети

| Шлях | Що |
|---|---|
| `flutter_app/assets/bg.jpg` | Doodle-шпалери Recent actions (dark) |
| `flutter_app/assets/channel_avatar.png` | Аватар каналу, якщо немає URL |
| `flutter_app/assets/gifts/teddy.json` | Lottie ведмедик на табі Подарки |
| `flutter_app/assets/gifts/duck_sticker.json` | Lottie качка |

## Як мапити скаргу дизайнера

- «бабл інший колір / жирний / один прямокутник на 3 рядки» → `recent_actions_page.dart` + `bubble_painter.dart` + токени в `telegram_theme.dart`
- «шторка непрозора / не як iOS» → `telegram_ui.dart` `SheetRoute` + `invite_link_members_page.dart`
- «не той рядок у edit» → `edit_channel_page.dart` + рядок у `l10n.dart`
- «профіль, шапка, таби» → `channel_profile_page.dart`
- «лінки, copy, аватар-стек» → `invite_links_page.dart` + `TelegramInviteLinkCard` у `telegram_ui.dart`
- «світла/темна зламалась» → `telegram_theme.dart` + подвійний тап у `edit_channel_page.dart` (`_ThemeToggleRow`)
- «інший текст» → тільки `l10n.dart`, мова chrome `ru`/`en`

Не пропонуй нові екрани, FastAPI, другий theme file, український chrome.
