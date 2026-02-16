# 🔄 ПОКРОКОВА ІНСТРУКЦІЯ: Міграція дизайну з tg_pr до flutter_app

## 📋 ОГЛЯД ЗАВДАННЯ

**Мета**: Оновити дизайн у `D:\Telegram_imitator\flutter_app` використовуючи покращення з `D:\Telegram_imitator\tg_pr`

**Що зберігаємо**: 
- Всю бізнес-логіку
- API інтеграції
- Обробку даних
- Навігацію та роутинг

**Що оновлюємо**:
- Кольорову палітру
- Анімації
- Відступи та типографіку
- Тіні та візуальні ефекти

---

## ЕТАП 1: АНАЛІЗ ІСНУЮЧОГО ПРОЄКТУ flutter_app

### Крок 1.1: Створення резервної копії

```powershell
# Перейдіть до проєкту
cd D:\Telegram_imitator\flutter_app

# Створіть повну резервну копію
git init
git add .
git commit -m "Backup before design migration"

# АБО створіть ZIP архів
Compress-Archive -Path "D:\Telegram_imitator\flutter_app" -DestinationPath "D:\Telegram_imitator\flutter_app_backup_$(Get-Date -Format 'yyyyMMdd_HHmmss').zip"
```

### Крок 1.2: Аналіз структури проєкту

```powershell
# Перегляд структури файлів
Get-ChildItem -Path "lib" -Recurse -Filter "*.dart" | Select-Object FullName

# Створіть список файлів для аналізу
Get-ChildItem -Path "lib" -Recurse -Filter "*.dart" | ForEach-Object {
    Write-Host "📄 $($_.Name) - $(($_ | Get-Content | Measure-Object -Line).Lines) рядків"
}
```

**Запишіть відповіді на питання:**

1. **Які екрани є в додатку?**
   - Перегляньте файли в `lib/`
   - Знайдіть всі класи що наслідують `StatefulWidget` або `StatelessWidget`

2. **Які API виклики використовуються?**
   - Шукайте `http`, `dio`, `api`, `fetch` у коді
   - Знайдіть всі файли з мережевими запитами

3. **Яка навігація використовується?**
   - MaterialApp/CupertinoApp routes
   - Navigator.push/pop
   - GoRouter чи інші пакети

4. **Які пакети встановлені?**
   ```powershell
   Get-Content pubspec.yaml
   ```

---

## ЕТАП 2: СТВОРЕННЯ ПЛАНУ МІГРАЦІЇ

### Крок 2.1: Створіть файл аналізу

Створіть `MIGRATION_PLAN.md`:

```markdown
# План міграції дизайну

## Файли для оновлення:
- [ ] lib/main.dart
- [ ] lib/screens/activities_screen.dart (приклад)
- [ ] lib/widgets/activity_card.dart (приклад)
- [ ] lib/theme/colors.dart (створити новий)
- [ ] lib/theme/text_styles.dart (створити новий)

## Компоненти які НЕ чіпаємо:
- [ ] lib/services/api_service.dart
- [ ] lib/models/*.dart
- [ ] lib/controllers/*.dart
- [ ] lib/utils/*.dart

## Нові компоненти з tg_pr:
- [x] Оновлена палітра AppColors
- [x] Анімації TweenAnimationBuilder
- [x] Painter з тінями _BubblePainter
- [x] Sticky headers
```

---

## ЕТАП 3: ПОКРОКОВЕ ОНОВЛЕННЯ

### Крок 3.1: Створення теми додатку

**Файл: `lib/theme/app_colors.dart`** (створіть новий)

```dart
import 'package:flutter/cupertino.dart';
import 'package:flutter/material.dart';

/// Оновлена палітра кольорів (iOS 15+ стиль)
class AppColors {
  // Базові кольори
  static const black = Color(0xFF000000);
  static const darkGray = Color(0xFF1C1C1E);
  static const mediumGray = Color(0xFF2C2C2E);
  static const gray = Color(0xFF8E8E93);
  static const borderGray = Color(0xFF3A3A3C);
  
  // Акцентні кольори
  static const blue = Color(0xFF0A84FF); // Яскравіший iOS blue
  static const lightBlue = Color(0xFF5DADE2);
  static const white = CupertinoColors.white;
  
  // Кольори для контейнерів
  static const containerColor = Color(0xFF2B2B3D); // Менш фіолетовий
  
  // Кольори для статусів
  static const accentGreen = Color(0xFF34C759);
  static const accentRed = Color(0xFFFF3B30);
  static const accentYellow = Color(0xFFFFCC00);
  static const accentOrange = Color(0xFFFF9500);
}
```

