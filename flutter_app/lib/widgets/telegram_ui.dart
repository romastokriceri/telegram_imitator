import 'dart:ui';

import 'package:archive/archive.dart';
import 'package:cached_network_image/cached_network_image.dart';
import 'package:flutter/cupertino.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:intl/intl.dart';
import 'package:lottie/lottie.dart';
import 'package:share_plus/share_plus.dart';

import '../l10n/l10n.dart';
import '../services/telegram_admin_api.dart';
import '../theme/telegram_theme.dart';

String mockAvatarUrl(String seed) {
  final value = seed.trim().isEmpty ? 'user' : seed.trim();
  return 'https://api.dicebear.com/7.x/thumbs/png?seed=${Uri.encodeComponent(value)}';
}

class TelegramSectionHeader extends StatelessWidget {
  const TelegramSectionHeader(this.title, {super.key});

  final String title;

  @override
  Widget build(BuildContext context) {
    final colors = context.tg;
    return Padding(
      padding: const EdgeInsets.fromLTRB(16, 22, 16, 8),
      child: Text(
        title.toUpperCase(),
        style: Theme.of(context).textTheme.labelMedium?.copyWith(
          color: colors.secondaryText,
          fontWeight: FontWeight.w600,
          fontSize: 13,
          letterSpacing: 0.4,
        ),
      ),
    );
  }
}

class TelegramSectionCard extends StatelessWidget {
  const TelegramSectionCard({
    super.key,
    required this.children,
    this.padding = EdgeInsets.zero,
    this.margin = const EdgeInsets.symmetric(horizontal: 16),
  });

  final List<Widget> children;
  final EdgeInsets padding;
  final EdgeInsets margin;

