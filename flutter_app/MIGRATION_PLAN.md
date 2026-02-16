# Design Migration Plan

## Files Updated
- [x] `lib/main.dart`
- [x] `lib/recent_events.dart`
- [x] `lib/theme/app_colors.dart` (new)
- [x] `lib/theme/app_text_styles.dart` (new)
- [x] `lib/widgets/bubble_painter.dart` (new)

## Components Preserved (No Business Logic Changes)
- [x] API calls in `_ApiService`
- [x] Data parsing and mapping in `_loadActivities`
- [x] Channel switching logic
- [x] Activity grouping logic

## Design Improvements Applied
- [x] Centralized color palette (`AppColors`)
- [x] Centralized typography (`AppTextStyles`)
- [x] iOS-style themed `CupertinoApp`
- [x] Sticky date headers with shadow and updated spacing
- [x] Animated list item appearance (`TweenAnimationBuilder`)
- [x] Bubble painter with shadow and accent border
- [x] Updated bottom bar with safe area handling and top shadow
