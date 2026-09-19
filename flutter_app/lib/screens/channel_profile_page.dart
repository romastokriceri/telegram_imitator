import 'package:flutter/cupertino.dart';
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:lottie/lottie.dart';

import '../app_scope.dart';
import '../l10n/l10n.dart';
import '../models/channel_models.dart';
import '../theme/telegram_theme.dart';
import '../widgets/telegram_ui.dart';
import 'channel_chat_page.dart';
import 'edit_channel_page.dart';
import 'members_page.dart';
import 'stub_page.dart';

class ChannelProfilePage extends StatefulWidget {
  const ChannelProfilePage({super.key});

  @override
  State<ChannelProfilePage> createState() => _ChannelProfilePageState();
}

class _ChannelProfilePageState extends State<ChannelProfilePage> {
  int _tab = 0;
  bool _expandedBio = false;

  ChannelModel get channel => AppScope.of(context).channel;

  @override
  Widget build(BuildContext context) {
    final l10n = L10n.of(context);
    final count = NumberFormat.decimalPattern(
      l10n.languageCode,
    ).format(channel.subscriberCount);

    return Scaffold(
      backgroundColor: context.tg.groupedBackground,
      body: CustomScrollView(
        physics: const BouncingScrollPhysics(),
        slivers: [
          SliverToBoxAdapter(child: _buildHeader(count, l10n)),
          SliverToBoxAdapter(child: _buildBody(l10n, count)),
        ],
      ),
    );
  }

