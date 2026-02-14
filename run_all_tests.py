#!/usr/bin/env python3
"""
Єдиний файл для запуску всіх тестів проєкту
Використання: python run_all_tests.py [options]

Options:
    --verbose, -v    Детальний вивід
    --failfast, -f   Зупинка на першій помилці
    --module, -m     Запустити тільки конкретний модуль тестів
"""

import unittest
import asyncio
import sys
import io
import os
import argparse
from datetime import datetime

# Force UTF-8 output on Windows terminals to avoid UnicodeEncodeError.
if hasattr(sys.stdout, "buffer"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "buffer"):
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")


class ColoredTextTestResult(unittest.TextTestResult):
    """Кастомний результат з кольоровим виводом"""

    # ANSI кольори
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.test_start_time = None

    def startTest(self, test):
        super().startTest(test)
        self.test_start_time = datetime.now()
        if self.showAll:
            self.stream.write(f"{self.BLUE}▶{self.RESET} ")
            self.stream.flush()

    def addSuccess(self, test):
        super().addSuccess(test)
        if self.showAll:
            elapsed = (datetime.now() - self.test_start_time).total_seconds()
            self.stream.writeln(f" {self.GREEN}✓{self.RESET} ({elapsed:.2f}s)")
        elif self.dots:
            self.stream.write(f'{self.GREEN}.{self.RESET}')
            self.stream.flush()

    def addError(self, test, err):
        super().addError(test, err)
        if self.showAll:
            self.stream.writeln(f" {self.RED}✗ ERROR{self.RESET}")
        elif self.dots:
            self.stream.write(f'{self.RED}E{self.RESET}')
            self.stream.flush()

    def addFailure(self, test, err):
        super().addFailure(test, err)
        if self.showAll:
            self.stream.writeln(f" {self.RED}✗ FAIL{self.RESET}")
        elif self.dots:
            self.stream.write(f'{self.RED}F{self.RESET}')
            self.stream.flush()

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        if self.showAll:
            self.stream.writeln(f" {self.YELLOW}⊘ SKIP{self.RESET}: {reason}")
        elif self.dots:
            self.stream.write(f'{self.YELLOW}s{self.RESET}')
            self.stream.flush()


class ColoredTextTestRunner(unittest.TextTestRunner):
    """Кастомний runner з кольоровим виводом"""
    resultclass = ColoredTextTestResult


def setup_test_environment():
    """Налаштування середовища для тестів"""
    project_root = os.path.dirname(os.path.abspath(__file__))
    python_backend = os.path.join(project_root, 'python_backend')
    tests_dir = os.path.join(project_root, 'tests', 'scripts')

    for path in [python_backend, tests_dir]:
        if os.path.exists(path) and path not in sys.path:
            sys.path.insert(0, path)

    missing_modules = []
    required_modules = ['telethon', 'unittest']

    for module in required_modules:
        try:
            __import__(module)
        except ImportError:
            missing_modules.append(module)

    if missing_modules:
        print(f"❌ Відсутні необхідні модулі: {', '.join(missing_modules)}")
        print(f"   Встановіть їх командою: pip install {' '.join(missing_modules)}")
        return False

    return True


def discover_tests(test_dir='tests', pattern='test_*.py', module_filter=None):
    """Знаходить всі тестові файли"""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    # Якщо вказано конкретний модуль
    if module_filter:
        try:
            module = __import__(module_filter)
            suite.addTests(loader.loadTestsFromModule(module))
            return suite
        except ImportError:
            print(f"❌ Не вдалося завантажити модуль: {module_filter}")
            return None

    # Пошук тестів у поточній директорії (корінь проєкту)
    current_dir = os.path.dirname(os.path.abspath(__file__))
    for filename in os.listdir(current_dir):
        if filename.startswith('test_') and filename.endswith('.py'):
            module_name = filename[:-3]
            try:
                module = __import__(module_name)
                suite.addTests(loader.loadTestsFromModule(module))
            except Exception as e:
                print(f"⚠️  Не вдалося завантажити {filename}: {e}")

    # Пошук у tests/scripts (якщо існує)
    scripts_dir = os.path.join(current_dir, test_dir, 'scripts')
    if os.path.exists(scripts_dir):
        init_file = os.path.join(scripts_dir, '__init__.py')
        if not os.path.exists(init_file):
            try:
                with open(init_file, 'w') as f:
                    f.write('# Test package\n')
            except:
                pass

        for filename in os.listdir(scripts_dir):
            if filename.startswith('test_') and filename.endswith('.py'):
                filepath = os.path.join(scripts_dir, filename)
                try:
                    import importlib.util
                    spec = importlib.util.spec_from_file_location(filename[:-3], filepath)
                    if spec and spec.loader:
                        module = importlib.util.module_from_spec(spec)
                        sys.modules[filename[:-3]] = module
                        spec.loader.exec_module(module)
                        suite.addTests(loader.loadTestsFromModule(module))
                except Exception as e:
                    print(f"⚠️  Не вдалося завантажити {filename}: {e}")

    # Пошук у tests/ (на рівень вище scripts)
    tests_main_dir = os.path.join(current_dir, test_dir)
    if os.path.exists(tests_main_dir):
        for filename in os.listdir(tests_main_dir):
            if filename.startswith('test_') and filename.endswith('.py'):
                filepath = os.path.join(tests_main_dir, filename)
                try:
                    import importlib.util
                    spec = importlib.util.spec_from_file_location(filename[:-3], filepath)
                    if spec and spec.loader:
                        module = importlib.util.module_from_spec(spec)
                        sys.modules[filename[:-3]] = module
                        spec.loader.exec_module(module)
                        suite.addTests(loader.loadTestsFromModule(module))
                except Exception as e:
                    print(f"⚠️  Не вдалося завантажити {filename}: {e}")

    return suite


