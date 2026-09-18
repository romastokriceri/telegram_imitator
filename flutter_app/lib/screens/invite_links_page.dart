import 'package:flutter/cupertino.dart';
import 'package:flutter/material.dart';

import '../app_scope.dart';
import '../l10n/l10n.dart';
import '../models/channel_models.dart';
import '../theme/telegram_theme.dart';
import '../widgets/telegram_ui.dart';
import 'invite_link_members_page.dart';

class InviteLinksPage extends StatelessWidget {
  const InviteLinksPage({super.key});

  @override
  Widget build(BuildContext context) {
    final store = AppScope.of(context);
    final links = store.inviteLinks;
    final primary = links.isEmpty
        ? null
        : links.firstWhere((link) => link.isPrimary, orElse: () => links.first);
    final rest = primary == null
        ? const <InviteLinkModel>[]
        : links.where((link) => link.id != primary.id).toList();
    final colors = context.tg;
    final l10n = L10n.of(context);

    return Scaffold(
      backgroundColor: colors.groupedBackground,
      appBar: AppBar(
        backgroundColor: colors.groupedBackground,
        leading: const BackButton(color: TelegramColors.iosBlue),
        title: Text(l10n.inviteLinksTitle),
        centerTitle: true,
      ),
      body: ListView(
        physics: const BouncingScrollPhysics(),
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 32),
        children: [
          const SizedBox(height: 8),
          const Center(child: Text('🐥', style: TextStyle(fontSize: 72))),
          const SizedBox(height: 10),
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: 28),
            child: Text(
              l10n.inviteHint,
              textAlign: TextAlign.center,
              style: TextStyle(
                color: colors.secondaryText,
                fontSize: 15,
                height: 1.3,
              ),
            ),
          ),
          const SizedBox(height: 22),
          if (primary != null) ...[
            Text(
              l10n.primaryLink,
              style: TextStyle(
                color: colors.secondaryText,
                fontSize: 13,
                fontWeight: FontWeight.w600,
                letterSpacing: 0.3,
              ),
            ),
            const SizedBox(height: 8),
            TelegramInviteLinkCard(
              link: primary.link,
              joinedLabel: l10n.joinedPeople(primary.joinCount),
              previewNames: store
                  .membersForLink(primary)
                  .map((m) => m.userName)
                  .toList(),
              previewUrls: store
                  .membersForLink(primary)
                  .map((m) => m.avatarUrl)
                  .toList(),
              onOpenMembers: () => _openMembers(context, primary),
            ),
            const SizedBox(height: 22),
          ],
          Text(
            l10n.extraLinks,
            style: TextStyle(
              color: colors.secondaryText,
              fontSize: 13,
              fontWeight: FontWeight.w600,
              letterSpacing: 0.3,
            ),
          ),
          const SizedBox(height: 8),
          TelegramSectionCard(
            margin: EdgeInsets.zero,
            children: [
              TelegramSettingsRow(
                title: l10n.createLink,
                leading: const Icon(
                  CupertinoIcons.add,
                  color: TelegramColors.iosBlue,
                ),
                trailing: const SizedBox.shrink(),
                onTap: () {
                  showCupertinoDialog<void>(
                    context: context,
                    builder: (context) => CupertinoAlertDialog(
                      title: Text(l10n.createLink),
                      content: Text(l10n.createLinkStub),
                      actions: [
                        CupertinoDialogAction(
                          onPressed: () => Navigator.pop(context),
                          child: Text(l10n.ok),
                        ),
                      ],
                    ),
                  );
                },
              ),
              for (final link in rest)
                TelegramSettingsRow(
                  title: link.displayTitle,
                  subtitle: l10n.joinedPeople(link.joinCount),
                  leading: Container(
                    width: 36,
                    height: 36,
                    decoration: const BoxDecoration(
                      color: TelegramColors.iosBlue,
                      shape: BoxShape.circle,
                    ),
                    child: const Icon(
                      CupertinoIcons.link,
                      color: Colors.white,
                      size: 16,
                    ),
                  ),
                  onTap: () => _openMembers(context, link),
                  onLongPress: () => showTelegramContextMenu(
                    context,
                    actions: [
                      TelegramMenuAction(
                        l10n.copyLink,
                        () => copyText(
                          context,
                          'https://${link.link}',
                          l10n.copied,
                        ),
                      ),
                      TelegramMenuAction(
                        l10n.shareLink,
                        () => shareText('https://${link.link}'),
                      ),
                    ],
                  ),
                ),
            ],
          ),
        ],
      ),
    );
  }

  static void _openMembers(BuildContext context, InviteLinkModel link) {
    Navigator.of(
      context,
    ).push(SheetRoute<void>(builder: (_) => InviteLinkMembersPage(link: link)));
  }
}
