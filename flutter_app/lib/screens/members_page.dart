import 'package:flutter/cupertino.dart';
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../app_scope.dart';
import '../l10n/l10n.dart';
import '../models/channel_models.dart';
import '../theme/telegram_theme.dart';
import '../widgets/telegram_ui.dart';

class MembersPage extends StatefulWidget {
  const MembersPage({
    super.key,
    required this.title,
    required this.members,
    this.showCount = false,
    this.allowRemove = false,
  });

  final String title;
  final List<MemberInfo> members;
  final bool showCount;
  final bool allowRemove;

  @override
  State<MembersPage> createState() => _MembersPageState();
}

class _MembersPageState extends State<MembersPage> {
  String _query = '';

  @override
  Widget build(BuildContext context) {
    final colors = context.tg;
    final l10n = L10n.of(context);
    final settings = widget.allowRemove ? AppScope.of(context) : null;
    final hidden = settings?.removedSubscriberIds ?? const <String>{};
    final visible = widget.members
        .where((member) => !hidden.contains(member.id))
        .toList();
    final filtered = visible
        .where((m) => m.name.toLowerCase().contains(_query.toLowerCase()))
        .toList();

    return Scaffold(
      backgroundColor: colors.groupedBackground,
      appBar: AppBar(
        backgroundColor: colors.cellBackground,
        leading: const BackButton(color: TelegramColors.iosBlue),
        title: Column(
          children: [
            Text(widget.title),
            if (widget.showCount)
              Text(
                NumberFormat.decimalPattern(
                  l10n.languageCode,
                ).format(visible.length),
                style: TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.w400,
                  color: colors.secondaryText,
                ),
              ),
          ],
        ),
        centerTitle: true,
      ),
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 10, 16, 8),
            child: CupertinoSearchTextField(
              placeholder: l10n.search,
              onChanged: (value) => setState(() => _query = value),
            ),
          ),
          Expanded(
            child: ListView.builder(
              physics: const BouncingScrollPhysics(),
              itemCount: filtered.length,
              itemBuilder: (context, index) {
                final member = filtered[index];
                final row = ColoredBox(
                  color: colors.cellBackground,
                  child: Column(
                    children: [
                      TelegramSettingsRow(
                        title: member.name,
                        subtitle: member.role ?? member.lastSeen,
                        leading: TelegramAvatar(
                          size: 42,
                          name: member.name,
                          imageUrl: member.avatarUrl,
                          isPremium: member.isPremium,
                        ),
                        trailing: member.emojiUrl.isEmpty
                            ? null
                            : TgsEmojiStatus(
                                url: member.emojiUrl,
                                api: AppScope.of(context).api,
                              ),
                        onLongPress: () => showTelegramContextMenu(
                          context,
                          actions: [
                            TelegramMenuAction(
                              l10n.copy,
                              () => copyText(context, member.name, l10n.copied),
                            ),
                          ],
                        ),
                      ),
                      if (index != filtered.length - 1)
                        Padding(
                          padding: const EdgeInsets.only(left: 76),
                          child: Divider(
                            height: 0.5,
                            thickness: 0.5,
                            color: colors.separator,
                          ),
                        ),
                    ],
                  ),
                );

                if (!widget.allowRemove || member.isOwner) {
                  return row;
                }

                return Dismissible(
                  key: ValueKey(member.id),
                  direction: DismissDirection.endToStart,
                  background: ColoredBox(
                    color: TelegramColors.destructive,
                    child: Align(
                      alignment: Alignment.centerRight,
                      child: Padding(
                        padding: const EdgeInsets.only(right: 20),
                        child: Text(
                          l10n.delete,
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 17,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ),
                    ),
                  ),
                  onDismissed: (_) => settings?.removeSubscriber(member.id),
                  child: row,
                );
              },
            ),
          ),
        ],
      ),
    );
  }
}
