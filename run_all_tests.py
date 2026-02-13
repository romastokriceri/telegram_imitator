#!/usr/bin/env python3
"""
Р„РґРёРЅРёР№ С„Р°Р№Р» РґР»СЏ Р·Р°РїСѓСЃРєСѓ РІСЃС–С… С‚РµСЃС‚С–РІ РїСЂРѕРµРєС‚Сѓ
Р’РёРєРѕСЂРёСЃС‚Р°РЅРЅСЏ: python run_all_tests.py [options]

Options:
    --verbose, -v    Р”РµС‚Р°Р»СЊРЅРёР№ РІРёРІС–Рґ
    --failfast, -f   Р—СѓРїРёРЅРєР° РЅР° РїРµСЂС€С–Р№ РїРѕРјРёР»С†С–
    --module, -m     Р—Р°РїСѓСЃС‚РёС‚Рё С‚С–Р»СЊРєРё РєРѕРЅРєСЂРµС‚РЅРёР№ РјРѕРґСѓР»СЊ С‚РµСЃС‚С–РІ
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
    """РљР°СЃС‚РѕРјРЅРёР№ СЂРµР·СѓР»СЊС‚Р°С‚ Р· РєРѕР»СЊРѕСЂРѕРІРёРј РІРёРІРѕРґРѕРј"""
    
    # ANSI РєРѕР»СЊРѕСЂРё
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
            self.stream.write(f"{self.BLUE}в–¶{self.RESET} ")
            self.stream.flush()
    
    def addSuccess(self, test):
        super().addSuccess(test)
        if self.showAll:
            elapsed = (datetime.now() - self.test_start_time).total_seconds()
            self.stream.writeln(f" {self.GREEN}вњ“{self.RESET} ({elapsed:.2f}s)")
        elif self.dots:
            self.stream.write(f'{self.GREEN}.{self.RESET}')
            self.stream.flush()
    
    def addError(self, test, err):
        super().addError(test, err)
        if self.showAll:
            self.stream.writeln(f" {self.RED}вњ— ERROR{self.RESET}")
        elif self.dots:
            self.stream.write(f'{self.RED}E{self.RESET}')
            self.stream.flush()
    
    def addFailure(self, test, err):
        super().addFailure(test, err)
        if self.showAll:
            self.stream.writeln(f" {self.RED}вњ— FAIL{self.RESET}")
        elif self.dots:
            self.stream.write(f'{self.RED}F{self.RESET}')
            self.stream.flush()
    
    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        if self.showAll:
            self.stream.writeln(f" {self.YELLOW}вЉ SKIP{self.RESET}: {reason}")
        elif self.dots:
            self.stream.write(f'{self.YELLOW}s{self.RESET}')
            self.stream.flush()


class ColoredTextTestRunner(unittest.TextTestRunner):
    """РљР°СЃС‚РѕРјРЅРёР№ runner Р· РєРѕР»СЊРѕСЂРѕРІРёРј РІРёРІРѕРґРѕРј"""
    resultclass = ColoredTextTestResult


def setup_test_environment():
    """РќР°Р»Р°С€С‚СѓРІР°РЅРЅСЏ СЃРµСЂРµРґРѕРІРёС‰Р° РґР»СЏ С‚РµСЃС‚С–РІ"""
    # Р”РѕРґР°С”РјРѕ С€Р»СЏС…Рё РґРѕ РјРѕРґСѓР»С–РІ
    project_root = os.path.dirname(os.path.abspath(__file__))
    python_backend = os.path.join(project_root, 'python_backend')
    tests_dir = os.path.join(project_root, 'tests', 'scripts')
    
    for path in [python_backend, tests_dir]:
        if os.path.exists(path) and path not in sys.path:
            sys.path.insert(0, path)
    
    # РџРµСЂРµРІС–СЂРєР° РЅР°СЏРІРЅРѕСЃС‚С– РЅРµРѕР±С…С–РґРЅРёС… РјРѕРґСѓР»С–РІ
    missing_modules = []
    required_modules = ['telethon', 'unittest']
    
    for module in required_modules:
        try:
            __import__(module)
        except ImportError:
            missing_modules.append(module)
    
    if missing_modules:
        print(f"вќЊ Р’С–РґСЃСѓС‚РЅС– РЅРµРѕР±С…С–РґРЅС– РјРѕРґСѓР»С–: {', '.join(missing_modules)}")
        print(f"   Р’СЃС‚Р°РЅРѕРІС–С‚СЊ С—С… РєРѕРјР°РЅРґРѕСЋ: pip install {' '.join(missing_modules)}")
        return False
    
    return True


def discover_tests(test_dir='tests', pattern='test_*.py', module_filter=None):
    """Р—РЅР°С…РѕРґРёС‚СЊ РІСЃС– С‚РµСЃС‚РѕРІС– С„Р°Р№Р»Рё"""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # РЇРєС‰Рѕ РІРєР°Р·Р°РЅРѕ РєРѕРЅРєСЂРµС‚РЅРёР№ РјРѕРґСѓР»СЊ
    if module_filter:
        try:
            # РЎРїСЂРѕР±СѓС”РјРѕ Р·Р°РІР°РЅС‚Р°Р¶РёС‚Рё СЏРє РјРѕРґСѓР»СЊ
            module = __import__(module_filter)
            suite.addTests(loader.loadTestsFromModule(module))
            return suite
        except ImportError:
            print(f"вќЊ РќРµ РІРґР°Р»РѕСЃСЊ Р·Р°РІР°РЅС‚Р°Р¶РёС‚Рё РјРѕРґСѓР»СЊ: {module_filter}")
            return None
    
    # РџРѕС€СѓРє С‚РµСЃС‚С–РІ Сѓ РїРѕС‚РѕС‡РЅС–Р№ РґРёСЂРµРєС‚РѕСЂС–С— (РєРѕСЂС–РЅСЊ РїСЂРѕС”РєС‚Сѓ)
    current_dir = os.path.dirname(os.path.abspath(__file__))
    for filename in os.listdir(current_dir):
        if filename.startswith('test_') and filename.endswith('.py'):
            module_name = filename[:-3]
            try:
                module = __import__(module_name)
                suite.addTests(loader.loadTestsFromModule(module))
            except Exception as e:
                print(f"вљ пёЏ  РќРµ РІРґР°Р»РѕСЃСЊ Р·Р°РІР°РЅС‚Р°Р¶РёС‚Рё {filename}: {e}")
    
    # РџРѕС€СѓРє РІ tests/scripts (СЏРєС‰Рѕ С–СЃРЅСѓС”)
    scripts_dir = os.path.join(current_dir, test_dir, 'scripts')
    if os.path.exists(scripts_dir):
        # Р”РѕРґР°С”РјРѕ __init__.py СЏРєС‰Рѕ Р№РѕРіРѕ РЅРµРјР°С”
        init_file = os.path.join(scripts_dir, '__init__.py')
        if not os.path.exists(init_file):
            try:
                with open(init_file, 'w') as f:
                    f.write('# Test package\n')
            except:
                pass
        
        # РЁСѓРєР°С”РјРѕ С‚РµСЃС‚РѕРІС– С„Р°Р№Р»Рё РІСЂСѓС‡РЅСѓ
        for filename in os.listdir(scripts_dir):
            if filename.startswith('test_') and filename.endswith('.py'):
                filepath = os.path.join(scripts_dir, filename)
                try:
                    # Р—Р°РІР°РЅС‚Р°Р¶СѓС”РјРѕ РјРѕРґСѓР»СЊ С‡РµСЂРµР· spec
                    import importlib.util
                    spec = importlib.util.spec_from_file_location(filename[:-3], filepath)
                    if spec and spec.loader:
                        module = importlib.util.module_from_spec(spec)
                        sys.modules[filename[:-3]] = module
                        spec.loader.exec_module(module)
                        suite.addTests(loader.loadTestsFromModule(module))
                except Exception as e:
                    print(f"вљ пёЏ  РќРµ РІРґР°Р»РѕСЃСЊ Р·Р°РІР°РЅС‚Р°Р¶РёС‚Рё {filename}: {e}")
    
    # РџРѕС€СѓРє РІ tests/ (РЅР° СЂС–РІРµРЅСЊ РІРёС‰Рµ scripts)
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
                    print(f"вљ пёЏ  РќРµ РІРґР°Р»РѕСЃСЊ Р·Р°РІР°РЅС‚Р°Р¶РёС‚Рё {filename}: {e}")
    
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
    """Р’РёРІРѕРґРёС‚СЊ Р·Р°РіРѕР»РѕРІРѕРє С‚РµСЃС‚С–РІ"""
    print("\n" + "="*80)
    print(" рџљЂ Р—РђРџРЈРЎРљ РђР’РўРћРњРђРўРР§РќРРҐ РўР•РЎРўР†Р’ TELEGRAM-РњРћР”РЈР›Р†Р’")
    print("="*80)
    print(f" рџ“… Р§Р°СЃ Р·Р°РїСѓСЃРєСѓ: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f" рџђЌ Python РІРµСЂСЃС–СЏ: {sys.version.split()[0]}")
    print("="*80 + "\n")


def print_summary(result, elapsed_time):
    """Р’РёРІРѕРґРёС‚СЊ РїС–РґСЃСѓРјРѕРє С‚РµСЃС‚СѓРІР°РЅРЅСЏ"""
    total = result.testsRun
    failures = len(result.failures)
    errors = len(result.errors)
    skipped = len(result.skipped)
    success = total - failures - errors - skipped
    
    print("\n" + "="*80)
    print(" рџ“Љ РџР†Р”РЎРЈРњРћРљ РўР•РЎРўРЈР’РђРќРќРЇ")
    print("="*80)
    print(f" вЏ±пёЏ  Р§Р°СЃ РІРёРєРѕРЅР°РЅРЅСЏ: {elapsed_time:.2f}s")
    print(f" рџ“ќ Р’СЃСЊРѕРіРѕ С‚РµСЃС‚С–РІ: {total}")
    print(f" вњ… РЈСЃРїС–С€РЅРѕ: {success}")
    
    if failures > 0:
        print(f" вќЊ РџСЂРѕРІР°Р»РµРЅРѕ: {failures}")
    if errors > 0:
        print(f" рџ”Ґ РџРѕРјРёР»РѕРє: {errors}")
    if skipped > 0:
        print(f" вЉ  РџСЂРѕРїСѓС‰РµРЅРѕ: {skipped}")
    
    print("="*80)
    
    if result.wasSuccessful():
        print(" рџЋ‰ Р’РЎР† РўР•РЎРўР РџР РћР™Р”Р•РќРћ РЈРЎРџР†РЁРќРћ!")
    else:
        print(" рџ’Ґ Р—РќРђР™Р”Р•РќРћ РџРћРњРР›РљР Р’ РўР•РЎРўРђРҐ")
        
        # Р’РёРІРѕРґРёРјРѕ РґРµС‚Р°Р»С– РїРѕРјРёР»РѕРє
        if failures:
            print("\nрџ“‹ Р”Р•РўРђР›Р† РџР РћР’РђР›Р•РќРРҐ РўР•РЎРўР†Р’:")
            for test, traceback in result.failures:
                print(f"\n  вќЊ {test}")
                print(f"     {traceback}")
        
        if errors:
            print("\nрџ“‹ Р”Р•РўРђР›Р† РџРћРњРР›РћРљ:")
            for test, traceback in result.errors:
                print(f"\n  рџ”Ґ {test}")
                print(f"     {traceback}")
    
    print("="*80 + "\n")


def parse_arguments():
    """РџР°СЂСЃРёРЅРі Р°СЂРіСѓРјРµРЅС‚С–РІ РєРѕРјР°РЅРґРЅРѕРіРѕ СЂСЏРґРєР°"""
    parser = argparse.ArgumentParser(
        description='Р—Р°РїСѓСЃРє Р°РІС‚РѕРјР°С‚РёС‡РЅРёС… С‚РµСЃС‚С–РІ РґР»СЏ Telegram РјРѕРґСѓР»С–РІ',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
РџСЂРёРєР»Р°РґРё РІРёРєРѕСЂРёСЃС‚Р°РЅРЅСЏ:
  python run_all_tests.py                    # Р—Р°РїСѓСЃС‚РёС‚Рё РІСЃС– С‚РµСЃС‚Рё
  python run_all_tests.py -v                 # Р”РµС‚Р°Р»СЊРЅРёР№ РІРёРІС–Рґ
  python run_all_tests.py -f                 # Р—СѓРїРёРЅРєР° РЅР° РїРµСЂС€С–Р№ РїРѕРјРёР»С†С–
  python run_all_tests.py -m test_admin_log  # Р—Р°РїСѓСЃС‚РёС‚Рё РєРѕРЅРєСЂРµС‚РЅРёР№ РјРѕРґСѓР»СЊ
        """
    )
    
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Р”РµС‚Р°Р»СЊРЅРёР№ РІРёРІС–Рґ С‚РµСЃС‚С–РІ'
    )
    
    parser.add_argument(
        '-f', '--failfast',
        action='store_true',
        help='Р—СѓРїРёРЅРєР° РЅР° РїРµСЂС€С–Р№ РїРѕРјРёР»С†С–'
    )
    
    parser.add_argument(
        '-m', '--module',
        type=str,
        help='Р—Р°РїСѓСЃС‚РёС‚Рё С‚С–Р»СЊРєРё РєРѕРЅРєСЂРµС‚РЅРёР№ РјРѕРґСѓР»СЊ С‚РµСЃС‚С–РІ'
    )
    
    parser.add_argument(
        '-p', '--pattern',
        type=str,
        default='test_*.py',
        help='РЁР°Р±Р»РѕРЅ РґР»СЏ РїРѕС€СѓРєСѓ С‚РµСЃС‚РѕРІРёС… С„Р°Р№Р»С–РІ (Р·Р° Р·Р°РјРѕРІС‡СѓРІР°РЅРЅСЏРј: test_*.py)'
    )
    
    parser.add_argument(
        '--no-color',
        action='store_true',
        help='Р’РёРјРєРЅСѓС‚Рё РєРѕР»СЊРѕСЂРѕРІРёР№ РІРёРІС–Рґ'
    )
    
    return parser.parse_args()