  @override
  Widget build(BuildContext context) {
    final colors = context.tg;
    final items = <Widget>[];
    for (var i = 0; i < children.length; i++) {
      items.add(children[i]);
      if (i != children.length - 1) {
        items.add(
          Padding(
            padding: const EdgeInsets.only(left: 16),
            child: Divider(
              height: 0.5,
              thickness: 0.5,
              color: colors.separator,
            ),
          ),
        );
      }
    }

    return Container(
      margin: margin,
      padding: padding,
      decoration: BoxDecoration(
        color: colors.cellBackground,
        borderRadius: BorderRadius.circular(10),
        boxShadow: [
          BoxShadow(
            color: colors.softShadow,
            blurRadius: 16,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: Column(children: items),
    );
  }
}

class TelegramSettingsRow extends StatelessWidget {
  const TelegramSettingsRow({
    super.key,
    required this.title,
    this.subtitle,
    this.leading,
    this.trailing,
    this.onTap,
    this.onDoubleTap,
    this.onLongPress,
    this.destructive = false,
  });

  final String title;
  final String? subtitle;
  final Widget? leading;
  final Widget? trailing;
  final VoidCallback? onTap;
  final VoidCallback? onDoubleTap;
  final VoidCallback? onLongPress;
  final bool destructive;

  @override
  Widget build(BuildContext context) {
    final colors = context.tg;
    final titleStyle = Theme.of(context).textTheme.bodyLarge?.copyWith(
      color: destructive ? TelegramColors.destructive : colors.primaryText,
      fontSize: 17,
      fontWeight: FontWeight.w400,
    );

    return Material(
      color: Colors.transparent,
      child: InkWell(
        onTap: onTap,
        onDoubleTap: onDoubleTap,
        onLongPress: onLongPress,
        child: ConstrainedBox(
          constraints: const BoxConstraints(minHeight: 44),
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
            child: Row(
              children: [
                if (leading != null) ...[leading!, const SizedBox(width: 12)],
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Text(title, style: titleStyle),
                      if (subtitle != null && subtitle!.trim().isNotEmpty) ...[
                        const SizedBox(height: 2),
                        Text(
                          subtitle!,
                          style: Theme.of(context).textTheme.bodySmall
                              ?.copyWith(
                                color: colors.secondaryText,
                                fontSize: 13,
                              ),
                        ),
                      ],
                    ],
                  ),
                ),
                if (trailing != null) ...[
                  const SizedBox(width: 8),
                  trailing!,
                ] else if (onTap != null) ...[
                  const SizedBox(width: 8),
                  Icon(
                    CupertinoIcons.chevron_forward,
                    color: colors.secondaryText,
                    size: 18,
                  ),
                ],
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class TelegramTintIcon extends StatelessWidget {
  const TelegramTintIcon(this.icon, this.color, {super.key});

  final IconData icon;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: 29,
      height: 29,
      decoration: BoxDecoration(
        gradient: TelegramColors.iconBadgeGradient(color),
        borderRadius: BorderRadius.circular(7),
      ),
      child: Icon(icon, color: Colors.white, size: 17),
    );
  }
}

class TelegramBadge extends StatelessWidget {
  const TelegramBadge(this.value, {super.key, this.tint});

  final String value;
  final Color? tint;

  @override
  Widget build(BuildContext context) {
    final colors = context.tg;
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(
        color: (tint ?? colors.separator).withValues(alpha: 0.18),
        borderRadius: BorderRadius.circular(999),
      ),
      child: Text(
        value,
        style: Theme.of(context).textTheme.labelMedium?.copyWith(
          color: tint ?? colors.secondaryText,
          fontWeight: FontWeight.w600,
        ),
      ),
    );
  }
}

class TelegramAvatar extends StatelessWidget {
  const TelegramAvatar({
    super.key,
    required this.size,
    required this.name,
    this.imageUrl = '',
    this.isPremium = false,
  });

  final double size;
  final String name;
  final String imageUrl;
  final bool isPremium;

  @override
  Widget build(BuildContext context) {
    final skipNetwork = WidgetsBinding.instance.runtimeType.toString().contains(
      'Test',
    );
    final initials = _initialsFor(name);
    final url = imageUrl.isNotEmpty ? imageUrl : mockAvatarUrl(name);

    return Stack(
      clipBehavior: Clip.none,
      children: [
        Container(
          width: size,
          height: size,
          decoration: const BoxDecoration(
            shape: BoxShape.circle,
            boxShadow: [
              BoxShadow(
                color: Color(0x20000000),
                blurRadius: 18,
                offset: Offset(0, 8),
              ),
            ],
          ),
          child: ClipOval(
            child: skipNetwork || url.isEmpty
                ? _avatarFallback(initials)
                : CachedNetworkImage(
                    imageUrl: url,
                    fit: BoxFit.cover,
                    httpHeaders: const {'ngrok-skip-browser-warning': 'true'},
                    errorWidget: (context, url, error) =>
                        _avatarFallback(initials),
                    placeholder: (context, url) => _avatarFallback(initials),
                  ),
          ),
        ),
        if (isPremium)
          Positioned(
            right: -2,
            bottom: -2,
            child: Container(
              width: size * 0.32,
              height: size * 0.32,
              decoration: const BoxDecoration(
                color: TelegramColors.iosBlue,
                shape: BoxShape.circle,
              ),
              child: const Icon(
                CupertinoIcons.star_fill,
                color: Colors.white,
                size: 12,
              ),
            ),
          ),
      ],
    );
  }

  Widget _avatarFallback(String initials) {
    return DecoratedBox(
      decoration: const BoxDecoration(
        gradient: LinearGradient(
          colors: [Color(0xFF74B9FF), Color(0xFF6C5CE7)],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
      ),
      child: Center(
        child: Text(
          initials,
          style: TextStyle(
            color: Colors.white,
            fontSize: size * 0.32,
            fontWeight: FontWeight.w700,
          ),
        ),
      ),
    );
  }

  static String _initialsFor(String name) {
    final parts = name
        .trim()
        .split(RegExp(r'\s+'))
        .where((part) => part.isNotEmpty)
        .toList();
    if (parts.isEmpty) {
      return '?';
    }
    if (parts.length == 1) {
      return parts.first.substring(0, 1).toUpperCase();
    }
    return '${parts.first.substring(0, 1)}${parts.last.substring(0, 1)}'
        .toUpperCase();
  }
}

class TelegramLoadingView extends StatelessWidget {
  const TelegramLoadingView({super.key, this.message});

  final String? message;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const CupertinoActivityIndicator(radius: 14),
          if (message != null) ...[
            const SizedBox(height: 12),
            Text(
              message!,
              style: Theme.of(
                context,
              ).textTheme.bodyMedium?.copyWith(color: context.tg.secondaryText),
            ),
          ],
        ],
      ),
    );
  }
}

class TelegramErrorView extends StatelessWidget {
  const TelegramErrorView({
    super.key,
    required this.message,
    required this.onRetry,
  });

  final String message;
  final Future<void> Function() onRetry;