**Файл: `lib/theme/app_text_styles.dart`** (створіть новий)

```dart
import 'package:flutter/material.dart';
import 'app_colors.dart';

class AppTextStyles {
  // Заголовки
  static const heading1 = TextStyle(
    fontSize: 28,
    fontWeight: FontWeight.bold,
    color: AppColors.white,
    letterSpacing: -0.5,
  );

  static const heading2 = TextStyle(
    fontSize: 22,
    fontWeight: FontWeight.w600,
    color: AppColors.white,
    letterSpacing: -0.3,
  );

  static const heading3 = TextStyle(
    fontSize: 18,
    fontWeight: FontWeight.w600,
    color: AppColors.white,
    letterSpacing: -0.2,
  );

  // Основний текст
  static const bodyLarge = TextStyle(
    fontSize: 17,
    fontWeight: FontWeight.w400,
    color: AppColors.white,
    letterSpacing: -0.2,
  );

  static const bodyMedium = TextStyle(
    fontSize: 15,
    fontWeight: FontWeight.w400,
    color: AppColors.white,
    letterSpacing: -0.2,
  );

  static const bodySmall = TextStyle(
    fontSize: 13,
    fontWeight: FontWeight.w400,
    color: AppColors.gray,
    letterSpacing: -0.1,
  );

  // Спеціальні
  static const caption = TextStyle(
    fontSize: 12,
    fontWeight: FontWeight.w400,
    color: AppColors.gray,
    letterSpacing: -0.1,
  );

  static const button = TextStyle(
    fontSize: 17,
    fontWeight: FontWeight.w600,
    color: AppColors.blue,
    letterSpacing: -0.2,
  );
}
```

### Крок 3.2: Оновлення pubspec.yaml

Переконайтеся що у вас є необхідні пакети:

```yaml
dependencies:
  flutter:
    sdk: flutter
  cupertino_icons: ^1.0.8
  sticky_headers: ^0.3.0+2  # Додайте якщо потрібні sticky headers
  
  # Ваші існуючі пакети залишаються без змін
```

Виконайте:
```powershell
flutter pub get
```

### Крок 3.3: Оновлення main.dart

**ВАЖЛИВО**: Зберігайте всю існуючу логіку, оновлюйте тільки тему!

**Було** (приклад):
```dart
class MyApp extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Flutter App',
      theme: ThemeData(
        primarySwatch: Colors.blue,
      ),
      home: HomePage(),
    );
  }
}
```

**Стало**:
```dart
import 'theme/app_colors.dart';

class MyApp extends StatelessWidget {
  @override
  Widget build(BuildContext context) {
    return CupertinoApp(  // Або MaterialApp - залежно від вашого стилю
      title: 'Flutter App',
      theme: CupertinoThemeData(
        brightness: Brightness.dark,
        primaryColor: AppColors.blue,
        scaffoldBackgroundColor: AppColors.black,
        barBackgroundColor: AppColors.darkGray,
        textTheme: CupertinoTextThemeData(
          primaryColor: AppColors.white,
        ),
      ),
      home: HomePage(),  // Ваша існуюча домашня сторінка
    );
  }
}
```

### Крок 3.4: Оновлення екрану активностей

**Знайдіть файл зі списком активностей** (наприклад `activities_screen.dart`)

**Оновіть кольори**:

```dart
// ЗНАЙДІТЬ ці фрагменти і замініть кольори:

// Було:
backgroundColor: Colors.black,

// Стало:
backgroundColor: AppColors.black,

// Було:
color: Colors.blue,

// Стало:
color: AppColors.blue,
```

### Крок 3.5: Додавання анімацій

**Знайдіть віджети списку активностей** та додайте анімації:

