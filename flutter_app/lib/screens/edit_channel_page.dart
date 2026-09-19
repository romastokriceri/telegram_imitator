import 'dart:async';

import 'package:flutter/cupertino.dart';
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../app_scope.dart';
import '../l10n/l10n.dart';
import '../theme/telegram_theme.dart';
import '../widgets/telegram_ui.dart';
import 'invite_links_page.dart';
import 'members_page.dart';
import 'recent_actions_page.dart';
import 'stub_page.dart';

class EditChannelPage extends StatelessWidget {
  const EditChannelPage({super.key});

  @override
  Widget build(BuildContext context) {
    final store = AppScope.of(context);
    final channel = store.channel;
    final colors = context.tg;
    final l10n = L10n.of(context);

    return Scaffold(
      backgroundColor: colors.groupedBackground,
      appBar: AppBar(
        backgroundColor: colors.groupedBackground,
        leadingWidth: 90,
        leading: CupertinoButton(
          padding: const EdgeInsets.only(left: 8),
          onPressed: () => Navigator.pop(context),
          child: Text(
            l10n.cancel,
            style: const TextStyle(fontSize: 17, color: TelegramColors.iosBlue),
          ),
        ),
        actions: [
          CupertinoButton(
            padding: const EdgeInsets.only(right: 12),
            onPressed: () => Navigator.pop(context),
            child: Text(
              l10n.done,
              style: const TextStyle(
                fontSize: 17,
                fontWeight: FontWeight.w600,
                color: TelegramColors.iosBlue,
              ),
            ),
          ),
        ],
      ),
      body: ListView(
        physics: const BouncingScrollPhysics(),
        padding: const EdgeInsets.only(bottom: 40),
        children: [
          const SizedBox(height: 4),
          Center(
            child: SizedBox(
              width: 92,
              height: 92,
              child: Stack(
                clipBehavior: Clip.none,
                children: [
                  ClipOval(
                    child: Image.asset(
                      'assets/channel_avatar.png',
                      width: 92,
                      height: 92,
                      fit: BoxFit.cover,
                      errorBuilder: (context, error, stackTrace) =>
                          TelegramAvatar(size: 92, name: channel.title),
                    ),
                  ),
                  Positioned(
                    right: -2,
                    bottom: -2,
                    child: Container(
                      padding: const EdgeInsets.fromLTRB(6, 2, 6, 3),
                      decoration: BoxDecoration(
                        color: TelegramColors.iosBlue,
                        borderRadius: BorderRadius.circular(8),
                        border: Border.all(
                          color: colors.groupedBackground,
                          width: 2,
                        ),
                      ),
                      child: Text(
                        l10n.editShort,
                        style: const TextStyle(
                          color: Colors.white,
                          fontSize: 11,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 8),
          Center(
            child: Text(
              l10n.setPhoto,
              style: const TextStyle(
                color: TelegramColors.iosBlue,
                fontSize: 16,
              ),
            ),
          ),
          const SizedBox(height: 16),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: Container(
              width: double.infinity,
              padding: const EdgeInsets.fromLTRB(14, 12, 14, 14),
              decoration: BoxDecoration(
                color: colors.cellBackground,
                borderRadius: BorderRadius.circular(12),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    channel.title,
                    style: const TextStyle(
                      fontSize: 17,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  const SizedBox(height: 10),
                  Text(
                    channel.description,
                    style: const TextStyle(fontSize: 16, height: 1.32),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 18),
          TelegramSectionCard(
            children: [
              TelegramSettingsRow(
                title: l10n.channelType,
                leading: const TelegramTintIcon(
                  CupertinoIcons.speaker_2_fill,
                  Color(0xFF007AFF),
                ),
                trailing: Text(
                  l10n.private,
                  style: TextStyle(color: colors.secondaryText, fontSize: 17),
                ),
                onTap: () =>
                    _stub(context, l10n.channelType, l10n.channelTypeStub),
              ),
              TelegramSettingsRow(
                title: l10n.inviteLinks,
                leading: const TelegramTintIcon(
                  CupertinoIcons.link,
                  Color(0xFFFF9500),
                ),
                trailing: Text(
                  '${channel.inviteLinkCount}',
                  style: TextStyle(color: colors.secondaryText, fontSize: 17),
                ),
                onTap: () => _open(context, const InviteLinksPage()),
              ),
              TelegramSettingsRow(
                title: l10n.discussion,
                leading: const TelegramTintIcon(
                  CupertinoIcons.chat_bubble_2_fill,
                  Color(0xFF34C759),
                ),
                trailing: Text(
                  l10n.add,
                  style: TextStyle(color: colors.secondaryText, fontSize: 17),
                ),
                onTap: () =>
                    _stub(context, l10n.discussion, l10n.discussionStub),
              ),
              TelegramSettingsRow(
                title: l10n.reactions,
                leading: const TelegramTintIcon(
                  CupertinoIcons.heart_fill,
                  Color(0xFFFF2D55),
                ),
                trailing: Text(
                  '${channel.reactionCount}',
                  style: TextStyle(color: colors.secondaryText, fontSize: 17),
                ),
                onTap: () => _stub(context, l10n.reactions, l10n.reactionsStub),
              ),
              TelegramSettingsRow(
                title: l10n.appearance,
                leading: const TelegramTintIcon(
                  CupertinoIcons.pencil,
                  Color(0xFFFF9500),
                ),
                trailing: const Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    _Dot(Color(0xFFAF52DE)),
                    SizedBox(width: 4),
                    _Dot(Color(0xFFFF2D55)),
                  ],
                ),
                onTap: () =>
                    _stub(context, l10n.appearance, l10n.appearanceStub),
              ),
              TelegramSettingsRow(
                title: l10n.autoTranslate,
                leading: const TelegramTintIcon(
                  CupertinoIcons.globe,
                  Color(0xFFAF52DE),
                ),
                trailing: const CupertinoSwitch(value: false, onChanged: null),
              ),
              TelegramSettingsRow(
                title: l10n.channelMessages,
                leading: const TelegramTintIcon(
                  CupertinoIcons.bubble_left_fill,
                  Color(0xFF5856D6),
                ),
                trailing: Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 6,
                    vertical: 2,
                  ),
                  decoration: BoxDecoration(
                    color: TelegramColors.iosBlue,
                    borderRadius: BorderRadius.circular(4),
                  ),
                  child: Text(
                    l10n.isNew,
                    style: const TextStyle(
                      color: Colors.white,
                      fontSize: 11,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ),
                onTap: () => _stub(
                  context,
                  l10n.channelMessages,
                  l10n.channelMessagesStub,
                ),
              ),
            ],
          ),
          const SizedBox(height: 18),
          TelegramSectionCard(
            children: [
              TelegramSettingsRow(
                title: l10n.administrators,
                leading: const TelegramTintIcon(
                  CupertinoIcons.person_crop_circle_fill,
                  Color(0xFF34C759),
                ),
                onTap: () => _open(
                  context,
                  MembersPage(
                    title: l10n.administrators,
                    members: store.admins,
                  ),
                ),
              ),
              TelegramSettingsRow(
                title: l10n.subscribers,
                leading: const TelegramTintIcon(
                  CupertinoIcons.person_2_fill,
                  Color(0xFF007AFF),
                ),
                onTap: () => _open(
                  context,
                  MembersPage(
                    title: l10n.subscribers,
                    members: store.visibleSubscribers,
                    showCount: true,
                    allowRemove: true,
                  ),
                ),
              ),
              TelegramSettingsRow(
                title: l10n.statistics,
                leading: const TelegramTintIcon(
                  CupertinoIcons.chart_bar_fill,
                  Color(0xFFAF52DE),
                ),
                onTap: () => _stub(
                  context,
                  l10n.statistics,
                  l10n.statsStub(
                    NumberFormat.decimalPattern(
                      l10n.languageCode,
                    ).format(channel.subscriberCount),
                    channel.inviteLinkCount,
                  ),
                ),
              ),
              TelegramSettingsRow(
                title: l10n.blacklist,
                leading: const TelegramTintIcon(
                  CupertinoIcons.nosign,
                  Color(0xFFFF3B30),
                ),
                onTap: () => _stub(context, l10n.blacklist, l10n.noBlocked),
              ),
              TelegramSettingsRow(
                title: l10n.recentActions,
                leading: const TelegramTintIcon(
                  CupertinoIcons.clock_fill,
                  Color(0xFFFF9500),
                ),
                onTap: () => _open(context, const RecentActionsPage()),
              ),
              _ThemeToggleRow(
                title: l10n.affiliate,
                leading: const TelegramTintIcon(
                  CupertinoIcons.money_dollar,
                  Color(0xFF34C759),
                ),
                onSingleTap: () =>
                    _stub(context, l10n.affiliate, l10n.notConnected),
              ),
            ],
          ),
        ],
      ),
    );
  }

  static void _open(BuildContext context, Widget page) {
    Navigator.of(context).push(CupertinoPageRoute<void>(builder: (_) => page));
  }

  static void _stub(BuildContext context, String title, String message) {
    Navigator.of(context).push(
      CupertinoPageRoute<void>(
        builder: (_) => StubPage(title: title, message: message),
      ),
    );
  }
}

class _ThemeToggleRow extends StatefulWidget {
  const _ThemeToggleRow({
    required this.title,
    required this.leading,
    required this.onSingleTap,
  });

  final String title;
  final Widget leading;
  final VoidCallback onSingleTap;

  @override
  State<_ThemeToggleRow> createState() => _ThemeToggleRowState();
}

class _ThemeToggleRowState extends State<_ThemeToggleRow> {
  Timer? _tapTimer;

  @override
  void dispose() {
    _tapTimer?.cancel();
    super.dispose();
  }

  void _handleTap() {
    if (_tapTimer != null) {
      _tapTimer!.cancel();
      _tapTimer = null;
      AppScope.of(context).toggleDark();
      return;
    }
    _tapTimer = Timer(const Duration(milliseconds: 280), () {
      _tapTimer = null;
      widget.onSingleTap();
    });
  }

  @override
  Widget build(BuildContext context) {
    return TelegramSettingsRow(
      title: widget.title,
      leading: widget.leading,
      onTap: _handleTap,
    );
  }
}

class _Dot extends StatelessWidget {
  const _Dot(this.color);

  final Color color;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: 14,
      height: 14,
      decoration: BoxDecoration(color: color, shape: BoxShape.circle),
    );
  }
}
