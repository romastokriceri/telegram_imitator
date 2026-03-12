import 'package:flutter/cupertino.dart';
import 'package:flutter/material.dart';
import 'dart:async';

import '../localization/app_strings.dart';
import '../theme/app_colors.dart';
import '../config/ui_flags.dart';

class RecentActivityEvent {
  const RecentActivityEvent({
    required this.userName,
    required this.dateTime,
    required this.isJoin,
    this.link,
    this.linkOwner,
    this.emoji,
  });

  final String userName;
  final DateTime dateTime;
  final bool isJoin;
  final String? link;
  final String? linkOwner;
  final String? emoji;

  factory RecentActivityEvent.joined({
    required String userName,
    required DateTime dateTime,
    String? link,
    String? linkOwner,
    String? emoji,
  }) {
    return RecentActivityEvent(
      userName: userName,
      dateTime: dateTime,
      isJoin: true,
      link: link,
      linkOwner: linkOwner,
      emoji: emoji,
    );
  }

  factory RecentActivityEvent.left({
    required String userName,
    required DateTime dateTime,
    String? emoji,
  }) {
    return RecentActivityEvent(
      userName: userName,
      dateTime: dateTime,
      isJoin: false,
      emoji: emoji,
    );
  }
}

class RecentActivitiesPage extends StatefulWidget {
  const RecentActivitiesPage({
    super.key,
    this.channelName = '',
    this.activities = const <RecentActivityEvent>[],
  });

  final String channelName;
  final List<RecentActivityEvent> activities;

  @override
  State<RecentActivitiesPage> createState() => _RecentActivitiesPageState();
}

class _RecentActivitiesPageState extends State<RecentActivitiesPage> {
  final ScrollController _scrollController = ScrollController();
  final GlobalKey _listViewKey = GlobalKey();
  final Map<String, GlobalKey> _dateHeaderKeys = <String, GlobalKey>{};

  Timer? _hideDateTimer;
  String? _floatingDateLabel;
  bool _showFloatingDate = false;