  @override
  Widget build(BuildContext context) {
    final colors = context.tg;
    final l10n = L10n.of(context);
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              CupertinoIcons.exclamationmark_circle,
              color: colors.secondaryText,
              size: 34,
            ),
            const SizedBox(height: 12),
            Text(
              message,
              textAlign: TextAlign.center,
              style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                color: colors.secondaryText,
                height: 1.45,
              ),
            ),
            const SizedBox(height: 16),
            CupertinoButton.filled(
              padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 8),
              onPressed: () => onRetry(),
              child: Text(l10n.tryAgain),
            ),
          ],
        ),
      ),
    );
  }
}

class TelegramAvatarStack extends StatelessWidget {
  const TelegramAvatarStack({
    super.key,
    required this.names,
    required this.imageUrls,
  });

  final List<String> names;
  final List<String> imageUrls;

  @override
  Widget build(BuildContext context) {
    final count = imageUrls.length < names.length
        ? imageUrls.length
        : names.length;
    return SizedBox(
      width: 36 + ((count - 1).clamp(0, 4) * 22),
      height: 36,
      child: Stack(
        children: List.generate(count.clamp(0, 5), (index) {
          return Positioned(
            left: index * 22.0,
            child: Container(
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                border: Border.all(color: context.tg.cellBackground, width: 2),
              ),
              child: TelegramAvatar(
                size: 36,
                name: names[index],
                imageUrl: imageUrls[index],
              ),
            ),
          );
        }),
      ),
    );
  }
}

class TgsEmojiStatus extends StatefulWidget {
  const TgsEmojiStatus({
    super.key,
    required this.url,
    required this.api,
    this.size = 24,
  });

  final String url;
  final TelegramAdminApi api;
  final double size;

  @override
  State<TgsEmojiStatus> createState() => _TgsEmojiStatusState();
}

class _EmojiData {
  final Uint8List bytes;
  final String format;
  _EmojiData(this.bytes, this.format);
}

class _TgsEmojiStatusState extends State<TgsEmojiStatus> {
  static final Map<String, Future<_EmojiData>> _cache = {};

  Future<_EmojiData> _load() {
    return _cache.putIfAbsent(widget.url, () async {
      final uri = widget.url;
      final bytes = await widget.api.getBytes(uri);
      final format = _detectFormat(bytes);
      if (format == 'tgs') {
        final decoded = Uint8List.fromList(GZipDecoder().decodeBytes(bytes));
        return _EmojiData(decoded, 'tgs');
      }
      return _EmojiData(bytes, format);
    });
  }

  String _detectFormat(Uint8List bytes) {
    if (bytes.length < 4) return 'unknown';
    if (bytes[0] == 0x1f && bytes[1] == 0x8b) return 'tgs';
    if (bytes[0] == 0x52 &&
        bytes[1] == 0x49 &&
        bytes[2] == 0x46 &&
        bytes[3] == 0x46) {
      return 'webp';
    }
    if (bytes[0] == 0x47 &&
        bytes[1] == 0x49 &&
        bytes[2] == 0x46 &&
        bytes[3] == 0x38) {
      return 'gif';
    }
    if (bytes[0] == 0x1a && bytes[1] == 0x45) return 'webm';
    return 'tgs';
  }

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<_EmojiData>(
      future: _load(),
      builder: (context, snapshot) {
        if (!snapshot.hasData || snapshot.hasError) {
          return SizedBox(width: widget.size, height: widget.size);
        }

        final data = snapshot.data!;
        if (data.format == 'tgs') {
          final animate = !const bool.fromEnvironment('FLUTTER_TEST');
          return Lottie.memory(
            data.bytes,
            width: widget.size,
            height: widget.size,
            animate: animate,
            repeat: animate,
            fit: BoxFit.contain,
          );
        }

        return Image.memory(
          data.bytes,
          width: widget.size,
          height: widget.size,
          fit: BoxFit.contain,
          gaplessPlayback: true,
        );
      },
    );
  }
}

class TelegramGiftSticker extends StatelessWidget {
  const TelegramGiftSticker({super.key, this.size = 72, this.url, this.api});

  final double size;
  final String? url;
  final TelegramAdminApi? api;

