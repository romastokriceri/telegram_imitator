import 'package:flutter/cupertino.dart';
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../app_scope.dart';
import '../l10n/l10n.dart';
import '../theme/telegram_theme.dart';
import '../widgets/telegram_ui.dart';

class ChannelChatPage extends StatelessWidget {
  const ChannelChatPage({super.key});

  static const _posts = <ChannelFeedPost>[
    ChannelFeedPost(
      id: '1',
      text:
          'Закрыл лонг по BTC от 108.4k. Фиксируем +2.1R, дальше смотрим ретест.',
      time: '14:02',
      views: '12,4K',
      reactions: [
        ChannelFeedReaction('👍', '428'),
        ChannelFeedReaction('🔥', '91'),
      ],
      photoTint: TelegramColors.headerRed,
    ),
    ChannelFeedPost(
      id: '2',
      text:
          'По ETH пока без входа. Жду закрытия 4h выше 3 620 — иначе сидим в кэше.',
      time: '18:40',
      views: '8,1K',
      reactions: [
        ChannelFeedReaction('👍', '216'),
        ChannelFeedReaction('🤝', '54'),
      ],
      buttonLabel: 'Сигналы',
    ),
    ChannelFeedPost(
      id: '3',
      text:
          'Разбор ALT: ликвидность сняли, импульс слабый. Не усредняем против тренда.',
      time: '20:15',
      views: '5,6K',
      reactions: [
        ChannelFeedReaction('🔥', '177'),
        ChannelFeedReaction('💯', '38'),
      ],
      photoTint: TelegramColors.telegramBlue,
    ),
  ];

  @override
  Widget build(BuildContext context) {
    final store = AppScope.of(context);
    final colors = context.tg;
    final l10n = L10n.of(context);
    final count = NumberFormat.decimalPattern(
      l10n.languageCode,
    ).format(store.channel.subscriberCount);
    final dark = Theme.of(context).brightness == Brightness.dark;

    return Scaffold(
      backgroundColor: colors.wallpaperGreen,
      body: DecoratedBox(
        decoration: BoxDecoration(
          color: colors.wallpaperGreen,
          image: DecorationImage(
            image: AssetImage(dark ? 'assets/bg.jpg' : 'assets/bg_light.jpg'),
            fit: BoxFit.cover,
            alignment: Alignment.topCenter,
          ),
        ),
        child: Column(
          children: [
            SafeArea(
              bottom: false,
              child: Padding(
                padding: const EdgeInsets.fromLTRB(8, 6, 8, 8),
                child: _ChatHeader(
                  title: store.channel.title,
                  subtitle: l10n.subscriberCountLabel(count),
                  imageUrl: store.channel.avatarUrl,
                ),
              ),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(8, 0, 8, 8),
              child: PinnedMessageBar(
                authorName: store.channel.title,
                imageUrl: store.channel.avatarUrl,
                label: l10n.pinnedMessage,
                text: 'По всем вопросам — @valera_crypto2777',
                onTap: () {},
              ),
            ),
            Expanded(
              child: ListView.builder(
                physics: const BouncingScrollPhysics(),
                padding: const EdgeInsets.fromLTRB(8, 2, 8, 16),
                itemCount: _posts.length,
                itemBuilder: (context, index) {
                  return PostCard(post: _posts[index]);
                },
              ),
            ),
            _UnmuteBar(label: l10n.unmute),
          ],
        ),
      ),
    );
  }
}

class ChannelFeedReaction {
  const ChannelFeedReaction(this.emoji, this.count);

  final String emoji;
  final String count;
}

class ChannelFeedPost {
  const ChannelFeedPost({
    required this.id,
    required this.text,
    required this.time,
    required this.views,
    required this.reactions,
    this.photoTint,
    this.buttonLabel,
  });

  final String id;
  final String text;
  final String time;
  final String views;
  final List<ChannelFeedReaction> reactions;
  final Color? photoTint;
  final String? buttonLabel;

  bool get hasInlineButton => buttonLabel != null;
  bool get hasComments => buttonLabel == null;
}

class _ChatHeader extends StatelessWidget {
  const _ChatHeader({
    required this.title,
    required this.subtitle,
    required this.imageUrl,
  });

  final String title;
  final String subtitle;
  final String imageUrl;

