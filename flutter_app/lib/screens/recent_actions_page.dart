import 'package:flutter/cupertino.dart';
import 'package:flutter/material.dart';

import '../app_scope.dart';
import '../data/mock_store.dart';
import '../l10n/l10n.dart';
import '../models/channel_models.dart';
import '../theme/telegram_theme.dart';
import '../widgets/bubble_painter.dart';
import '../widgets/telegram_ui.dart';

class RecentActionsPage extends StatelessWidget {
  const RecentActionsPage({super.key});

  @override
  Widget build(BuildContext context) {
    final store = AppScope.of(context);
    final events = store.activities;
    final colors = context.tg;
    final l10n = L10n.of(context);

    return Scaffold(
      backgroundColor: colors.wallpaperGreen,
      appBar: AppBar(
        backgroundColor: colors.barBackground,
        leadingWidth: 96,
        leading: const TelegramBackButton(),
        title: Column(
          children: [
            Text(
              store.channel.title,
              style: TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.w600,
                color: colors.primaryText,
              ),
            ),
            Text(
              l10n.allActions,
              style: TextStyle(
                fontSize: 12,
                fontWeight: FontWeight.w400,
                color: colors.secondaryText,
              ),
            ),
          ],
        ),
        centerTitle: true,
        actions: [
          CupertinoButton(
            padding: const EdgeInsets.only(right: 8),
            onPressed: () {},
            child: const Icon(
              CupertinoIcons.search,
              color: TelegramColors.iosBlue,
            ),
          ),
        ],
      ),
      body: Stack(
        children: [
          Positioned.fill(
            child: DecoratedBox(
              decoration: BoxDecoration(
                color: colors.wallpaperGreen,
                image: Theme.of(context).brightness == Brightness.dark
                    ? const DecorationImage(
                        image: AssetImage('assets/bg.jpg'),
                        fit: BoxFit.cover,
                        alignment: Alignment.topCenter,
                      )
                    : null,
              ),
            ),
          ),
          Column(
            children: [
              Expanded(
                child: ListView.builder(
                  physics: const BouncingScrollPhysics(),
                  padding: const EdgeInsets.fromLTRB(20, 10, 20, 16),
                  itemCount: events.length + 1,
                  itemBuilder: (context, index) {
                    if (index == 0) {
                      return const _ChannelPostBubble();
                    }
                    return _ServiceBubble(event: events[index - 1]);
                  },
                ),
              ),
              Container(
                decoration: BoxDecoration(
                  color: colors.barBackground,
                  border: Border(
                    top: BorderSide(color: colors.separator, width: 0.5),
                  ),
                ),
                child: SafeArea(
                  top: false,
                  child: SizedBox(
                    height: 44,
                    child: Center(
                      child: CupertinoButton(
                        padding: EdgeInsets.zero,
                        onPressed: () => Navigator.pop(context),
                        child: Text(
                          l10n.settings,
                          style: const TextStyle(
                            fontSize: 17,
                            color: TelegramColors.iosBlue,
                          ),
                        ),
                      ),
                    ),
                  ),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _ChannelPostBubble extends StatelessWidget {
  const _ChannelPostBubble();

  @override
  Widget build(BuildContext context) {
    final colors = context.tg;
    final l10n = L10n.of(context);
    final dark = Theme.of(context).brightness == Brightness.dark;
    return Align(
      alignment: Alignment.centerLeft,
      child: GestureDetector(
        onLongPress: () => showTelegramContextMenu(
          context,
          actions: [
            TelegramMenuAction(
              l10n.copy,
              () => copyText(context, MockStore.channelPost, l10n.copied),
            ),
          ],
        ),
        child: Container(
          margin: const EdgeInsets.only(bottom: 10, right: 48),
          padding: const EdgeInsets.fromLTRB(12, 6, 12, 6),
          decoration: BoxDecoration(
            color: dark ? const Color(0xFF1F2C33) : Colors.white,
            borderRadius: const BorderRadius.only(
              topLeft: Radius.circular(16),
              topRight: Radius.circular(16),
              bottomRight: Radius.circular(16),
              bottomLeft: Radius.circular(8),
            ),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            mainAxisSize: MainAxisSize.min,
            children: [
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Padding(
                    padding: EdgeInsets.only(right: 8, top: 2),
                    child: SizedBox(
                      width: 3,
                      height: 52,
                      child: DecoratedBox(
                        decoration: BoxDecoration(
                          color: Color(0xFFAF52DE),
                          borderRadius: BorderRadius.all(Radius.circular(2)),
                        ),
                      ),
                    ),
                  ),
                  Expanded(
                    child: Text(
                      MockStore.channelPost,
                      style: TextStyle(
                        fontSize: 15,
                        height: 1.25,
                        color: dark ? Colors.white : const Color(0xFF000000),
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 4),
              Align(
                alignment: Alignment.centerRight,
                child: Text(
                  '1,3K  ·  20:15',
                  style: TextStyle(fontSize: 11, color: colors.secondaryText),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _ServiceBubble extends StatefulWidget {
  const _ServiceBubble({required this.event});

  final ActivityEvent event;

  @override
  State<_ServiceBubble> createState() => _ServiceBubbleState();
}

class _ServiceBubbleState extends State<_ServiceBubble> {
  bool _pressed = false;

  @override
  Widget build(BuildContext context) {
    final colors = context.tg;
    final l10n = L10n.of(context);
    final textSpan = _spanFor(widget.event, l10n);
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 3, horizontal: 8),
      child: Center(
        child: GestureDetector(
          onTapDown: (_) => setState(() => _pressed = true),
          onTapUp: (_) => setState(() => _pressed = false),
          onTapCancel: () => setState(() => _pressed = false),
          onLongPress: () {
            setState(() => _pressed = false);
            showTelegramContextMenu(
              context,
              actions: [
                TelegramMenuAction(
                  l10n.copy,
                  () => copyText(context, textSpan.toPlainText(), l10n.copied),
                ),
              ],
            );
          },
          child: AnimatedScale(
            scale: _pressed ? 1.05 : 1,
            duration: const Duration(milliseconds: 90),
            curve: Curves.easeOut,
            child: ServiceMessageChip(text: textSpan, color: colors.joinBubble),
          ),
        ),
      ),
    );
  }

  TextSpan _spanFor(ActivityEvent event, L10n l10n) {
    const base = TextStyle(
      fontSize: 13,
      height: 1.25,
      color: Colors.white,
      fontWeight: FontWeight.w600,
      fontFamily: '.SF Pro Text',
    );
    const bold = TextStyle(
      fontSize: 13,
      height: 1.25,
      color: Colors.white,
      fontWeight: FontWeight.w800,
      fontFamily: '.SF Pro Text',
    );

    final children = <InlineSpan>[
      TextSpan(
        text: event.emoji.isEmpty
            ? event.userName
            : '${event.userName} ${event.emoji}',
        style: bold,
      ),
    ];

    switch (event.kind) {
      case ActivityKind.joined:
        children.add(TextSpan(text: l10n.joinedVia));
        if (event.link != null) {
          children.add(TextSpan(text: event.link, style: bold));
        }
      case ActivityKind.left:
        children.add(TextSpan(text: l10n.leftChannel));
      case ActivityKind.approved:
        children.add(TextSpan(text: l10n.joinedLink));
        if (event.link != null) {
          children.add(TextSpan(text: event.link, style: bold));
        }
        if (event.requestName != null) {
          children.add(TextSpan(text: l10n.requestApproved));
          children.add(TextSpan(text: event.requestName, style: bold));
        }
    }

    return TextSpan(style: base, children: children);
  }
}