  @override
  Widget build(BuildContext context) {
    if (url != null && url!.isNotEmpty && api != null) {
      return TgsEmojiStatus(url: url!, api: api!, size: size);
    }
    if (WidgetsBinding.instance.runtimeType.toString().contains('Test')) {
      return SizedBox(
        width: size,
        height: size,
        child: const Center(child: Text('🧸', style: TextStyle(fontSize: 42))),
      );
    }
    return RepaintBoundary(
      child: Lottie.asset(
        'assets/gifts/teddy.json',
        width: size,
        height: size,
        repeat: true,
        animate: true,
        fit: BoxFit.contain,
      ),
    );
  }
}

class TelegramNavBar extends StatelessWidget implements PreferredSizeWidget {
  const TelegramNavBar({
    super.key,
    required this.title,
    this.leading,
    this.trailing,
    this.subtitle,
  });

  final Widget? leading;
  final Widget? trailing;
  final String title;
  final String? subtitle;

  @override
  Size get preferredSize => Size.fromHeight(subtitle == null ? 44 : 56);

  @override
  Widget build(BuildContext context) {
    final colors = context.tg;
    return Container(
      height: preferredSize.height,
      padding: const EdgeInsets.symmetric(horizontal: 8),
      decoration: BoxDecoration(
        color: colors.barBackground,
        border: Border(bottom: BorderSide(color: colors.separator, width: 0.5)),
      ),
      child: Row(
        children: [
          SizedBox(
            width: 92,
            child: Align(alignment: Alignment.centerLeft, child: leading),
          ),
          Expanded(
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Text(
                  title,
                  textAlign: TextAlign.center,
                  overflow: TextOverflow.ellipsis,
                  style: Theme.of(context).textTheme.titleMedium?.copyWith(
                    fontWeight: FontWeight.w700,
                    fontSize: 17,
                  ),
                ),
                if (subtitle != null)
                  Text(
                    subtitle!,
                    style: TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w400,
                      color: colors.secondaryText,
                    ),
                  ),
              ],
            ),
          ),
          SizedBox(
            width: 92,
            child: Align(alignment: Alignment.centerRight, child: trailing),
          ),
        ],
      ),
    );
  }
}

class TelegramBackButton extends StatelessWidget {
  const TelegramBackButton({super.key, this.onPressed});

  final VoidCallback? onPressed;

  @override
  Widget build(BuildContext context) {
    return CupertinoButton(
      padding: const EdgeInsets.only(left: 2),
      onPressed: onPressed ?? () => Navigator.maybePop(context),
      child: FittedBox(
        fit: BoxFit.scaleDown,
        alignment: Alignment.centerLeft,
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(CupertinoIcons.back, size: 20),
            Text(L10n.of(context).back, style: const TextStyle(fontSize: 17)),
          ],
        ),
      ),
    );
  }
}

enum TelegramTabsStyle { bar, pills }

class TelegramBottomTabs extends StatelessWidget {
  const TelegramBottomTabs({
    super.key,
    this.selectedIndex = 0,
    this.onChanged,
    this.style = TelegramTabsStyle.bar,
    this.labels,
  });

  final int selectedIndex;
  final ValueChanged<int>? onChanged;
  final TelegramTabsStyle style;
  final List<String>? labels;

