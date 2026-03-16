# ──────────────────────────────────────────────
#  telegram_imitator — Flutter iOS Makefile
# ──────────────────────────────────────────────
FLUTTER_VERSION := 3.10.6
FLUTTER_DIR     := $(HOME)/flutter
FLUTTER         := $(FLUTTER_DIR)/bin/flutter
XCODE_PATH      := /Applications/Xcode.app/Contents/Developer
PUBSPEC         := flutter_app/pubspec.yaml
APP_DIR         := flutter_app

# ── Кольори ──
RED    := \033[0;31m
GREEN  := \033[0;32m
YELLOW := \033[1;33m
CYAN   := \033[0;36m
RESET  := \033[0m

# ══════════════════════════════════════════════
#  ГОЛОВНІ КОМАНДИ
# ══════════════════════════════════════════════

.PHONY: help
help:
	@echo ""
	@echo "$(CYAN)telegram_imitator — доступні команди:$(RESET)"
	@echo ""
	@echo "  $(GREEN)make setup$(RESET)      — повне налаштування на новому Mac"
	@echo "  $(GREEN)make run$(RESET)        — запустити симулятор + Flutter"
	@echo "  $(GREEN)make fix$(RESET)        — виправити проблеми сумісності Flutter 3.10"
	@echo "  $(GREEN)make check$(RESET)      — перевірити типові проблеми"
	@echo "  $(GREEN)make pull-run$(RESET)   — git pull + запуск"
	@echo "  $(GREEN)make device$(RESET)     — показати підключені пристрої"
	@echo "  $(GREEN)make sim-list$(RESET)   — показати доступні симулятори"
	@echo ""

# ══════════════════════════════════════════════
#  SETUP — повне налаштування на новому Mac
# ══════════════════════════════════════════════

.PHONY: setup
setup: _check-xcode _setup-flutter _setup-path _setup-pods _download-runtime
	@echo "$(GREEN)✅ Налаштування завершено! Запускай: make run$(RESET)"

_check-xcode:
	@echo "$(CYAN)▶ Перевірка Xcode...$(RESET)"
	@if [ ! -d "$(XCODE_PATH)" ]; then \
		echo "$(RED)✗ Xcode не знайдено в /Applications/Xcode.app$(RESET)"; \
		echo "  Завантаж Xcode з: https://developer.apple.com/download/more"; \
		echo "  Потрібна версія: Xcode 14.x (для macOS 12)"; \
		exit 1; \
	fi
	@sudo xcode-select --switch $(XCODE_PATH) 2>/dev/null || true
	@echo "$(GREEN)✓ Xcode знайдено$(RESET)"

_setup-flutter:
	@echo "$(CYAN)▶ Перевірка Flutter...$(RESET)"
	@if [ ! -f "$(FLUTTER)" ]; then \
		echo "$(YELLOW)⚠ Flutter не знайдено, завантажую $(FLUTTER_VERSION)...$(RESET)"; \
		cd $(HOME) && curl -O https://storage.googleapis.com/flutter_infra_release/releases/stable/macos/flutter_macos_$(FLUTTER_VERSION)-stable.zip; \
		unzip -q $(HOME)/flutter_macos_$(FLUTTER_VERSION)-stable.zip -d $(HOME)/; \
		rm $(HOME)/flutter_macos_$(FLUTTER_VERSION)-stable.zip; \
		echo "$(GREEN)✓ Flutter встановлено$(RESET)"; \
	else \
		echo "$(GREEN)✓ Flutter вже встановлено$(RESET)"; \
	fi

_setup-path:
	@echo "$(CYAN)▶ Перевірка PATH...$(RESET)"
	@if ! grep -q "flutter/bin" $(HOME)/.zshrc 2>/dev/null; then \
		echo 'export PATH="$(HOME)/flutter/bin:$$PATH"' >> $(HOME)/.zshrc; \
		echo "$(GREEN)✓ Flutter додано в PATH (~/.zshrc)$(RESET)"; \
	else \
		echo "$(GREEN)✓ Flutter вже є в PATH$(RESET)"; \
	fi
	@export PATH="$(FLUTTER_DIR)/bin:$$PATH"

_setup-pods:
	@echo "$(CYAN)▶ Перевірка CocoaPods...$(RESET)"
	@if ! command -v pod &>/dev/null; then \
		echo "$(YELLOW)⚠ CocoaPods не знайдено, встановлюю...$(RESET)"; \
		sudo gem install cocoapods; \
		echo "$(GREEN)✓ CocoaPods встановлено$(RESET)"; \
	else \
		echo "$(GREEN)✓ CocoaPods вже встановлено$(RESET)"; \
	fi
	@echo "$(CYAN)▶ flutter pub get...$(RESET)"
	@cd $(APP_DIR) && $(FLUTTER) pub get
	@echo "$(CYAN)▶ pod install...$(RESET)"
	@cd $(APP_DIR)/ios && pod install --repo-update

_download-runtime:
	@echo "$(CYAN)▶ Завантаження iOS Simulator Runtime...$(RESET)"
	@$(XCODE_PATH)/usr/bin/xcodebuild -downloadPlatform iOS 2>/dev/null && \
		echo "$(GREEN)✓ iOS Runtime готовий$(RESET)" || \
		echo "$(YELLOW)⚠ Runtime вже завантажено або потрібен вручну через Xcode → Settings → Platforms$(RESET)"

# ══════════════════════════════════════════════
#  FIX — виправлення сумісності Flutter 3.10
# ══════════════════════════════════════════════

.PHONY: fix
fix: _fix-minimumSize _fix-withValues _fix-await-overlay
	@echo "$(GREEN)✅ Всі фікси застосовано$(RESET)"

_fix-minimumSize:
	@echo "$(CYAN)▶ Видалення minimumSize (не підтримується в Flutter 3.10)...$(RESET)"
	@COUNT=$$(grep -rl "minimumSize:" $(APP_DIR)/lib/ 2>/dev/null | wc -l | tr -d ' '); \
	if [ "$$COUNT" -gt "0" ]; then \
		grep -rl "minimumSize:" $(APP_DIR)/lib/ | xargs sed -i '' '/minimumSize:/d'; \
		echo "$(GREEN)✓ Виправлено в $$COUNT файлах$(RESET)"; \
	else \
		echo "$(GREEN)✓ minimumSize не знайдено$(RESET)"; \
	fi

_fix-withValues:
	@echo "$(CYAN)▶ Заміна .withValues(alpha:) → .withOpacity() (Flutter 3.10)...$(RESET)"
	@COUNT=$$(grep -rl "withValues" $(APP_DIR)/lib/ 2>/dev/null | wc -l | tr -d ' '); \
	if [ "$$COUNT" -gt "0" ]; then \
		grep -rl "withValues" $(APP_DIR)/lib/ | xargs sed -i '' 's/\.withValues(alpha: /\.withOpacity(/g'; \
		echo "$(GREEN)✓ Виправлено в $$COUNT файлах$(RESET)"; \
	else \
		echo "$(GREEN)✓ withValues не знайдено$(RESET)"; \
	fi

_fix-await-overlay:
	@echo "$(CYAN)▶ Видалення await з setSystemUIOverlayStyle...$(RESET)"
	@COUNT=$$(grep -rl "await SystemChrome.setSystemUIOverlayStyle" $(APP_DIR)/lib/ 2>/dev/null | wc -l | tr -d ' '); \
	if [ "$$COUNT" -gt "0" ]; then \
		grep -rl "await SystemChrome.setSystemUIOverlayStyle" $(APP_DIR)/lib/ | xargs sed -i '' 's/await SystemChrome.setSystemUIOverlayStyle/SystemChrome.setSystemUIOverlayStyle/g'; \
		echo "$(GREEN)✓ Виправлено в $$COUNT файлах$(RESET)"; \
	else \
		echo "$(GREEN)✓ Проблем не знайдено$(RESET)"; \
	fi

# ══════════════════════════════════════════════
#  CHECK — перевірка типових проблем
# ══════════════════════════════════════════════

.PHONY: check
check:
	@echo "$(CYAN)▶ Перевірка типових проблем...$(RESET)"
	@echo ""

	@# Flutter
	@if ! command -v flutter &>/dev/null && [ ! -f "$(FLUTTER)" ]; then \
		echo "$(RED)✗ Flutter не знайдено$(RESET) → запусти: make setup"; \
	else \
		VER=$$($(FLUTTER) --version 2>/dev/null | head -1); \
		echo "$(GREEN)✓ Flutter: $$VER$(RESET)"; \
	fi

	@# Xcode
	@if [ ! -d "$(XCODE_PATH)" ]; then \
		echo "$(RED)✗ Xcode не знайдено$(RESET) → встанови Xcode 14.x з developer.apple.com"; \
	else \
		XVER=$$($(XCODE_PATH)/usr/bin/xcodebuild -version 2>/dev/null | head -1); \
		echo "$(GREEN)✓ Xcode: $$XVER$(RESET)"; \
	fi

	@# simctl
	@if ! xcrun simctl list &>/dev/null; then \
		echo "$(RED)✗ simctl недоступний$(RESET) → запусти: sudo xcode-select --switch $(XCODE_PATH)"; \
	else \
		echo "$(GREEN)✓ simctl працює$(RESET)"; \
	fi

	@# CocoaPods
	@if ! command -v pod &>/dev/null; then \
		echo "$(RED)✗ CocoaPods не знайдено$(RESET) → запусти: sudo gem install cocoapods"; \
	else \
		echo "$(GREEN)✓ CocoaPods: $$(pod --version)$(RESET)"; \
	fi

	@# pubspec
	@if [ ! -f "$(PUBSPEC)" ]; then \
		echo "$(RED)✗ pubspec.yaml не знайдено$(RESET) → ти в правильній папці?"; \
	else \
		echo "$(GREEN)✓ pubspec.yaml знайдено$(RESET)"; \
	fi

	@# minimumSize
	@COUNT=$$(grep -rl "minimumSize:" $(APP_DIR)/lib/ 2>/dev/null | wc -l | tr -d ' '); \
	if [ "$$COUNT" -gt "0" ]; then \
		echo "$(YELLOW)⚠ minimumSize знайдено в $$COUNT файлах$(RESET) → запусти: make fix"; \
	fi

	@# withValues
	@COUNT=$$(grep -rl "withValues" $(APP_DIR)/lib/ 2>/dev/null | wc -l | tr -d ' '); \
	if [ "$$COUNT" -gt "0" ]; then \
		echo "$(YELLOW)⚠ withValues знайдено в $$COUNT файлах$(RESET) → запусти: make fix"; \
	fi

	@# await overlay
	@COUNT=$$(grep -rl "await SystemChrome.setSystemUIOverlayStyle" $(APP_DIR)/lib/ 2>/dev/null | wc -l | tr -d ' '); \
	if [ "$$COUNT" -gt "0" ]; then \
		echo "$(YELLOW)⚠ await setSystemUIOverlayStyle знайдено$(RESET) → запусти: make fix"; \
	fi

	@echo ""
	@echo "$(CYAN)▶ Доступні симулятори:$(RESET)"
	@xcrun simctl list devices available 2>/dev/null | grep -E "Booted|iPhone" | head -10 || \
		echo "$(RED)✗ Симулятори недоступні$(RESET)"

# ══════════════════════════════════════════════
#  RUN — запуск
# ══════════════════════════════════════════════

.PHONY: run
run: _find-device _open-simulator
	@cd $(APP_DIR) && $(FLUTTER) run \
		-d $$(cat /tmp/.flutter_device_id) \
		--dart-define=API_BASE_URL=$$(cat /tmp/.flutter_api_url)

.PHONY: pull-run
pull-run:
	@git pull
	@$(MAKE) fix
	@$(MAKE) run

_open-simulator:
	@echo "$(CYAN)▶ Запуск симулятора...$(RESET)"
	@open -a Simulator
	@sleep 4

_find-device:
	@echo "$(CYAN)▶ Пошук активного симулятора...$(RESET)"
	@DEVICE_ID=$$(xcrun simctl list devices 2>/dev/null | grep "Booted" | grep -oE '[A-F0-9-]{36}' | head -1); \
	if [ -z "$$DEVICE_ID" ]; then \
		echo "$(YELLOW)⚠ Немає запущеного симулятора, беру iPhone 14 Pro Max...$(RESET)"; \
		DEVICE_ID=$$(xcrun simctl list devices available 2>/dev/null | grep "iPhone 14 Pro Max" | grep -oE '[A-F0-9-]{36}' | head -1); \
	fi; \
	if [ -z "$$DEVICE_ID" ]; then \
		echo "$(RED)✗ Жодного симулятора не знайдено$(RESET) → запусти: make sim-list"; \
		exit 1; \
	fi; \
	echo "$(GREEN)✓ Пристрій: $$DEVICE_ID$(RESET)"; \
	echo "$$DEVICE_ID" > /tmp/.flutter_device_id
	@# Пошук API URL
	@API_URL=$$(cat $(APP_DIR)/.env 2>/dev/null | grep API_BASE_URL | cut -d= -f2); \
	if [ -z "$$API_URL" ]; then \
		API_URL="http://192.168.2.108:8000/api"; \
		echo "$(YELLOW)⚠ .env не знайдено, використовую дефолтний URL: $$API_URL$(RESET)"; \
	fi; \
	echo "$$API_URL" > /tmp/.flutter_api_url

.PHONY: device
device:
	@cd $(APP_DIR) && $(FLUTTER) devices

.PHONY: sim-list
sim-list:
	@xcrun simctl list devices available
