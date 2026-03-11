import 'package:flutter/cupertino.dart';
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../models/user_model.dart';
import '../providers/users_provider.dart';
import '../theme/app_colors.dart';
import 'recent_events_page.dart';

class UsersListPage extends StatelessWidget {
  const UsersListPage({super.key});

  @override
  Widget build(BuildContext context) {
    final users = context.watch<UsersProvider>().users;

    return CupertinoPageScaffold(
      backgroundColor: AppColors.black,
      navigationBar: CupertinoNavigationBar(
        backgroundColor: AppColors.darkGray.withValues(alpha: 0.92),
        border: const Border(
          bottom: BorderSide(color: AppColors.borderGray, width: 0.4),
        ),
        middle: const Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              'Invite Users',
              style: TextStyle(
                fontSize: 15,
                fontWeight: FontWeight.w600,
                color: AppColors.white,
                fontFamily: '.SF Pro Text',
              ),
            ),
            Text(
              'Linked accounts',
              style: TextStyle(
                fontSize: 12,
                color: AppColors.gray,
                fontFamily: '.SF Pro Text',
              ),
            ),
          ],
        ),
        trailing: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(CupertinoIcons.search, color: AppColors.blue, size: 22),
            const SizedBox(width: 10),
            CupertinoButton(
              padding: EdgeInsets.zero,
              minimumSize: const Size(20, 20),
              onPressed: () => _openEvents(context),
              child: const Icon(
                CupertinoIcons.list_bullet,
                color: AppColors.blue,
                size: 22,
              ),
            ),
          ],
        ),
      ),
      child: Stack(
        children: [
          Container(
            decoration: const BoxDecoration(
              color: AppColors.black,
              image: DecorationImage(image: AssetImage('assets/bg.jpg')),
            ),
          ),
          Padding(
            padding: const EdgeInsets.only(top: 94),
            child: users.isEmpty
                ? _buildEmptyState(context)
                : ListView.builder(
                    physics: const BouncingScrollPhysics(),
                    padding: const EdgeInsets.only(bottom: 90),
                    itemCount: users.length,
                    itemBuilder: (context, index) {
                      final user = users[index];
                      return TweenAnimationBuilder<double>(
                        tween: Tween(begin: 0, end: 1),
                        duration: Duration(milliseconds: 180 + index * 25),
                        curve: Curves.easeOutCubic,
                        builder: (context, value, child) => Opacity(
                          opacity: value,
                          child: Transform.translate(
                            offset: Offset(0, 8 * (1 - value)),
                            child: child,
                          ),
                        ),
                        child: _buildUserRow(context, user),
                      );
                    },
                  ),
          ),
          Align(
            alignment: Alignment.bottomCenter,
            child: _buildBottomBar(context),
          ),
        ],
      ),
    );
  }

  Widget _buildUserRow(BuildContext context, UserModel user) {
    return Dismissible(
      key: ValueKey(user.id),
      direction: DismissDirection.endToStart,
      background: Container(
        margin: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
        decoration: BoxDecoration(
          color: AppColors.accentRed.withValues(alpha: 0.9),
          borderRadius: BorderRadius.circular(12),
        ),
        alignment: Alignment.centerRight,
        padding: const EdgeInsets.only(right: 18),
        child: const Icon(CupertinoIcons.delete, color: AppColors.white),
      ),
      onDismissed: (_) => context.read<UsersProvider>().removeUser(user.id),
      child: Container(
        margin: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
        decoration: BoxDecoration(
          color: AppColors.containerColor.withValues(alpha: 0.92),
          borderRadius: BorderRadius.circular(12),
          boxShadow: [
            BoxShadow(
              color: Colors.black.withValues(alpha: 0.25),
              blurRadius: 8,
              offset: const Offset(0, 2),
            ),
          ],
        ),
        child: Row(
          children: [
            Container(
              width: 34,
              height: 34,
              decoration: BoxDecoration(
                color: AppColors.blue.withValues(alpha: 0.18),
                shape: BoxShape.circle,
                border: Border.all(
                  color: AppColors.blue.withValues(alpha: 0.5),
                ),
              ),
              alignment: Alignment.center,
              child: Text(
                (user.userName.isEmpty
                    ? '?'
                    : user.userName.substring(0, 1).toUpperCase()),
                style: const TextStyle(
                  color: AppColors.white,
                  fontWeight: FontWeight.w600,
                  fontFamily: '.SF Pro Text',
                ),
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    user.userName,
                    style: const TextStyle(
                      color: AppColors.white,
                      fontSize: 15,
                      fontWeight: FontWeight.w600,
                      fontFamily: '.SF Pro Text',
                    ),
                  ),
                  const SizedBox(height: 10),
                  Container(
                    width: double.infinity,
                    padding:
                        const EdgeInsets.symmetric(horizontal: 8, vertical: 5),
                    decoration: BoxDecoration(
                      color: AppColors.black.withValues(alpha: 0.22),
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: Text(
                      user.inviteLink,
                      overflow: TextOverflow.ellipsis,
                      textAlign: TextAlign.center,
                      style: const TextStyle(
                        color: AppColors.gray,
                        fontSize: 12,
                        fontFamily: '.SF Pro Text',
                      ),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(width: 8),
            Text(
              _formatTime(user.joinedAt),
              style: const TextStyle(
                color: AppColors.lightBlue,
                fontSize: 12,
                fontFamily: '.SF Pro Text',
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildEmptyState(BuildContext context) {
    return Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          const Text(
            'No users left',
            style: TextStyle(
              color: AppColors.white,
              fontSize: 17,
              fontWeight: FontWeight.w600,
              fontFamily: '.SF Pro Text',
            ),
          ),
          const SizedBox(height: 8),
          CupertinoButton(
            onPressed: () => context.read<UsersProvider>().resetUsers(),
            child: const Text('Restore test users'),
          ),
        ],
      ),
    );
  }

  Widget _buildBottomBar(BuildContext context) {
    return SafeArea(
      top: false,
      child: Container(
        height: 62,
        decoration: BoxDecoration(
          color: AppColors.darkGray.withValues(alpha: 0.97),
          border: const Border(
            top: BorderSide(color: AppColors.borderGray, width: 0.3),
          ),
          boxShadow: [
            BoxShadow(
              color: Colors.black.withValues(alpha: 0.35),
              blurRadius: 10,
              offset: const Offset(0, -2),
            ),
          ],
        ),
        child: Center(
          child: CupertinoButton(
            padding: EdgeInsets.zero,
            onPressed: () => _showSettings(context),
            child: const Text(
              'Settings',
              style: TextStyle(
                color: AppColors.blue,
                fontSize: 17,
                fontWeight: FontWeight.w600,
                letterSpacing: -0.2,
                fontFamily: '.SF Pro Text',
              ),
            ),
          ),
        ),
      ),
    );
  }

  void _showSettings(BuildContext context) {
    showCupertinoModalPopup<void>(
      context: context,
      builder: (sheetContext) => CupertinoActionSheet(
        title: const Text('Users settings'),
        message: const Text('Manage list and open recent events'),
        actions: [
          CupertinoActionSheetAction(
            onPressed: () {
              Navigator.pop(sheetContext);
              _openEvents(context);
            },
            child: const Text('Open recent events'),
          ),
          CupertinoActionSheetAction(
            onPressed: () {
              Navigator.pop(sheetContext);
              context.read<UsersProvider>().resetUsers();
            },
            child: const Text('Reset deleted users'),
          ),
        ],
        cancelButton: CupertinoActionSheetAction(
          isDefaultAction: true,
          onPressed: () => Navigator.pop(sheetContext),
          child: const Text('Cancel'),
        ),
      ),
    );
  }

  void _openEvents(BuildContext context) {
    Navigator.of(context).push(
      CupertinoPageRoute<void>(builder: (_) => const RecentActivitiesPage()),
    );
  }

  String _formatTime(DateTime dateTime) {
    final hh = dateTime.hour.toString().padLeft(2, '0');
    final mm = dateTime.minute.toString().padLeft(2, '0');
    return '$hh:$mm';
  }
}