```dart
// Додайте SingleTickerProviderStateMixin
class _ActivitiesScreenState extends State<ActivitiesScreen>
    with SingleTickerProviderStateMixin {
  late AnimationController _animationController;

  @override
  void initState() {
    super.initState();
    _animationController = AnimationController(
      duration: const Duration(milliseconds: 300),
      vsync: this,
    );
  }

  @override
  void dispose() {
    _animationController.dispose();
    super.dispose();
  }

  // Обгорніть кожен елемент списку в TweenAnimationBuilder
  Widget _buildActivityItem(ActivityData activity, int index) {
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0.0, end: 1.0),
      duration: Duration(milliseconds: 200 + (index * 20)),
      curve: Curves.easeOutCubic,
      builder: (context, value, child) {
        return Opacity(
          opacity: value,
          child: Transform.translate(
            offset: Offset(0, 10 * (1 - value)),
            child: child,
          ),
        );
      },
      child: YourExistingActivityWidget(activity), // Ваш існуючий віджет
    );
  }
}
```

### Крок 3.6: Оновлення стилів карток/контейнерів

Знайдіть `Container`, `Card`, або інші віджети і додайте тіні:

```dart
// Було:
Container(
  decoration: BoxDecoration(
    color: Colors.grey[800],
    borderRadius: BorderRadius.circular(10),
  ),
  child: ...
)

// Стало:
Container(
  decoration: BoxDecoration(
    color: AppColors.containerColor.withOpacity(0.92),
    borderRadius: BorderRadius.circular(12),
    boxShadow: [
      BoxShadow(
        color: Colors.black.withOpacity(0.25),
        blurRadius: 8,
        offset: const Offset(0, 2),
      ),
    ],
  ),
  child: ...
)
```

### Крок 3.7: Оновлення роздільників дат (якщо є)

```dart
Widget _buildDateSeparator(String date) {
  return Container(
    margin: const EdgeInsets.symmetric(vertical: 12),
    child: Center(
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 5),
        decoration: BoxDecoration(
          color: AppColors.containerColor.withOpacity(0.9),
          borderRadius: BorderRadius.circular(12),
          boxShadow: [
            BoxShadow(
              color: Colors.black.withOpacity(0.2),
              blurRadius: 8,
              offset: const Offset(0, 2),
            ),
          ],
        ),
        child: Text(
          date,
          style: const TextStyle(
            color: AppColors.white,
            fontSize: 13,
            fontWeight: FontWeight.w600,
            letterSpacing: -0.2,
          ),
        ),
      ),
    ),
  );
}
```

---

## ЕТАП 4: ІНТЕГРАЦІЯ PAINTER З ТІНЯМИ

**Якщо у вас є кастомний painter** (наприклад для бульбашок):

**Файл: `lib/widgets/bubble_painter.dart`** (створіть новий)

```dart
import 'package:flutter/material.dart';
import '../theme/app_colors.dart';

class BubblePainter extends CustomPainter {
  final TextSpan textSpan;
  final bool isPositive;  // Для різних кольорів border

  BubblePainter(this.textSpan, {this.isPositive = true});

  @override
  void paint(Canvas canvas, Size size) {
    final textPainter = TextPainter(
      text: textSpan,
      textAlign: TextAlign.center,
      textDirection: TextDirection.ltr,
      maxLines: null,
    )..layout(maxWidth: size.width);

    final paint = Paint()
      ..color = AppColors.containerColor.withOpacity(0.92)
      ..style = PaintingStyle.fill;

    // Тонкий border акцентного кольору
    final borderColor = isPositive ? AppColors.accentGreen : AppColors.accentRed;
    final borderPaint = Paint()
      ..color = borderColor.withOpacity(0.3)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.5;

    final lineMetrics = textPainter.computeLineMetrics();
    if (lineMetrics.isEmpty) return;

    for (final line in lineMetrics) {
      final dx = (textPainter.width - line.width) / 2;

      final rect = RRect.fromRectAndRadius(
        Rect.fromLTWH(
          dx - 8,
          line.baseline - line.ascent - 4,
          line.width + 16,
          line.height + 8,
        ),
        const Radius.circular(14),
      );

      // Малюємо тінь
      final shadowPaint = Paint()
        ..color = Colors.black.withOpacity(0.25)
        ..maskFilter = const MaskFilter.blur(BlurStyle.normal, 4);
      canvas.drawRRect(rect.shift(const Offset(0, 1)), shadowPaint);

      canvas.drawRRect(rect, paint);
      canvas.drawRRect(rect, borderPaint);
    }

    textPainter.paint(canvas, Offset.zero);
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => true;
}
```