  @override
  Widget build(BuildContext context) {
    final colors = context.tg;
    return Row(
      children: [
        _CircleChromeButton(
          icon: CupertinoIcons.back,
          onTap: () => Navigator.maybePop(context),
        ),
        const SizedBox(width: 8),
        Expanded(
          child: _ChromeCapsule(
            child: Padding(
              padding: const EdgeInsets.fromLTRB(14, 7, 12, 7),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Flexible(
                        child: Text(
                          title,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(
                            fontSize: 16,
                            fontWeight: FontWeight.w700,
                            height: 1.15,
                            color: colors.primaryText,
                          ),
                        ),
                      ),
                      const SizedBox(width: 4),
                      Icon(
                        CupertinoIcons.volume_off,
                        size: 14,
                        color: colors.secondaryText,
                      ),
                    ],
                  ),
                  Text(
                    subtitle,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                    style: TextStyle(
                      fontSize: 12,
                      height: 1.2,
                      color: colors.secondaryText,
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
        const SizedBox(width: 8),
        Container(
          decoration: BoxDecoration(
            shape: BoxShape.circle,
            border: Border.all(color: colors.cellBackground, width: 2.5),
            boxShadow: [
              BoxShadow(
                color: colors.softShadow,
                blurRadius: 10,
                offset: const Offset(0, 2),
              ),
            ],
          ),
          child: TelegramAvatar(size: 40, name: title, imageUrl: imageUrl),
        ),
      ],
    );
  }
}

class _CircleChromeButton extends StatelessWidget {
  const _CircleChromeButton({required this.icon, required this.onTap});

  final IconData icon;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final colors = context.tg;
    return GestureDetector(
      onTap: onTap,
      child: Container(
        width: 36,
        height: 36,
        decoration: BoxDecoration(
          color: colors.cellBackground,
          shape: BoxShape.circle,
          boxShadow: [
            BoxShadow(
              color: colors.softShadow,
              blurRadius: 10,
              offset: const Offset(0, 2),
            ),
          ],
        ),
        child: Icon(icon, color: colors.primaryText, size: 18),
      ),
    );
  }
}

class _ChromeCapsule extends StatelessWidget {
  const _ChromeCapsule({required this.child});

  final Widget child;

  @override
  Widget build(BuildContext context) {
    final colors = context.tg;
    return DecoratedBox(
      decoration: BoxDecoration(
        color: colors.cellBackground,
        borderRadius: BorderRadius.circular(22),
        boxShadow: [
          BoxShadow(
            color: colors.softShadow,
            blurRadius: 12,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: child,
    );
  }
}

class PinnedMessageBar extends StatelessWidget {
  const PinnedMessageBar({
    super.key,
    required this.authorName,
    required this.label,
    required this.text,
    required this.onTap,
    this.imageUrl = '',
  });

  final String authorName;
  final String imageUrl;
  final String label;
  final String text;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final colors = context.tg;
    return GestureDetector(
      onTap: onTap,
      child: _ChromeCapsule(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(8, 8, 12, 8),
          child: Row(
            children: [
              Container(
                width: 3,
                height: 36,
                decoration: BoxDecoration(
                  color: TelegramColors.iosBlue,
                  borderRadius: BorderRadius.circular(2),
                ),
              ),
              const SizedBox(width: 8),
              ClipRRect(
                borderRadius: BorderRadius.circular(8),
                child: SizedBox(
                  width: 36,
                  height: 36,
                  child: TelegramAvatar(
                    size: 36,
                    name: authorName,
                    imageUrl: imageUrl,
                  ),
                ),
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      label,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: TextStyle(
                        color: colors.primaryText,
                        fontSize: 14,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                    Text(
                      text,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: TextStyle(
                        color: colors.secondaryText,
                        fontSize: 13,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class PostCard extends StatelessWidget {
  const PostCard({super.key, required this.post});

  final ChannelFeedPost post;

  @override
  Widget build(BuildContext context) {
    final colors = context.tg;
    final l10n = L10n.of(context);
    final store = AppScope.of(context);
    final picked = store.postReactions[post.id];
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            crossAxisAlignment: CrossAxisAlignment.end,
            children: [
              Expanded(
                child: GestureDetector(
                  onLongPress: () => showTelegramContextMenu(
                    context,
                    header: TelegramReactionBar(
                      onSelected: (emoji) =>
                          store.setPostReaction(post.id, emoji),
                    ),
                    actions: [
                      TelegramMenuAction(
                        l10n.copy,
                        () => copyText(context, post.text, l10n.copied),
                      ),
                      TelegramMenuAction(l10n.forward, () {}),
                      TelegramMenuAction(l10n.reply, () {}),
                      TelegramMenuAction(l10n.delete, () {}, destructive: true),
                    ],
                  ),
                  child: Stack(
                    clipBehavior: Clip.none,
                    children: [
                      _PostBubble(post: post),
                      if (picked != null)
                        Positioned(
                          top: -8,
                          right: 10,
                          child: Material(
                            color: colors.cellBackground,
                            elevation: 0,
                            shape: const CircleBorder(),
                            child: Container(
                              width: 28,
                              height: 28,
                              alignment: Alignment.center,
                              decoration: BoxDecoration(
                                color: colors.cellBackground,
                                shape: BoxShape.circle,
                                border: Border.all(
                                  color: colors.separator,
                                  width: 0.5,
                                ),
                              ),
                              child: Text(
                                picked,
                                style: const TextStyle(fontSize: 16),
                              ),
                            ),
                          ),
                        ),
                    ],
                  ),
                ),
              ),
              const SizedBox(width: 6),
              Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: Container(
                  width: 34,
                  height: 34,
                  alignment: Alignment.center,
                  decoration: BoxDecoration(
                    color: colors.cellBackground,
                    shape: BoxShape.circle,
                    boxShadow: [
                      BoxShadow(
                        color: colors.softShadow,
                        blurRadius: 8,
                        offset: const Offset(0, 1),
                      ),
                    ],
                  ),
                  child: Icon(
                    CupertinoIcons.arrowshape_turn_up_right,
                    size: 16,
                    color: colors.secondaryText,
                  ),
                ),
              ),
            ],
          ),
          if (post.hasInlineButton)
            Padding(
              padding: const EdgeInsets.only(top: 2, right: 40),
              child: Align(
                alignment: Alignment.centerLeft,
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 300),
                  child: _PostInlineButton(label: post.buttonLabel!),
                ),
              ),
            ),
        ],
      ),
    );
  }
}

class _PostBubble extends StatelessWidget {
  const _PostBubble({required this.post});

  final ChannelFeedPost post;

  @override
  Widget build(BuildContext context) {
    final colors = context.tg;
    final l10n = L10n.of(context);
    const radius = BorderRadius.only(
      topLeft: Radius.circular(16),
      topRight: Radius.circular(16),
      bottomRight: Radius.circular(16),
      bottomLeft: Radius.circular(8),
    );

    return Align(
      alignment: Alignment.centerLeft,
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 300),
        child: Container(
          decoration: BoxDecoration(
            color: colors.cellBackground,
            borderRadius: radius,
          ),
          clipBehavior: Clip.antiAlias,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              if (post.photoTint != null)
                Container(
                  height: 168,
                  width: double.infinity,
                  color: post.photoTint,
                  child: const Icon(
                    CupertinoIcons.photo_fill,
                    color: Color(0x66FFFFFF),
                    size: 42,
                  ),
                ),
              Padding(
                padding: const EdgeInsets.fromLTRB(10, 8, 10, 6),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      post.text,
                      style: TextStyle(
                        fontSize: 16,
                        height: 1.25,
                        color: colors.primaryText,
                      ),
                    ),
                    const SizedBox(height: 8),
                    Row(
                      children: [
                        Expanded(
                          child: Wrap(
                            spacing: 8,
                            runSpacing: 4,
                            crossAxisAlignment: WrapCrossAlignment.center,
                            children: [
                              for (final reaction in post.reactions)
                                Text(
                                  '${reaction.emoji} ${reaction.count}',
                                  style: TextStyle(
                                    fontSize: 13,
                                    fontWeight: FontWeight.w600,
                                    color: colors.primaryText,
                                  ),
                                ),
                            ],
                          ),
                        ),
                        Icon(
                          CupertinoIcons.eye,
                          size: 13,
                          color: colors.secondaryText,
                        ),
                        const SizedBox(width: 3),
                        Text(
                          post.views,
                          style: TextStyle(
                            fontSize: 12,
                            color: colors.secondaryText,
                          ),
                        ),
                        const SizedBox(width: 6),
                        Text(
                          post.time,
                          style: TextStyle(
                            fontSize: 12,
                            color: colors.secondaryText,
                          ),
                        ),
                      ],
                    ),
                  ],
                ),
              ),
              if (post.hasComments) ...[
                Divider(height: 1, thickness: 0.5, color: colors.separator),
                Padding(
                  padding: const EdgeInsets.fromLTRB(10, 8, 8, 9),
                  child: Row(
                    children: [
                      Icon(
                        CupertinoIcons.chat_bubble,
                        size: 18,
                        color: colors.primaryText,
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          l10n.leaveComment,
                          style: TextStyle(
                            fontSize: 15,
                            color: colors.primaryText,
                          ),
                        ),
                      ),
                      Icon(
                        CupertinoIcons.chevron_right,
                        size: 16,
                        color: colors.secondaryText,
                      ),
                    ],
                  ),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

class _PostInlineButton extends StatelessWidget {
  const _PostInlineButton({required this.label});

  final String label;

  @override
  Widget build(BuildContext context) {
    final dark = Theme.of(context).brightness == Brightness.dark;
    const fg = Color(0xF2FFFFFF);
    final fill = dark ? const Color(0xD018181A) : const Color(0xD04A5A48);
    return SizedBox(
      height: 38,
      width: double.infinity,
      child: DecoratedBox(
        decoration: BoxDecoration(
          color: fill,
          borderRadius: BorderRadius.circular(16),
        ),
        child: Stack(
          alignment: Alignment.center,
          children: [
            Text(
              label,
              style: const TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.w400,
                color: fg,
              ),
            ),
            const Positioned(
              right: 12,
              child: Icon(CupertinoIcons.arrow_up_right, size: 14, color: fg),
            ),
          ],
        ),
      ),
    );
  }
}

class _UnmuteBar extends StatelessWidget {
  const _UnmuteBar({required this.label});

  final String label;

  @override
  Widget build(BuildContext context) {
    final colors = context.tg;
    return Material(
      color: colors.barBackground,
      child: Container(
        width: double.infinity,
        decoration: BoxDecoration(
          border: Border(top: BorderSide(color: colors.separator, width: 0.5)),
        ),
        child: SafeArea(
          top: false,
          child: SizedBox(
            height: 49,
            child: Center(
              child: Text(
                label,
                style: const TextStyle(
                  fontSize: 17,
                  fontWeight: FontWeight.w600,
                  color: TelegramColors.iosBlue,
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