  @override
  void dispose() {
    _hideDateTimer?.cancel();
    _scrollController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final t = AppStrings.of(context);
    final sorted = List<RecentActivityEvent>.from(widget.activities)
      ..sort((a, b) => b.dateTime.compareTo(a.dateTime));
    final grouped = _groupByDate(sorted, t);
    final dates = grouped.keys.toList();
    _syncDateHeaderKeys(dates);
    final bool simulateChrome = useSimulatedIOSChrome;

    return Scaffold(
      backgroundColor: AppColors.black,
      body: Column(
        children: [
          if (simulateChrome) _buildStatusBar(),
          _buildTopBar(context, t, simulateChrome),
          Expanded(
            child: Stack(
              children: [
                Container(
                  decoration: const BoxDecoration(
                    color: AppColors.black,
                    image: DecorationImage(
                      image: AssetImage('assets/bg.jpg'),
                      fit: BoxFit.cover,
                      alignment: Alignment.topCenter,
                    ),
                  ),
                ),
                dates.isEmpty
                    ? Center(
                        child: Text(
                          t.noEvents,
                          style: const TextStyle(
                            color: AppColors.white,
                            fontSize: 14,
                            fontFamily: '.SF Pro Text',
                          ),
                        ),
                      )
                    : NotificationListener<ScrollNotification>(
                        onNotification: (notification) {
                          if (notification is ScrollUpdateNotification ||
                              notification is OverscrollNotification ||
                              notification is UserScrollNotification) {
                            _handleScrolling(dates);
                          } else if (notification is ScrollEndNotification) {
                            _scheduleDateHide();
                          }
                          return false;
                        },
                        child: ListView.builder(
                          key: _listViewKey,
                          controller: _scrollController,
                          physics: const BouncingScrollPhysics(),
                          padding: const EdgeInsets.only(top: 8, bottom: 90),
                          itemCount: dates.length,
                          itemBuilder: (context, index) {
                            final date = dates[index];
                            final events = grouped[date] ?? const [];

                            return Column(
                              children: [
                                _buildDateSeparator(
                                  date,
                                  key: _dateHeaderKeys[date],
                                ),
                                ...events.asMap().entries.map(
                                      (entry) => _buildAnimatedBubble(
                                        entry.value,
                                        entry.key,
                                        t,
                                      ),
                                    ),
                              ],
                            );
                          },
                        ),
                      ),
                if (_showFloatingDate && _floatingDateLabel != null)
                  Positioned(
                    top: 8,
                    left: 0,
                    right: 0,
                    child: IgnorePointer(
                      child: AnimatedOpacity(
                        duration: const Duration(milliseconds: 140),
                        opacity: _showFloatingDate ? 1 : 0,
                        child: _buildFloatingDateIndicator(_floatingDateLabel!),
                      ),
                    ),
                  ),
                Align(
                  alignment: Alignment.bottomCenter,
                  child: _buildBottomBar(context, t),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  void _syncDateHeaderKeys(List<String> dates) {
    _dateHeaderKeys.removeWhere((date, _) => !dates.contains(date));
    for (final date in dates) {
      _dateHeaderKeys.putIfAbsent(date, () => GlobalKey());
    }
  }

  void _handleScrolling(List<String> dates) {
    final nextDate = _resolveCurrentDate(dates);
    if (nextDate == null) {
      return;
    }

    if (_floatingDateLabel != nextDate || !_showFloatingDate) {
      setState(() {
        _floatingDateLabel = nextDate;
        _showFloatingDate = true;
      });
    }

    _scheduleDateHide();
  }

  void _scheduleDateHide() {
    _hideDateTimer?.cancel();
    _hideDateTimer = Timer(const Duration(milliseconds: 800), () {
      if (!mounted || !_showFloatingDate) {
        return;
      }
      setState(() {
        _showFloatingDate = false;
      });
    });
  }

  String? _resolveCurrentDate(List<String> dates) {
    if (dates.isEmpty) {
      return null;
    }

    final listContext = _listViewKey.currentContext;
    final listBox =
        listContext?.findRenderObject() is RenderBox ? listContext!.findRenderObject() as RenderBox : null;

    if (listBox == null || !listBox.attached) {
      return _floatingDateLabel ?? dates.first;
    }

    final viewportTop = listBox.localToGlobal(Offset.zero).dy + 4;
    String? aboveDate;
    double aboveDy = -double.infinity;
    String? belowDate;
    double belowDy = double.infinity;

    for (final date in dates) {
      final key = _dateHeaderKeys[date];
      final context = key?.currentContext;
      final renderObject = context?.findRenderObject();
      if (renderObject is! RenderBox || !renderObject.attached) {
        continue;
      }

      final dy = renderObject.localToGlobal(Offset.zero).dy;
      if (dy <= viewportTop && dy > aboveDy) {
        aboveDy = dy;
        aboveDate = date;
      }
      if (dy > viewportTop && dy < belowDy) {
        belowDy = dy;
        belowDate = date;
      }
    }

    return aboveDate ?? belowDate ?? _floatingDateLabel ?? dates.first;
  }

  Widget _buildStatusBar() {
    final now = DateTime.now();
    final hh = now.hour.toString().padLeft(2, '0');
    final mm = now.minute.toString().padLeft(2, '0');

    return Container(
      height: 44,
      width: double.infinity,
      color: AppColors.black,
      padding: const EdgeInsets.symmetric(horizontal: 16),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(
            '$hh:$mm',
            style: const TextStyle(
              color: AppColors.white,
              fontSize: 17,
              fontWeight: FontWeight.w500,
              fontFamily: '.SF Pro Text',
            ),
          ),
          const Row(
            children: [
              Text(
                'LTE',
                style: TextStyle(
                  color: AppColors.white,
                  fontSize: 14,
                  fontWeight: FontWeight.w500,
                  fontFamily: '.SF Pro Text',
                ),
              ),
              SizedBox(width: 4),
              _SignalBars(),
              SizedBox(width: 8),
              Icon(
                CupertinoIcons.battery_75_percent,
                color: AppColors.white,
                size: 26,
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildTopBar(BuildContext context, AppStrings t, bool simulateChrome) {
    final topInset = simulateChrome ? 0.0 : MediaQuery.of(context).padding.top;
    return Container(
      height: 50 + topInset,
      width: double.infinity,
      decoration: BoxDecoration(
        color: AppColors.darkGray.withOpacity(0.92),
        border: const Border(
          bottom: BorderSide(color: AppColors.borderGray, width: 0.4),
        ),
      ),
      padding: EdgeInsets.only(top: topInset, left: 8, right: 8),
      child: Row(
        children: [
          CupertinoButton(
            padding: EdgeInsets.zero,
            onPressed: () => Navigator.of(context).pop(),
            child: const Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(
                  CupertinoIcons.back,
                  color: AppColors.blue,
                  size: 22,
                ),
                SizedBox(width: 2),
                Text(
                  'Назад',
                  style: TextStyle(
                    color: AppColors.blue,
                    fontSize: 17,
                    fontFamily: '.SF Pro Text',
                  ),
                ),
              ],
            ),
          ),
          Expanded(
            child: Center(
              child: Text(
                widget.channelName.isNotEmpty
                    ? widget.channelName
                    : t.recentEvents,
                style: const TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.w600,
                  color: AppColors.white,
                  fontFamily: '.SF Pro Text',
                ),
                overflow: TextOverflow.ellipsis,
              ),
            ),
          ),
          Padding(
            padding: const EdgeInsets.only(right: 2),
            child: CupertinoButton(
              padding: EdgeInsets.zero,
              onPressed: () {},
              child: const Icon(
                CupertinoIcons.search,
                color: AppColors.blue,
                size: 22,
              ),
            ),
          ),
        ],
      ),
    );
  }

  Map<String, List<RecentActivityEvent>> _groupByDate(
    List<RecentActivityEvent> events,
    AppStrings t,
  ) {
    final grouped = <String, List<RecentActivityEvent>>{};
    final now = DateTime.now();
    for (final event in events) {
      final dateLabel = _dateLabel(event.dateTime, now, t);
      grouped.putIfAbsent(dateLabel, () => <RecentActivityEvent>[]).add(event);
    }
    return grouped;
  }

  String _dateLabel(DateTime value, DateTime now, AppStrings t) {
    final date = DateTime(value.year, value.month, value.day);
    final today = DateTime(now.year, now.month, now.day);
    if (date == today) {
      return t.today;
    }
    if (date == today.subtract(const Duration(days: 1))) {
      return t.yesterday;
    }

    final month = t.shortMonths[value.month - 1];
    if (t.isRu) {
      if (value.year == now.year) {
        return '${value.day} $month';
      }
      return '${value.day} $month ${value.year}';
    }
    if (value.year == now.year) {
      return '$month ${value.day}';
    }
    return '$month ${value.day}, ${value.year}';
  }

  Widget _buildDateSeparator(String date, {Key? key}) {
    return Container(
      key: key,
      margin: const EdgeInsets.only(top: 10),
      child: Center(
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 2),
          decoration: BoxDecoration(
            color: AppColors.containerColor.withOpacity(0.85),
            borderRadius: BorderRadius.circular(10),
          ),
          child: Text(
            date,
            style: const TextStyle(
              color: AppColors.white,
              fontSize: 12,
              fontWeight: FontWeight.w600,
              fontFamily: '.SF Pro Text',
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildFloatingDateIndicator(String date) {
    return Center(
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 2),
        decoration: BoxDecoration(
          color: AppColors.containerColor.withOpacity(0.88),
          borderRadius: BorderRadius.circular(10),
        ),
        child: Text(
          date,
          style: const TextStyle(
            color: AppColors.white,
            fontSize: 12,
            fontWeight: FontWeight.w600,
            fontFamily: '.SF Pro Text',
          ),
        ),
      ),
    );
  }

  Widget _buildAnimatedBubble(
    RecentActivityEvent event,
    int index,
    AppStrings t,
  ) {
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
      child: _buildActivityBubble(event, t),
    );
  }

  Widget _buildActivityBubble(RecentActivityEvent event, AppStrings t) {
    final displayLink = event.link == null
        ? null
        : (event.link!.length > 18
            ? '${event.link!.substring(0, 18)}...'
            : event.link!);

    final textSpans = <InlineSpan>[
      TextSpan(
        text: '${event.userName} ',
        style: const TextStyle(
          color: AppColors.white,
          fontWeight: FontWeight.w600,
          fontFamily: '.SF Pro Text',
        ),
      ),
      TextSpan(
        text: event.isJoin ? t.joinedViaInvite : t.leftChannel,
        style: const TextStyle(
          color: AppColors.white,
          fontFamily: '.SF Pro Text',
        ),
      ),
    ];

    if (displayLink != null && event.isJoin) {
      textSpans.add(
        TextSpan(
          text: ' $displayLink',
          style: const TextStyle(
            color: AppColors.white,
            fontWeight: FontWeight.w600,
            fontFamily: '.SF Pro Text',
          ),
        ),
      );
    }

    if (event.linkOwner != null &&
        event.linkOwner!.isNotEmpty &&
        event.isJoin) {
      textSpans.add(TextSpan(text: ', ${t.approvedBy} '));
      textSpans.add(
        TextSpan(
          text: event.linkOwner!,
          style: const TextStyle(
            color: AppColors.white,
            fontWeight: FontWeight.w500,
            fontFamily: '.SF Pro Text',
          ),
        ),
      );
    }

    if (event.emoji != null && event.emoji!.isNotEmpty) {
      textSpans.add(TextSpan(text: ' ${event.emoji}'));
    }

    final textSpan = TextSpan(
      style: const TextStyle(fontSize: 12, fontFamily: '.SF Pro Text'),
      children: textSpans,
    );

    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 3, horizontal: 34),
      child: LayoutBuilder(
        builder: (context, constraints) {
          const bubblePadding =
              EdgeInsets.symmetric(horizontal: 10, vertical: 8);
          return CustomPaint(
            painter: _BubblePainter(
              textSpan,
              constraints.maxWidth - bubblePadding.horizontal,
              bubblePadding,
            ),
            child: Padding(
              padding: bubblePadding,
              child: RichText(
                softWrap: true,
                textAlign: TextAlign.center,
                text: textSpan,
              ),
            ),
          );
        },
      ),
    );
  }

  Widget _buildBottomBar(BuildContext context, AppStrings t) {
    return Container(
      height: 80,
      decoration: BoxDecoration(
        color: AppColors.darkGray.withOpacity(0.99),
        border: const Border(
          top: BorderSide(color: AppColors.borderGray, width: 0.3),
        ),
      ),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          const SizedBox(),
          Align(
            alignment: Alignment.topCenter,
            child: Padding(
              padding: const EdgeInsets.only(top: 12, left: 45),
              child: GestureDetector(
                onTap: () => _showSettings(context, t),
                child: Text(
                  t.settings,
                  style: const TextStyle(
                    color: AppColors.blue,
                    fontSize: 17,
                    fontFamily: '.SF Pro Text',
                  ),
                ),
              ),
            ),
          ),
          const Align(
            alignment: Alignment.topRight,
            child: Padding(
              padding: EdgeInsets.only(top: 10, right: 12),
              child: Icon(CupertinoIcons.question_circle, size: 26),
            ),
          ),
        ],
      ),
    );
  }

  void _showSettings(BuildContext context, AppStrings t) {
    showCupertinoModalPopup<void>(
      context: context,
      builder: (sheetContext) => CupertinoActionSheet(
        title: Text(t.activitySettings),
        message: Text(t.chooseEventsToShow),
        actions: [
          CupertinoActionSheetAction(
            onPressed: () => Navigator.pop(sheetContext),
            child: Text(t.allEvents),
          ),
        ],
        cancelButton: CupertinoActionSheetAction(
          isDefaultAction: true,
          onPressed: () => Navigator.pop(sheetContext),
          child: Text(t.cancel),
        ),
      ),
    );
  }
}

class _SignalBars extends StatelessWidget {
  const _SignalBars();

  @override
  Widget build(BuildContext context) {
    return Row(
      crossAxisAlignment: CrossAxisAlignment.end,
      children: List.generate(4, (index) {
        return Container(
          margin: EdgeInsets.only(right: index < 3 ? 1.5 : 0),
          width: 3,
          height: 4 + (index * 2),
          decoration: BoxDecoration(
            color: AppColors.white,
            borderRadius: BorderRadius.circular(2),
          ),
        );
      }),
    );
  }
}

class _BubblePainter extends CustomPainter {
  const _BubblePainter(this.textSpan, this.maxWidth, this.padding);

  final TextSpan textSpan;
  final double maxWidth;
  final EdgeInsets padding;

  @override
  void paint(Canvas canvas, Size size) {
    final textPainter = TextPainter(
      text: textSpan,
      textAlign: TextAlign.center,
      textDirection: TextDirection.ltr,
      maxLines: null,
    )..layout(maxWidth: maxWidth);

    final fillPaint = Paint()
      ..color = AppColors.containerColor.withOpacity(0.88)
      ..style = PaintingStyle.fill;

    final lineMetrics = textPainter.computeLineMetrics();
    if (lineMetrics.isEmpty) {
      return;
    }

    for (final line in lineMetrics) {
      final dx = (maxWidth - line.width) / 2;

      final rect = RRect.fromRectAndRadius(
        Rect.fromLTWH(
          padding.left + dx - 6,
          padding.top + line.baseline - line.ascent - 3,
          line.width + 12,
          line.height + 6,
        ),
        const Radius.circular(14),
      );

      canvas.drawRRect(rect, fillPaint);
    }
    // Текст малює RichText у child, тут НЕ малюємо — інакше дублюється
  }

  @override
  bool shouldRepaint(covariant _BubblePainter oldDelegate) =>
      oldDelegate.textSpan != textSpan || oldDelegate.maxWidth != maxWidth;
}