**Використання**:

```dart
CustomPaint(
  painter: BubblePainter(
    TextSpan(
      text: 'Ваш текст',
      style: TextStyle(color: AppColors.white),
    ),
    isPositive: activity.isJoined,
  ),
  child: RichText(...),
)
```

---

## ЕТАП 5: ЗБЕРЕЖЕННЯ ФУНКЦІОНАЛУ

### Крок 5.1: Перевірка API інтеграцій

**НЕ ЗМІНЮЙТЕ ЦІ ФАЙЛИ**:
- Всі файли в `lib/services/`
- Всі файли в `lib/api/`
- Всі файли в `lib/models/`
- Всі файли в `lib/repositories/`

**Тільки імпортуйте нові кольори якщо потрібно**:

```dart
// У файлах UI можна додати:
import '../theme/app_colors.dart';

// Але НЕ змінюйте бізнес-логіку!
```

### Крок 5.2: Тестування після кожного кроку

```powershell
# Після кожної зміни:
flutter run

# У терміналі де запущено додаток:
# r - hot reload
# R - hot restart

# Перевірте:
# - Чи працює навігація?
# - Чи відображаються дані з API?
# - Чи всі кнопки працюють?
# - Чи правильні кольори?
```

---

## ЕТАП 6: ДЕТАЛЬНИЙ ЧЕКЛИСТ МІГРАЦІЇ

### UI Компоненти:

- [ ] **Кольорова палітра**
  - [ ] Створено `lib/theme/app_colors.dart`
  - [ ] Замінено всі `Colors.xxx` на `AppColors.xxx`
  - [ ] Оновлено `backgroundColor` у всіх екранах
  - [ ] Оновлено кольори текстів
  - [ ] Оновлено кольори іконок

- [ ] **Типографіка**
  - [ ] Створено `lib/theme/app_text_styles.dart`
  - [ ] Замінено TextStyle на AppTextStyles
  - [ ] Додано `letterSpacing: -0.2`
  - [ ] Оновлено розміри шрифтів

- [ ] **Анімації**
  - [ ] Додано `SingleTickerProviderStateMixin`
  - [ ] Додано `AnimationController`
  - [ ] Обгорнуто елементи списку в `TweenAnimationBuilder`
  - [ ] Додано fade-in + slide-up ефекти

- [ ] **Тіні та глибина**
  - [ ] Додано `boxShadow` до контейнерів
  - [ ] Оновлено `borderRadius` (12-14px)
  - [ ] Додано тіні на роздільники дат
  - [ ] Створено `BubblePainter` з тінями

- [ ] **Навігаційна панель**
  - [ ] Оновлено `CupertinoNavigationBar`
  - [ ] Додано border з `AppColors.borderGray`
  - [ ] Оновлено стилі заголовків
  - [ ] Додано правильні іконки

- [ ] **Нижня панель**
  - [ ] Оновлено фон на `AppColors.darkGray`
  - [ ] Додано тінь зверху
  - [ ] Оновлено кнопки на `CupertinoButton`
  - [ ] Додано `SafeArea`

### Функціональність:

- [ ] **API виклики працюють**
  - [ ] Перевірено завантаження даних
  - [ ] Перевірено обробку помилок
  - [ ] Логи не показують errors

- [ ] **Навігація працює**
  - [ ] Переходи між екранами
  - [ ] Back button
  - [ ] Deep links (якщо є)

- [ ] **Стан додатку**
  - [ ] State management працює
  - [ ] Дані зберігаються
  - [ ] Hot reload працює

---

## ЕТАП 7: КОМПІЛЯЦІЯ ТА ЗАПУСК

### Крок 7.1: Фінальна перевірка

```powershell
cd D:\Telegram_imitator\flutter_app

# Очистка
flutter clean

# Встановлення залежностей
flutter pub get

# Аналіз коду
flutter analyze

# Виправте всі помилки якщо є
```

