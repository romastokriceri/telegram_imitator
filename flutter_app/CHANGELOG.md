# Changelog - Design Migration

## [2.0.0] - 2026-02-16

### Added
- New centralized color palette (`AppColors`) in `lib/theme/app_colors.dart`
- New centralized text style system (`AppTextStyles`) in `lib/theme/app_text_styles.dart`
- New `BubblePainter` with shadow and accent border in `lib/widgets/bubble_painter.dart`
- Fade-in and slide-up animation for activity items

### Changed
- Updated `CupertinoApp` theme setup in `lib/main.dart`
- Refreshed activity screen design in `lib/recent_events.dart`:
  - date separators
  - bubble visuals
  - navigation bar styling
  - bottom bar styling

### Preserved
- API integrations
- Data handling and parsing flow
- Channel switching behavior
- Existing routing entry (`RecentActivitiesPage`)