  Widget _buildHeader(String countLabel, L10n l10n) {
    return Container(
      color: TelegramColors.headerRed,
      padding: EdgeInsets.only(
        top: MediaQuery.paddingOf(context).top + 6,
        bottom: 16,
      ),
      child: Column(
        children: [
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 8),
            child: Row(
              children: [
                _roundNavButton(
                  icon: CupertinoIcons.back,
                  onTap: () => _open(const ChannelChatPage()),
                ),
                const Spacer(),
                _editButton(l10n),
              ],
            ),
          ),
          const SizedBox(height: 6),
          Container(
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              border: Border.all(color: Colors.white, width: 3),
            ),
            child: ClipOval(
              child: channel.avatarUrl.isNotEmpty
                  ? TelegramAvatar(
                      size: 86,
                      name: channel.title,
                      imageUrl: channel.avatarUrl,
                    )
                  : Image.asset(
                      'assets/channel_avatar.png',
                      width: 86,
                      height: 86,
                      fit: BoxFit.cover,
                      errorBuilder: (context, error, stackTrace) =>
                          TelegramAvatar(size: 86, name: channel.title),
                    ),
            ),
          ),
          const SizedBox(height: 10),
          Text(
            channel.title,
            style: const TextStyle(
              color: Colors.white,
              fontSize: 22,
              fontWeight: FontWeight.w700,
              letterSpacing: -0.4,
            ),
          ),
          const SizedBox(height: 4),
          Text(
            l10n.subscriberCountLabel(countLabel),
            style: TextStyle(
              color: Colors.white.withValues(alpha: 0.78),
              fontSize: 15,
            ),
          ),
          const SizedBox(height: 16),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: Row(
              children: [
                _actionChip(CupertinoIcons.videocam_fill, l10n.live),
                const SizedBox(width: 8),
                _actionChip(CupertinoIcons.bell_slash_fill, l10n.sound),
                const SizedBox(width: 8),
                _actionChip(CupertinoIcons.search, l10n.search),
                const SizedBox(width: 8),
                _actionChip(CupertinoIcons.ellipsis, l10n.moreShort),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildBody(L10n l10n, String countLabel) {
    final colors = context.tg;
    final store = AppScope.of(context);
    final description = _expandedBio
        ? store.channel.description
        : store.descriptionShort;

    return Padding(
      padding: const EdgeInsets.fromLTRB(0, 12, 0, 24),
      child: Column(
        children: [
          TelegramSectionCard(
            padding: const EdgeInsets.fromLTRB(14, 10, 14, 12),
            children: [
              Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    l10n.description,
                    style: TextStyle(color: colors.secondaryText, fontSize: 13),
                  ),
                  const SizedBox(height: 4),
                  Text.rich(
                    TextSpan(
                      children: [
                        TextSpan(
                          text: description,
                          style: TextStyle(
                            fontSize: 16,
                            height: 1.28,
                            color: colors.primaryText,
                          ),
                        ),
                        if (!_expandedBio)
                          WidgetSpan(
                            alignment: PlaceholderAlignment.baseline,
                            baseline: TextBaseline.alphabetic,
                            child: GestureDetector(
                              onTap: () => setState(() => _expandedBio = true),
                              child: Text(
                                '  ${l10n.more}',
                                style: const TextStyle(
                                  color: TelegramColors.iosBlue,
                                  fontSize: 16,
                                ),
                              ),
                            ),
                          ),
                      ],
                    ),
                  ),
                ],
              ),
            ],
          ),
          const SizedBox(height: 12),
          TelegramSectionCard(
            children: [
              TelegramSettingsRow(
                title: l10n.administrators,
                leading: const TelegramTintIcon(
                  CupertinoIcons.person_crop_circle_fill,
                  Color(0xFF34C759),
                ),
                trailing: Text(
                  '${channel.adminCount}',
                  style: TextStyle(color: colors.secondaryText, fontSize: 17),
                ),
                onTap: () => _open(
                  MembersPage(
                    title: l10n.administrators,
                    members: AppScope.of(context).admins,
                  ),
                ),
              ),
              TelegramSettingsRow(
                title: l10n.subscribers,
                leading: const TelegramTintIcon(
                  CupertinoIcons.person_2_fill,
                  Color(0xFF007AFF),
                ),
                trailing: Text(
                  countLabel,
                  style: TextStyle(color: colors.secondaryText, fontSize: 17),
                ),
                onTap: () => _open(
                  MembersPage(
                    title: l10n.subscribers,
                    members: AppScope.of(context).visibleSubscribers,
                    showCount: true,
                    allowRemove: true,
                  ),
                ),
              ),
              TelegramSettingsRow(
                title: l10n.balance,
                leading: const TelegramTintIcon(
                  CupertinoIcons.star_circle_fill,
                  Color(0xFF34C759),
                ),
                trailing: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Icon(
                      CupertinoIcons.star_fill,
                      size: 14,
                      color: TelegramColors.starGold,
                    ),
                    const SizedBox(width: 4),
                    Text(
                      NumberFormat.decimalPattern(
                        l10n.languageCode,
                      ).format(channel.starBalance),
                      style: TextStyle(
                        color: colors.secondaryText,
                        fontSize: 17,
                      ),
                    ),
                  ],
                ),
                onTap: () => _open(
                  StubPage(title: l10n.balance, message: l10n.balanceStub),
                ),
              ),
              TelegramSettingsRow(
                title: l10n.channelSettings,
                leading: const TelegramTintIcon(
                  CupertinoIcons.slider_horizontal_3,
                  Color(0xFFFF9500),
                ),
                onTap: () => _open(const EditChannelPage()),
              ),
            ],
          ),
          const SizedBox(height: 16),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: TelegramBottomTabs(
              selectedIndex: _tab,
              onChanged: (index) => setState(() => _tab = index),
              style: TelegramTabsStyle.pills,
            ),
          ),
          const SizedBox(height: 14),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16),
            child: _tabContent(l10n, colors),
          ),
        ],
      ),
    );
  }

  Widget _tabContent(L10n l10n, TelegramColors colors) {
    if (_tab == 0) {
      final store = AppScope.of(context);
      final senderA = store.admins.isNotEmpty ? store.admins.first : null;
      final senderB = store.admins.length > 1 ? store.admins[1] : senderA;
      return Align(
        alignment: Alignment.centerLeft,
        child: Wrap(
          spacing: 10,
          runSpacing: 12,
          children: [
            _giftCard(
              colors,
              const TelegramGiftSticker(size: 72),
              '🧸',
              senderName: senderA?.name ?? channel.title,
              senderUrl: senderA?.avatarUrl ?? channel.avatarUrl,
            ),
            _giftCard(
              colors,
              _duckSticker(),
              '🐥',
              senderName: senderB?.name ?? channel.title,
              senderUrl: senderB?.avatarUrl ?? channel.avatarUrl,
            ),
          ],
        ),
      );
    }

    final empty = [l10n.noMedia, l10n.noSaved, l10n.noVoice];
    return Padding(
      padding: const EdgeInsets.only(top: 36, bottom: 48),
      child: Text(
        empty[_tab - 1],
        style: TextStyle(color: colors.secondaryText, fontSize: 16),
      ),
    );
  }

  Widget _duckSticker() {
    if (WidgetsBinding.instance.runtimeType.toString().contains('Test')) {
      return const SizedBox(
        width: 72,
        height: 72,
        child: Center(child: Text('🐥', style: TextStyle(fontSize: 42))),
      );
    }
    return Lottie.asset(
      'assets/gifts/duck_sticker.json',
      width: 72,
      height: 72,
      repeat: true,
      animate: true,
    );
  }

  Widget _giftCard(
    TelegramColors colors,
    Widget sticker,
    String emoji, {
    required String senderName,
    required String senderUrl,
  }) {
    return Padding(
      padding: const EdgeInsets.only(top: 10),
      child: SizedBox(
        width: 118,
        child: Stack(
          clipBehavior: Clip.none,
          children: [
            Container(
              width: 118,
              padding: const EdgeInsets.fromLTRB(10, 14, 10, 12),
              decoration: BoxDecoration(
                color: colors.cellBackground,
                borderRadius: BorderRadius.circular(16),
              ),
              child: Column(
                children: [
                  sticker,
                  const SizedBox(height: 4),
                  Align(
                    alignment: Alignment.centerLeft,
                    child: Text(emoji, style: const TextStyle(fontSize: 13)),
                  ),
                ],
              ),
            ),
            Positioned(
              top: -10,
              left: 8,
              child: Container(
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  border: Border.all(color: Colors.white, width: 1.5),
                ),
                child: TelegramAvatar(
                  size: 22,
                  name: senderName,
                  imageUrl: senderUrl,
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _roundNavButton({
    required IconData icon,
    required VoidCallback onTap,
  }) {
    return CupertinoButton(
      padding: EdgeInsets.zero,
      onPressed: onTap,
      child: Container(
        width: 34,
        height: 34,
        decoration: BoxDecoration(
          color: Colors.white.withValues(alpha: 0.22),
          shape: BoxShape.circle,
        ),
        child: Icon(icon, color: Colors.white, size: 18),
      ),
    );
  }

  Widget _editButton(L10n l10n) {
    return CupertinoButton(
      padding: EdgeInsets.zero,
      onPressed: () => _open(const EditChannelPage()),
      child: Container(
        padding: const EdgeInsets.fromLTRB(10, 7, 12, 7),
        decoration: BoxDecoration(
          color: Colors.white.withValues(alpha: 0.22),
          borderRadius: BorderRadius.circular(18),
        ),
        child: Row(
          children: [
            const Icon(CupertinoIcons.clock, color: Colors.white, size: 16),
            const SizedBox(width: 6),
            Text(
              l10n.edit,
              style: const TextStyle(
                color: Colors.white,
                fontSize: 16,
                fontWeight: FontWeight.w600,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _actionChip(IconData icon, String label) {
    return Expanded(
      child: Container(
        height: 58,
        decoration: BoxDecoration(
          color: Colors.white.withValues(alpha: 0.18),
          borderRadius: BorderRadius.circular(14),
        ),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            Icon(icon, color: Colors.white, size: 26),
            const SizedBox(height: 4),
            Text(
              label,
              style: const TextStyle(
                color: Colors.white,
                fontSize: 11,
                fontWeight: FontWeight.w500,
              ),
            ),
          ],
        ),
      ),
    );
  }

  void _open(Widget page) {
    Navigator.of(context).push(CupertinoPageRoute<void>(builder: (_) => page));
  }
}