### Крок 7.2: Запуск на емуляторі

```powershell
# Запустіть Android емулятор через Android Studio
# Device Manager → ▶️

# Перевірка пристроїв
flutter devices

# Запуск
flutter run
```

### Крок 7.3: Тестування всього функціоналу

**Тест-чеклист**:

- [ ] Додаток запускається без crashів
- [ ] Головний екран відображається правильно
- [ ] Дані завантажуються з API
- [ ] Списки прокручуються плавно
- [ ] Анімації працюють
- [ ] Кольори відповідають дизайну
- [ ] Навігація працює
- [ ] Кнопки реагують на натискання
- [ ] Форми працюють (якщо є)
- [ ] Hot reload працює (натисніть `r`)

### Крок 7.4: Збірка release версії (опційно)

```powershell
# APK для Android
flutter build apk --release

# Файл буде тут:
# build/app/outputs/flutter-apk/app-release.apk

# Або App Bundle (для Google Play)
flutter build appbundle --release
```

---

## ЕТАП 8: ФІНАЛЬНА ДОКУМЕНТАЦІЯ

### Створіть CHANGELOG.md:

```markdown
# Changelog - Design Migration

## [2.0.0] - 2024-02-16

### Додано
- Нова кольорова палітра (iOS 15+ стиль)
- Анімації появи елементів
- Тіні на всіх UI компонентах
- Покращена типографіка з letter-spacing

### Змінено
- Оновлено всі кольори з AppColors
- Збільшено розміри шрифтів на 1-2px
- Оновлено border-radius з 10px на 12-14px
- Покращено контрастність тексту

### Збережено
- Вся бізнес-логіка
- API інтеграції
- Навігація та роутинг
- Обробка даних
```

---

## ДОДАТОК: ГОТОВІ СНІПЕТИ

### Сніпет 1: Анімована картка

```dart
class AnimatedActivityCard extends StatelessWidget {
  final Activity activity;
  final int index;

  const AnimatedActivityCard({
    Key? key,
    required this.activity,
    required this.index,
  }) : super(key: key);

  @override
  Widget build(BuildContext context) {
    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0.0, end: 1.0),
      duration: Duration(milliseconds: 200 + (index * 20)),
      curve: Curves.easeOutCubic,
      builder: (context, value, child) {
        return Opacity(
          opacity: value,
          child: Transform.translate(
            offset: Offset(0, 10 * (1 - value)),
            child: child,
          ),
        );
      },
      child: Container(
        margin: EdgeInsets.symmetric(horizontal: 16, vertical: 8),
        padding: EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: AppColors.containerColor.withOpacity(0.92),
          borderRadius: BorderRadius.circular(12),
          boxShadow: [
            BoxShadow(
              color: Colors.black.withOpacity(0.25),
              blurRadius: 8,
              offset: const Offset(0, 2),
            ),
          ],
        ),
        child: Row(
          children: [
            Icon(
              activity.isJoined 
                ? CupertinoIcons.person_add 
                : CupertinoIcons.person_badge_minus,
              color: activity.isJoined 
                ? AppColors.accentGreen 
                : AppColors.accentRed,
            ),
            SizedBox(width: 12),
            Expanded(
              child: Text(
                activity.userName,
                style: AppTextStyles.bodyLarge,
              ),
            ),
            Text(
              activity.time,
              style: AppTextStyles.caption,
            ),
          ],
        ),
      ),
    );
  }
}
```

### Сніпет 2: Покращена Navigation Bar

```dart
CupertinoNavigationBar(
  backgroundColor: AppColors.darkGray.withOpacity(0.95),
  border: const Border(
    bottom: BorderSide(
      color: AppColors.borderGray,
      width: 0.5,
    ),
  ),
  middle: Column(
    mainAxisSize: MainAxisSize.min,
    children: [
      Text(
        'Заголовок',
        style: TextStyle(
          fontSize: 16,
          fontWeight: FontWeight.w600,
          color: AppColors.white,
          letterSpacing: -0.3,
        ),
      ),
      SizedBox(height: 1),
      Text(
        'Підзаголовок',
        style: TextStyle(
          fontSize: 13,
          fontWeight: FontWeight.w400,
          color: AppColors.gray,
          letterSpacing: -0.1,
        ),
      ),
    ],
  ),
  trailing: CupertinoButton(
    padding: EdgeInsets.zero,
    child: Icon(
      CupertinoIcons.search,
      color: AppColors.blue,
      size: 24,
    ),
    onPressed: () {
      // Ваша логіка
    },
  ),
)
```