def patch_async_tests():
    """Patch for async tests in unittest."""
    original_run = unittest.TestCase.run

    def patched_run(self, result=None):
        test_method = getattr(self, self._testMethodName)
        if asyncio.iscoroutinefunction(test_method):
            if result is None:
                result = self.defaultTestResult()

            result.startTest(self)
            try:
                self.setUp()
                asyncio.run(test_method())
            except unittest.SkipTest as e:
                result.addSkip(self, str(e))
            except self.failureException as e:
                result.addFailure(self, (type(e), e, e.__traceback__))
            except Exception as e:
                result.addError(self, (type(e), e, e.__traceback__))
            else:
                result.addSuccess(self)
            finally:
                try:
                    self.tearDown()
                except Exception as e:
                    result.addError(self, (type(e), e, e.__traceback__))
                result.stopTest(self)
            return result
        return original_run(self, result)

    unittest.TestCase.run = patched_run


def print_header():
    """Виводить заголовок тестів"""
    print("\n" + "=" * 80)
    print("🚀 ЗАПУСК АВТОМАТИЧНИХ ТЕСТІВ TELEGRAM-МОДУЛІВ")
    print("=" * 80)
    print(f"📅 Час запуску: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"🐍 Python версія: {sys.version.split()[0]}")
    print("=" * 80 + "\n")


def print_summary(result, elapsed_time):
    """Виводить підсумок тестування"""
    total = result.testsRun
    failures = len(result.failures)
    errors = len(result.errors)
    skipped = len(result.skipped)
    success = total - failures - errors - skipped

    print("\n" + "=" * 80)
    print("📊 ПІДСУМОК ТЕСТУВАННЯ")
    print("=" * 80)
    print(f"⏱️  Час виконання: {elapsed_time:.2f}s")
    print(f"📝 Всього тестів: {total}")
    print(f"✅ Успішно: {success}")

    if failures > 0:
        print(f"❌ Провалено: {failures}")
    if errors > 0:
        print(f"🔥 Помилок: {errors}")
    if skipped > 0:
        print(f"⊘ Пропущено: {skipped}")

    print("=" * 80)

    if result.wasSuccessful():
        print("🎉 ВСІ ТЕСТИ ПРОЙДЕНО УСПІШНО!")
    else:
        print("💥 ЗНАЙДЕНО ПОМИЛКИ В ТЕСТАХ")

        if failures:
            print("\n📋 ДЕТАЛІ ПРОВАЛЕНИХ ТЕСТІВ:")
            for test, traceback in result.failures:
                print(f"\n  ❌ {test}")
                print(f"     {traceback}")

        if errors:
            print("\n📋 ДЕТАЛІ ПОМИЛОК:")
            for test, traceback in result.errors:
                print(f"\n  🔥 {test}")
                print(f"     {traceback}")

    print("=" * 80 + "\n")


def parse_arguments():
    """Парсинг аргументів командного рядка"""
    parser = argparse.ArgumentParser(
        description='Запуск автоматичних тестів для Telegram модулів',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Приклади використання:
  python run_all_tests.py                    # Запустити всі тести
  python run_all_tests.py -v                 # Детальний вивід
  python run_all_tests.py -f                 # Зупинка на першій помилці
  python run_all_tests.py -m test_admin_log  # Запустити конкретний модуль
        """
    )

    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Детальний вивід тестів'
    )

    parser.add_argument(
        '-f', '--failfast',
        action='store_true',
        help='Зупинка на першій помилці'
    )

    parser.add_argument(
        '-m', '--module',
        type=str,
        help='Запустити тільки конкретний модуль тестів'
    )

    parser.add_argument(
        '-p', '--pattern',
        type=str,
        default='test_*.py',
        help='Шаблон для пошуку тестових файлів (за замовчуванням: test_*.py)'
    )

    parser.add_argument(
        '--no-color',
        action='store_true',
        help='Вимкнути кольоровий вивід'
    )

    return parser.parse_args()


def main():
    """Головна функція запуску тестів"""
    args = parse_arguments()

    if not setup_test_environment():
        return 1

    patch_async_tests()
    print_header()

    print("🔍 Пошук тестів...")
    suite = discover_tests(
        test_dir='tests',
        pattern=args.pattern,
        module_filter=args.module
    )

    if suite is None:
        return 1

    test_count = suite.countTestCases()
    if test_count == 0:
        print("⚠️  Тестів не знайдено!")
        return 1

    print(f"✓ Знайдено {test_count} тестів\n")

    verbosity = 2 if args.verbose else 1

    if args.no_color:
        runner = unittest.TextTestRunner(
            verbosity=verbosity,
            failfast=args.failfast
        )
    else:
        runner = ColoredTextTestRunner(
            verbosity=verbosity,
            failfast=args.failfast
        )

    print("🏃 Запуск тестів...\n")
    start_time = datetime.now()

    try:
        result = runner.run(suite)
    except KeyboardInterrupt:
        print("\n\n⚠️  Тестування перервано користувачем")
        return 2

    elapsed_time = (datetime.now() - start_time).total_seconds()
    print_summary(result, elapsed_time)

    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    sys.exit(main())