  @override
  Widget build(BuildContext context) {
    final l10n = L10n.of(context);
    final colors = context.tg;
    final items = <(IconData, String)>[
      (CupertinoIcons.gift_fill, labels?[0] ?? l10n.gifts),
      (CupertinoIcons.photo_on_rectangle, labels?[1] ?? l10n.media),
      (CupertinoIcons.heart_fill, labels?[2] ?? l10n.saved),
      (CupertinoIcons.mic_fill, labels?[3] ?? l10n.voice),
    ];

    if (style == TelegramTabsStyle.pills) {
      return SizedBox(
        height: 36,
        child: ListView.separated(
          scrollDirection: Axis.horizontal,
          itemCount: items.length,
          separatorBuilder: (context, index) => const SizedBox(width: 6),
          itemBuilder: (context, index) {
            final selected = selectedIndex == index;
            return GestureDetector(
              onTap: () => onChanged?.call(index),
              child: AnimatedContainer(
                duration: const Duration(milliseconds: 160),
                padding: const EdgeInsets.symmetric(
                  horizontal: 10,
                  vertical: 8,
                ),
                decoration: BoxDecoration(
                  color: selected ? colors.cellBackground : Colors.transparent,
                  borderRadius: BorderRadius.circular(18),
                ),
                child: Text(
                  index == 0 ? '${items[index].$2} 🧸' : items[index].$2,
                  style: TextStyle(
                    fontSize: 15,
                    fontWeight: selected ? FontWeight.w600 : FontWeight.w500,
                    color: selected ? colors.primaryText : colors.secondaryText,
                  ),
                ),
              ),
            );
          },
        ),
      );
    }

    return SafeArea(
      top: false,
      child: Container(
        decoration: BoxDecoration(
          color: colors.cellBackground,
          border: Border(top: BorderSide(color: colors.separator, width: 0.5)),
        ),
        padding: const EdgeInsets.only(top: 10, bottom: 8),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.spaceEvenly,
          children: [
            for (var i = 0; i < items.length; i++)
              GestureDetector(
                onTap: () => onChanged?.call(i),
                behavior: HitTestBehavior.opaque,
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(
                      items[i].$1,
                      color: i == selectedIndex
                          ? TelegramColors.iosBlue
                          : colors.secondaryText,
                      size: 22,
                    ),
                    const SizedBox(height: 4),
                    Text(
                      items[i].$2,
                      style: Theme.of(context).textTheme.labelSmall?.copyWith(
                        color: i == selectedIndex
                            ? TelegramColors.iosBlue
                            : colors.secondaryText,
                        fontSize: 11,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ],
                ),
              ),
          ],
        ),
      ),
    );
  }
}

class TelegramInviteLinkCard extends StatelessWidget {
  const TelegramInviteLinkCard({
    super.key,
    required this.link,
    this.onOpenMembers,
    this.joinedLabel,
    this.previewNames = const [],
    this.previewUrls = const [],
  });

  final String link;
  final VoidCallback? onOpenMembers;
  final String? joinedLabel;
  final List<String> previewNames;
  final List<String> previewUrls;

