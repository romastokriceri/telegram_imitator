import 'package:flutter/cupertino.dart';
import 'package:flutter/material.dart';

import '../app_scope.dart';
import '../l10n/l10n.dart';
import '../models/channel_models.dart';
import '../theme/telegram_theme.dart';
import '../widgets/telegram_ui.dart';

class InviteLinkMembersPage extends StatefulWidget {
  const InviteLinkMembersPage({super.key, required this.link});

  final InviteLinkModel link;

  @override
  State<InviteLinkMembersPage> createState() => _InviteLinkMembersPageState();
}

class _InviteLinkMembersPageState extends State<InviteLinkMembersPage> {
  double _extent = 0.62;
  bool _requestedMembers = false;

  bool get _expanded => _extent >= 0.97;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_requestedMembers) return;
    _requestedMembers = true;
    AppScope.of(context).loadLinkMembers(widget.link);
  }

  @override
  Widget build(BuildContext context) {
    final store = AppScope.of(context);
    final members = store.membersForLink(widget.link);
    final l10n = L10n.of(context);
    final colors = context.tg;
    final topRadius = _expanded ? 0.0 : 14.0;
    final topInset = _expanded ? MediaQuery.paddingOf(context).top : 0.0;

    return NotificationListener<DraggableScrollableNotification>(
      onNotification: (notification) {
        setState(() => _extent = notification.extent);
        return false;
      },
      child: Material(
        color: Colors.transparent,
        child: DraggableScrollableSheet(
          initialChildSize: 0.62,
          minChildSize: 0.45,
          maxChildSize: 1,
          snap: true,
          snapSizes: const [0.62, 1],
          shouldCloseOnMinExtent: false,
          builder: (context, scrollController) {
            return ClipRRect(
              borderRadius: BorderRadius.vertical(
                top: Radius.circular(topRadius),
              ),
              child: Material(
                color: colors.sheetFill,
                child: Column(
                  children: [
                    SizedBox(height: topInset),
                    _SheetHeader(
                      title: widget.link.title.isEmpty
                          ? '.'
                          : widget.link.title,
                      onDone: () => Navigator.pop(context),
                    ),
                    Expanded(
                      child: ListView(
                        controller: scrollController,
                        physics: const AlwaysScrollableScrollPhysics(
                          parent: BouncingScrollPhysics(),
                        ),
                        padding: const EdgeInsets.fromLTRB(16, 8, 16, 32),
                        children: [
                          TelegramInviteLinkCard(link: widget.link.link),
                          TelegramSectionHeader(l10n.linkCreated),
                          TelegramSectionCard(
                            margin: EdgeInsets.zero,
                            children: [
                              TelegramSettingsRow(
                                title: widget.link.createdBy,
                                subtitle: formatMemberDate(
                                  context,
                                  widget.link.createdAt,
                                ),
                                leading: TelegramAvatar(
                                  size: 40,
                                  name: widget.link.createdBy,
                                  imageUrl: mockAvatarUrl(
                                    widget.link.createdBy,
                                  ),
                                  isPremium: true,
                                ),
                              ),
                            ],
                          ),
                          Padding(
                            padding: const EdgeInsets.fromLTRB(4, 22, 4, 8),
                            child: Text(
                              '${widget.link.joinCount} ${l10n.joinedCount}',
                              style: TextStyle(
                                color: colors.secondaryText,
                                fontSize: 13,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                          ),
                          TelegramSectionCard(
                            margin: EdgeInsets.zero,
                            children: [
                              for (final member in members)
                                TelegramSettingsRow(
                                  title: member.userName,
                                  subtitle: formatMemberDate(
                                    context,
                                    member.joinedAt,
                                  ),
                                  leading: TelegramAvatar(
                                    size: 40,
                                    name: member.userName,
                                    imageUrl: member.avatarUrl,
                                    isPremium: member.isPremium,
                                  ),
                                  trailing: member.emojiUrl.isEmpty
                                      ? null
                                      : TgsEmojiStatus(
                                          url: member.emojiUrl,
                                          api: store.api,
                                        ),
                                  onLongPress: () => showTelegramContextMenu(
                                    context,
                                    actions: [
                                      TelegramMenuAction(
                                        l10n.copy,
                                        () => copyText(
                                          context,
                                          member.userName,
                                          l10n.copied,
                                        ),
                                      ),
                                    ],
                                  ),
                                ),
                            ],
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),
            );
          },
        ),
      ),
    );
  }
}

class _SheetHeader extends StatelessWidget {
  const _SheetHeader({required this.title, required this.onDone});

  final String title;
  final VoidCallback onDone;

  @override
  Widget build(BuildContext context) {
    final colors = context.tg;
    final l10n = L10n.of(context);
    return Column(
      children: [
        const SizedBox(height: 6),
        Container(
          width: 36,
          height: 5,
          decoration: BoxDecoration(
            color: colors.separator,
            borderRadius: BorderRadius.circular(3),
          ),
        ),
        Padding(
          padding: const EdgeInsets.fromLTRB(8, 2, 8, 0),
          child: Row(
            children: [
              CupertinoButton(
                padding: const EdgeInsets.symmetric(horizontal: 8),
                onPressed: () {},
                child: Text(l10n.edit, style: const TextStyle(fontSize: 17)),
              ),
              Expanded(
                child: Text(
                  title,
                  textAlign: TextAlign.center,
                  style: const TextStyle(
                    fontSize: 17,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
              CupertinoButton(
                padding: const EdgeInsets.symmetric(horizontal: 8),
                onPressed: onDone,
                child: Text(
                  l10n.done,
                  style: const TextStyle(
                    fontSize: 17,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}