def main():
    """Р“РѕР»РѕРІРЅР° С„СѓРЅРєС†С–СЏ Р·Р°РїСѓСЃРєСѓ С‚РµСЃС‚С–РІ"""
    args = parse_arguments()
    
    # РќР°Р»Р°С€С‚СѓРІР°РЅРЅСЏ СЃРµСЂРµРґРѕРІРёС‰Р°
    if not setup_test_environment():
        return 1
    
    # РџР°С‚С‡ РґР»СЏ async С‚РµСЃС‚С–РІ
    patch_async_tests()
    
    # Р’РёРІРѕРґРёРјРѕ Р·Р°РіРѕР»РѕРІРѕРє
    print_header()
    
    # Р—РЅР°С…РѕРґРёРјРѕ С‚РµСЃС‚Рё
    print("рџ”Ќ РџРѕС€СѓРє С‚РµСЃС‚С–РІ...")
    suite = discover_tests(
        test_dir='tests',
        pattern=args.pattern,
        module_filter=args.module
    )
    
    if suite is None:
        return 1
    
    test_count = suite.countTestCases()
    if test_count == 0:
        print("вљ пёЏ  РўРµСЃС‚С–РІ РЅРµ Р·РЅР°Р№РґРµРЅРѕ!")
        return 1
    
    print(f"вњ“ Р—РЅР°Р№РґРµРЅРѕ {test_count} С‚РµСЃС‚С–РІ\n")
    
    # РќР°Р»Р°С€С‚СѓРІР°РЅРЅСЏ runner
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
    
    # Р—Р°РїСѓСЃРє С‚РµСЃС‚С–РІ
    print("рџЏѓ Р—Р°РїСѓСЃРє С‚РµСЃС‚С–РІ...\n")
    start_time = datetime.now()
    
    try:
        result = runner.run(suite)
    except KeyboardInterrupt:
        print("\n\nвљ пёЏ  РўРµСЃС‚СѓРІР°РЅРЅСЏ РїРµСЂРµСЂРІР°РЅРѕ РєРѕСЂРёСЃС‚СѓРІР°С‡РµРј")
        return 2
    
    elapsed_time = (datetime.now() - start_time).total_seconds()
    
    # Р’РёРІРѕРґРёРјРѕ РїС–РґСЃСѓРјРѕРє
    print_summary(result, elapsed_time)
    
    # РџРѕРІРµСЂС‚Р°С”РјРѕ РєРѕРґ РІРёС…РѕРґСѓ
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__':
    sys.exit(main())