  @override
  Widget build(BuildContext context) {
    final colors = context.tg;
    final l10n = L10n.of(context);
    return Container(
      padding: const EdgeInsets.fromLTRB(14, 12, 14, 14),
      decoration: BoxDecoration(
        color: colors.cellBackground,
        borderRadius: BorderRadius.circular(14),
      ),
      child: Column(
        children: [
          GestureDetector(
            onLongPress: () => showTelegramContextMenu(
              context,
              actions: [
                TelegramMenuAction(
                  l10n.copyLink,
                  () => copyText(context, 'https://$link', l10n.copied),
                ),
                TelegramMenuAction(
                  l10n.shareLink,
                  () => shareText('https://$link'),
                ),
              ],
            ),
            child: Container(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
              decoration: BoxDecoration(
                color: colors.groupedBackground,
                borderRadius: BorderRadius.circular(12),
              ),
              child: Row(
                children: [
                  Expanded(
                    child: Text(
                      link,
                      overflow: TextOverflow.ellipsis,
                      style: const TextStyle(fontSize: 16),
                    ),
                  ),
                  GestureDetector(
                    onTap: () => showTelegramContextMenu(
                      context,
                      actions: [
                        TelegramMenuAction(
                          l10n.copyLink,
                          () => copyText(context, 'https://$link', l10n.copied),
                        ),
                        TelegramMenuAction(
                          l10n.shareLink,
                          () => shareText('https://$link'),
                        ),
                      ],
                    ),
                    child: Icon(
                      CupertinoIcons.ellipsis,
                      color: colors.secondaryText,
                    ),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 10),
          Row(
            children: [
              Expanded(
                child: CupertinoButton.filled(
                  padding: const EdgeInsets.symmetric(vertical: 12),
                  borderRadius: BorderRadius.circular(12),
                  onPressed: () =>
                      copyText(context, 'https://$link', l10n.copied),
                  child: Text(l10n.copy),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: CupertinoButton.filled(
                  padding: const EdgeInsets.symmetric(vertical: 12),
                  borderRadius: BorderRadius.circular(12),
                  onPressed: () => shareText('https://$link'),
                  child: Text(l10n.share),
                ),
              ),
            ],
          ),
          if (joinedLabel != null) ...[
            const SizedBox(height: 12),
            GestureDetector(
              onTap: onOpenMembers,
              child: Row(
                children: [
                  TelegramAvatarStack(
                    names: previewNames,
                    imageUrls: previewUrls,
                  ),
                  const SizedBox(width: 8),
                  Text(
                    joinedLabel!,
                    style: const TextStyle(
                      color: TelegramColors.iosBlue,
                      fontSize: 16,
                      fontWeight: FontWeight.w500,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ],
      ),
    );
  }
}

class TelegramMenuAction {
  const TelegramMenuAction(this.title, this.onTap, {this.destructive = false});

  final String title;
  final VoidCallback onTap;
  final bool destructive;
}

class TelegramReactionBar extends StatelessWidget {
  const TelegramReactionBar({
    super.key,
    required this.onSelected,
    this.emojis = const ['👍', '❤', '🔥', '🥰', '👏', '😁', '🎉', '🤔'],
  });

  final ValueChanged<String> onSelected;
  final List<String> emojis;

  @override
  Widget build(BuildContext context) {
    final colors = context.tg;
    return Material(
      color: Colors.transparent,
      child: Container(
        margin: const EdgeInsets.fromLTRB(16, 0, 16, 10),
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 8),
        decoration: BoxDecoration(
          color: colors.cellBackground,
          borderRadius: BorderRadius.circular(22),
        ),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.spaceEvenly,
          children: [
            for (final emoji in emojis)
              GestureDetector(
                onTap: () {
                  Navigator.pop(context);
                  onSelected(emoji);
                },
                child: Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 2),
                  child: Text(emoji, style: const TextStyle(fontSize: 26)),
                ),
              ),
          ],
        ),
      ),
    );
  }
}

Future<void> showTelegramContextMenu(
  BuildContext context, {
  required List<TelegramMenuAction> actions,
  Widget? header,
}) {
  final l10n = L10n.of(context);
  return showCupertinoModalPopup<void>(
    context: context,
    filter: ImageFilter.blur(sigmaX: 12, sigmaY: 12),
    builder: (context) => Column(
      mainAxisAlignment: MainAxisAlignment.end,
      children: [
        if (header != null) header,
        CupertinoActionSheet(
          actions: [
            for (final action in actions)
              CupertinoActionSheetAction(
                isDestructiveAction: action.destructive,
                onPressed: () {
                  Navigator.pop(context);
                  action.onTap();
                },
                child: Text(action.title),
              ),
          ],
          cancelButton: CupertinoActionSheetAction(
            onPressed: () => Navigator.pop(context),
            child: Text(l10n.cancel),
          ),
        ),
      ],
    ),
  );
}

class SheetRoute<T> extends PageRouteBuilder<T> {
  SheetRoute({required WidgetBuilder builder})
    : super(
        opaque: false,
        barrierDismissible: true,
        barrierColor: Colors.black.withValues(alpha: 0.32),
        pageBuilder: (context, animation, secondaryAnimation) {
          return builder(context);
        },
        transitionsBuilder: (context, animation, secondaryAnimation, child) {
          final curved = CurvedAnimation(
            parent: animation,
            curve: Curves.easeOutCubic,
          );
          return BackdropFilter(
            filter: ImageFilter.blur(
              sigmaX: 22 * curved.value,
              sigmaY: 22 * curved.value,
            ),
            child: SlideTransition(
              position: Tween<Offset>(
                begin: const Offset(0, 1),
                end: Offset.zero,
              ).animate(curved),
              child: child,
            ),
          );
        },
      );
}

Future<void> copyText(
  BuildContext context,
  String value,
  String message,
) async {
  await Clipboard.setData(ClipboardData(text: value));
  if (!context.mounted) {
    return;
  }
  final l10n = L10n.of(context);
  showCupertinoDialog<void>(
    context: context,
    builder: (context) => CupertinoAlertDialog(
      title: Text(l10n.ready),
      content: Text(message),
      actions: [
        CupertinoDialogAction(
          onPressed: () => Navigator.of(context).pop(),
          child: Text(l10n.ok),
        ),
      ],
    ),
  );
}

Future<void> shareText(String text) async {
  await Share.share(text);
}

String formatMemberDate(BuildContext context, DateTime date) {
  final l10n = L10n.of(context);
  return DateFormat(l10n.datePattern(), l10n.languageCode).format(date);
}

String formatCompactNumber(int value) {
  if (value >= 1000000) {
    return '${(value / 1000000).toStringAsFixed(value % 1000000 == 0 ? 0 : 1)}M';
  }
  if (value >= 1000) {
    return '${(value / 1000).toStringAsFixed(value % 1000 == 0 ? 0 : 1)}K';
  }
  return '$value';
}