### Сніпет 3: Sticky Date Header

```dart
import 'package:sticky_headers/sticky_headers.dart';

ListView.builder(
  itemCount: groupedDates.length,
  itemBuilder: (context, index) {
    final date = groupedDates[index];
    final items = groupedActivities[date] ?? [];
    
    return StickyHeader(
      header: Container(
        margin: const EdgeInsets.symmetric(vertical: 12),
        child: Center(
          child: Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 5),
            decoration: BoxDecoration(
              color: AppColors.containerColor.withOpacity(0.9),
              borderRadius: BorderRadius.circular(12),
              boxShadow: [
                BoxShadow(
                  color: Colors.black.withOpacity(0.2),
                  blurRadius: 8,
                  offset: const Offset(0, 2),
                ),
              ],
            ),
            child: Text(
              date,
              style: TextStyle(
                color: AppColors.white,
                fontSize: 13,
                fontWeight: FontWeight.w600,
                letterSpacing: -0.2,
              ),
            ),
          ),
        ),
      ),
      content: Column(
        children: items
            .asMap()
            .entries
            .map((entry) => AnimatedActivityCard(
                  activity: entry.value,
                  index: entry.key,
                ))
            .toList(),
      ),
    );
  },
)
```

---

## ВАЖЛИВІ НАГАДУВАННЯ

### ⚠️ Що НЕ робити:

1. **НЕ** видаляйте існуючі файли без аналізу
2. **НЕ** змінюйте API логіку
3. **НЕ** чіпайте файли моделей даних
4. **НЕ** змінюйте бізнес-логіку
5. **НЕ** забувайте робити backup

### ✅ Що робити:

1. **ЗАВЖДИ** робіть backup перед змінами
2. **ЗАВЖДИ** тестуйте після кожної зміни
3. **ЗАВЖДИ** використовуйте hot reload
4. **ЗАВЖДИ** перевіряйте чи працює API
5. **ЗАВЖДИ** документуйте зміни

---

## КОНТРОЛЬНІ ТОЧКИ

### Checkpoint 1: Після створення теми
```powershell
flutter run
# Перевірте чи компілюється проєкт
```

### Checkpoint 2: Після оновлення кольорів
```powershell
flutter run
# Перевірте чи правильні кольори
# Перевірте чи працює API
```

### Checkpoint 3: Після додавання анімацій
```powershell
flutter run
# Перевірте чи плавні анімації
# Перевірте чи не лагає UI
```

### Checkpoint 4: Після всіх змін
```powershell
flutter clean
flutter pub get
flutter run
# Повне тестування
```

---

## РОЗВ'ЯЗАННЯ ПРОБЛЕМ

### Помилка: "Undefined name 'AppColors'"

**Рішення**:
```dart
import 'package:your_app/theme/app_colors.dart';
```

### Помилка: "The argument type 'X' can't be assigned to parameter type 'Y'"

**Рішення**: Перевірте типи даних, можливо потрібно додати `.withOpacity()` або змінити тип

### Помилка: Hot reload не працює

**Рішення**:
```powershell
# Натисніть 'R' для hot restart
# Або перезапустіть:
flutter run
```

### UI елементи не відображаються

**Рішення**: Перевірте чи:
1. Кольори контрастні (світлий текст на темному фоні)
2. Розміри не 0
3. opacity не 0
4. Елементи не за межами екрану

---

## ЗАВЕРШЕННЯ

Після успішної міграції:

1. ✅ Створіть git commit
2. ✅ Оновіть версію в `pubspec.yaml`
3. ✅ Створіть CHANGELOG.md
4. ✅ Зробіть release build
5. ✅ Задокументуйте зміни

**Готово!** 🎉

Ваш додаток тепер має сучасний iOS-стиль дизайн зі збереженням всього функціоналу!
