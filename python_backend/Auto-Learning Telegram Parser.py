import asyncio
import json
import time
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
from playwright.async_api import async_playwright, Page
import colorama
from colorama import Fore, Style

colorama.init()

@dataclass
class MacroStep:
    """Один крок макросу"""
    action: str  # click, find, text, wait, goto, back, reload
    selector: Optional[str] = None
    url: Optional[str] = None
    timestamp: float = 0.0
    pause_after: float = 0.0  # пауза ДО наступної команди
    
    def to_dict(self):
        return asdict(self)

@dataclass
class Macro:
    """Повний макрос"""
    name: str
    version: int
    created_at: str
    steps: List[MacroStep]
    description: str = ""
    
    def to_dict(self):
        return {
            'name': self.name,
            'version': self.version,
            'created_at': self.created_at,
            'description': self.description,
            'steps': [step.to_dict() for step in self.steps]
        }

class MacroRecorder:
    """Автоматичний запис команд з паузами"""
    
    def __init__(self, macros_dir: Path = Path("macros")):
        self.macros_dir = macros_dir
        self.macros_dir.mkdir(exist_ok=True)
        self.recording = False
        self.current_macro: Optional[Macro] = None
        self.last_command_time: Optional[float] = None
        
    def start_recording(self, name: str, description: str = ""):
        """Початок запису"""
        version = self._get_next_version(name)
        self.current_macro = Macro(
            name=name,
            version=version,
            created_at=datetime.now().isoformat(),
            steps=[],
            description=description
        )
        self.recording = True
        self.last_command_time = time.time()
        print(f"{Fore.GREEN}🔴 ЗАПИС ПОЧАТО: {name} (v{version}){Style.RESET_ALL}")
        
    def record_step(self, action: str, selector: Optional[str] = None, url: Optional[str] = None):
        """Запис одного кроку з паузою"""
        if not self.recording or not self.current_macro:
            return
            
        current_time = time.time()
        pause_after = 0.0
        
        if self.last_command_time:
            pause_after = round(current_time - self.last_command_time, 2)
            
        step = MacroStep(
            action=action,
            selector=selector,
            url=url,
            timestamp=current_time,
            pause_after=pause_after
        )
        
        self.current_macro.steps.append(step)
        self.last_command_time = current_time
        
        # Показуємо що записалось
        pause_info = f" [пауза: {pause_after}s]" if pause_after > 0.5 else ""
        print(f"{Fore.YELLOW}📝 Записано: {action} {selector or url or ''}{pause_info}{Style.RESET_ALL}")
        
    def stop_recording(self) -> Optional[Macro]:
        """Завершення запису"""
        if not self.recording or not self.current_macro:
            print(f"{Fore.RED}❌ Запис не активний{Style.RESET_ALL}")
            return None
            
        self.recording = False
        macro = self.current_macro
        
        # Зберігаємо
        self._save_macro(macro)
        
        print(f"{Fore.GREEN}⏹️  ЗАПИС ЗАВЕРШЕНО: {macro.name} (v{macro.version}){Style.RESET_ALL}")
        print(f"{Fore.CYAN}📊 Кроків: {len(macro.steps)}, Тривалість: {self._calc_duration(macro)}s{Style.RESET_ALL}")
        
        result = self.current_macro
        self.current_macro = None
        self.last_command_time = None
        
        return result
        
    def _save_macro(self, macro: Macro):
        """Збереження макросу"""
        filename = f"{macro.name}_v{macro.version}.json"
        filepath = self.macros_dir / filename
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(macro.to_dict(), f, indent=2, ensure_ascii=False)
            
        print(f"{Fore.GREEN}💾 Збережено: {filepath}{Style.RESET_ALL}")
        
    def _get_next_version(self, name: str) -> int:
        """Визначення наступної версії"""
        existing = list(self.macros_dir.glob(f"{name}_v*.json"))
        if not existing:
            return 1
            
        versions = []
        for file in existing:
            try:
                v = int(file.stem.split('_v')[1])
                versions.append(v)
            except:
                pass
                
        return max(versions) + 1 if versions else 1
        
    def _calc_duration(self, macro: Macro) -> float:
        """Підрахунок тривалості"""
        return sum(step.pause_after for step in macro.steps)

class MacroPlayer:
    """Відтворення макросів"""
    
    def __init__(self, macros_dir: Path = Path("macros")):
        self.macros_dir = macros_dir
        self.page: Optional[Page] = None
        
    def list_macros(self) -> List[Dict]:
        """Список всіх макросів"""
        macros = []
        for file in self.macros_dir.glob("*.json"):
            try:
                with open(file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    macros.append({
                        'file': file.name,
                        'name': data['name'],
                        'version': data['version'],
                        'created': data['created_at'],
                        'steps': len(data['steps'])
                    })
            except:
                pass
        return sorted(macros, key=lambda x: (x['name'], -x['version']))
        
    def load_macro(self, name: str, version: Optional[int] = None) -> Optional[Macro]:
        """Завантаження макросу (остання версія за замовчуванням)"""
        if version:
            filename = f"{name}_v{version}.json"
            filepath = self.macros_dir / filename
        else:
            # Шукаємо останню версію
            files = list(self.macros_dir.glob(f"{name}_v*.json"))
            if not files:
                print(f"{Fore.RED}❌ Макрос '{name}' не знайдено{Style.RESET_ALL}")
                return None
            filepath = max(files, key=lambda f: int(f.stem.split('_v')[1]))
            
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            steps = [MacroStep(**step) for step in data['steps']]
            
            return Macro(
                name=data['name'],
                version=data['version'],
                created_at=data['created_at'],
                description=data.get('description', ''),
                steps=steps
            )
        except Exception as e:
            print(f"{Fore.RED}❌ Помилка завантаження: {e}{Style.RESET_ALL}")
            return None
            
    async def execute(self, macro: Macro, page: Page, interactive: bool = True):
        """Виконання макросу"""
        self.page = page
        
        print(f"\n{Fore.CYAN}{'='*60}{Style.RESET_ALL}")
        print(f"{Fore.GREEN}▶️  ВИКОНАННЯ: {macro.name} (v{macro.version}){Style.RESET_ALL}")
        print(f"{Fore.CYAN}📝 {macro.description}{Style.RESET_ALL}" if macro.description else "")
        print(f"{Fore.CYAN}📊 Кроків: {len(macro.steps)}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'='*60}{Style.RESET_ALL}\n")
        
        for i, step in enumerate(macro.steps, 1):
            try:
                # Показуємо прогрес
                print(f"{Fore.YELLOW}[{i}/{len(macro.steps)}] {step.action} {step.selector or step.url or ''}{Style.RESET_ALL}")
                
                # Виконуємо крок
                success = await self._execute_step(step)
                
                if not success:
                    print(f"{Fore.RED}❌ Крок {i} провалився{Style.RESET_ALL}")
                    if interactive:
                        response = input(f"{Fore.YELLOW}Продовжити? (y/n): {Style.RESET_ALL}")
                        if response.lower() != 'y':
                            print(f"{Fore.RED}⏹️  Виконання зупинено{Style.RESET_ALL}")
                            return False
                    else:
                        return False
                else:
                    print(f"{Fore.GREEN}✅ Крок {i} виконано{Style.RESET_ALL}")
                
                # Пауза перед наступним кроком
                if step.pause_after > 0:
                    print(f"{Fore.CYAN}⏳ Пауза {step.pause_after}s...{Style.RESET_ALL}")
                    await asyncio.sleep(step.pause_after)
                    
            except Exception as e:
                print(f"{Fore.RED}❌ Помилка на кроці {i}: {e}{Style.RESET_ALL}")
                if interactive:
                    response = input(f"{Fore.YELLOW}Продовжити? (y/n): {Style.RESET_ALL}")
                    if response.lower() != 'y':
                        return False
                else:
                    return False
                    
        print(f"\n{Fore.GREEN}{'='*60}{Style.RESET_ALL}")
        print(f"{Fore.GREEN}✅ МАКРОС ВИКОНАНО УСПІШНО{Style.RESET_ALL}")
        print(f"{Fore.GREEN}{'='*60}{Style.RESET_ALL}\n")
        
        return True
        
    async def _execute_step(self, step: MacroStep) -> bool:
        """Виконання одного кроку"""
        try:
            if step.action == 'click':
                element = await self.page.wait_for_selector(step.selector, timeout=10000, state='visible')
                if element:
                    await element.click()
                    await asyncio.sleep(1)
                    return True
                return False
                
            elif step.action == 'find':
                elements = await self.page.query_selector_all(step.selector)
                return len(elements) > 0
                
            elif step.action == 'text':
                element = await self.page.query_selector(step.selector)
                if element:
                    text = await element.text_content()
                    print(f"{Fore.CYAN}📄 Текст: {text}{Style.RESET_ALL}")
                    return True
                return False
                
            elif step.action == 'wait':
                element = await self.page.wait_for_selector(step.selector, timeout=30000, state='visible')
                return element is not None
                
            elif step.action == 'goto':
                await self.page.goto(step.url, timeout=120000, wait_until='domcontentloaded')
                await asyncio.sleep(2)
                return True
                
            elif step.action == 'back':
                await self.page.go_back()
                await asyncio.sleep(1)
                return True
                
            elif step.action == 'reload':
                await self.page.reload(timeout=120000, wait_until='domcontentloaded')
                await asyncio.sleep(2)
                return True
                
            elif step.action == 'screenshot':
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                await self.page.screenshot(path=f"screenshot_{timestamp}.png")
                return True
                
            return False
            
        except Exception as e:
            print(f"{Fore.RED}⚠️  {e}{Style.RESET_ALL}")
            return False

class AutoLearningParser:
    """Головний клас з інтеграцією запису/відтворення"""
    
    def __init__(self, headless: bool = False):
        self.headless = headless
        self.recorder = MacroRecorder()
        self.player = MacroPlayer()
        self.page: Optional[Page] = None
        self.context = None
        
    async def run(self):
        """Запуск парсера з консоллю"""
        async with async_playwright() as p:
            self.context = await p.chromium.launch_persistent_context(
                user_data_dir="./telegram_web_session",
                headless=self.headless,
                viewport={'width': 1280, 'height': 720}
            )
            
            self.page = self.context.pages[0] if self.context.pages else await self.context.new_page()
            
            # Завантажуємо Telegram Web
            print(f"{Fore.YELLOW}🌐 Завантаження Telegram Web...{Style.RESET_ALL}")
            await self.page.goto('https://web.telegram.org/k/', timeout=120000, wait_until='domcontentloaded')
            await asyncio.sleep(3)
            
            print(f"\n{Fore.GREEN}{'='*60}{Style.RESET_ALL}")
            print(f"{Fore.GREEN}🤖 AUTO-LEARNING PARSER{Style.RESET_ALL}")
            print(f"{Fore.GREEN}{'='*60}{Style.RESET_ALL}")
            print(f"\n{Fore.CYAN}📝 КОМАНДИ ЗАПИСУ:{Style.RESET_ALL}")
            print(f"  {Fore.GREEN}record <name>{Style.RESET_ALL} - почати запис макросу")
            print(f"  {Fore.GREEN}stop{Style.RESET_ALL} - зупинити запис")
            print(f"\n{Fore.CYAN}▶️  КОМАНДИ ВІДТВОРЕННЯ:{Style.RESET_ALL}")
            print(f"  {Fore.GREEN}play <name>{Style.RESET_ALL} - виконати макрос (остання версія)")
            print(f"  {Fore.GREEN}play <name> <version>{Style.RESET_ALL} - виконати конкретну версію")
            print(f"  {Fore.GREEN}list{Style.RESET_ALL} - показати всі макроси")
            print(f"\n{Fore.CYAN}🛠️  ЗВИЧАЙНІ КОМАНДИ:{Style.RESET_ALL}")
            print(f"  {Fore.GREEN}click <selector>{Style.RESET_ALL}")
            print(f"  {Fore.GREEN}find <selector>{Style.RESET_ALL}")
            print(f"  {Fore.GREEN}text <selector>{Style.RESET_ALL}")
            print(f"  {Fore.GREEN}wait <selector>{Style.RESET_ALL}")
            print(f"  {Fore.GREEN}goto <url>{Style.RESET_ALL}")
            print(f"  {Fore.GREEN}back / reload / screenshot{Style.RESET_ALL}")
            print(f"  {Fore.GREEN}exit{Style.RESET_ALL}")
            print(f"{Fore.GREEN}{'='*60}{Style.RESET_ALL}\n")
            
            # Основний цикл
            while True:
                try:
                    command = input(f"{Fore.MAGENTA}parser> {Style.RESET_ALL}").strip()
                    
                    if not command:
                        continue
                        
                    if command == 'exit':
                        break
                        
                    await self._handle_command(command)
                    
                except KeyboardInterrupt:
                    print(f"\n{Fore.YELLOW}Вихід...{Style.RESET_ALL}")
                    break
                except Exception as e:
                    print(f"{Fore.RED}❌ Помилка: {e}{Style.RESET_ALL}")
                    
    async def _handle_command(self, command: str):
        """Обробка команди"""
        parts = command.split(' ', 2)
        cmd = parts[0].lower()
        
        # КОМАНДИ ЗАПИСУ
        if cmd == 'record' and len(parts) >= 2:
            name = parts[1]
            description = parts[2] if len(parts) > 2 else ""
            self.recorder.start_recording(name, description)
            
        elif cmd == 'stop':
            self.recorder.stop_recording()
            
        # КОМАНДИ ВІДТВОРЕННЯ
        elif cmd == 'play' and len(parts) >= 2:
            name = parts[1]
            version = int(parts[2]) if len(parts) > 2 else None
            
            macro = self.player.load_macro(name, version)
            if macro:
                await self.player.execute(macro, self.page)
                
        elif cmd == 'list':
            macros = self.player.list_macros()
            if macros:
                print(f"\n{Fore.CYAN}📋 ЗБЕРЕЖЕНІ МАКРОСИ:{Style.RESET_ALL}")
                for m in macros:
                    print(f"  {Fore.GREEN}{m['name']} v{m['version']}{Style.RESET_ALL} - {m['steps']} кроків ({m['created']})")
            else:
                print(f"{Fore.YELLOW}Макросів ще немає{Style.RESET_ALL}")
                
        # ЗВИЧАЙНІ КОМАНДИ (записуються якщо запис активний)
        elif cmd == 'click' and len(parts) > 1:
            selector = parts[1]
            await self._execute_click(selector)
            self.recorder.record_step('click', selector=selector)
            
        elif cmd == 'find' and len(parts) > 1:
            selector = parts[1]
            await self._execute_find(selector)
            self.recorder.record_step('find', selector=selector)
            
        elif cmd == 'text' and len(parts) > 1:
            selector = parts[1]
            await self._execute_text(selector)
            self.recorder.record_step('text', selector=selector)
            
        elif cmd == 'wait' and len(parts) > 1:
            selector = parts[1]
            await self._execute_wait(selector)
            self.recorder.record_step('wait', selector=selector)
            
        elif cmd == 'goto' and len(parts) > 1:
            url = parts[1]
            await self._execute_goto(url)
            self.recorder.record_step('goto', url=url)
            
        elif cmd == 'back':
            await self._execute_back()
            self.recorder.record_step('back')
            
        elif cmd == 'reload':
            await self._execute_reload()
            self.recorder.record_step('reload')
            
        elif cmd == 'screenshot':
            await self._execute_screenshot()
            self.recorder.record_step('screenshot')
            
        else:
            print(f"{Fore.RED}❌ Невідома команда: {command}{Style.RESET_ALL}")
            
    # Виконання команд (копія з оригінального коду)
    async def _execute_click(self, selector: str):
        element = await self.page.wait_for_selector(selector, timeout=10000, state='visible')
        if element:
            await element.click()
            print(f"{Fore.GREEN}✅ Клацнуто: {selector}{Style.RESET_ALL}")
            await asyncio.sleep(1)
            
    async def _execute_find(self, selector: str):
        elements = await self.page.query_selector_all(selector)
        print(f"{Fore.GREEN}✅ Знайдено {len(elements)} елементів{Style.RESET_ALL}")
        
    async def _execute_text(self, selector: str):
        element = await self.page.query_selector(selector)
        if element:
            text = await element.text_content()
            print(f"{Fore.CYAN}📄 Текст: {text}{Style.RESET_ALL}")
            
    async def _execute_wait(self, selector: str):
        await self.page.wait_for_selector(selector, timeout=30000, state='visible')
        print(f"{Fore.GREEN}✅ Елемент з'явився: {selector}{Style.RESET_ALL}")
        
    async def _execute_goto(self, url: str):
        await self.page.goto(url, timeout=120000, wait_until='domcontentloaded')
        print(f"{Fore.GREEN}✅ Перейшли на: {url}{Style.RESET_ALL}")
        await asyncio.sleep(2)
        
    async def _execute_back(self):
        await self.page.go_back()
        print(f"{Fore.GREEN}✅ Повернулись назад{Style.RESET_ALL}")
        
    async def _execute_reload(self):
        await self.page.reload(timeout=120000, wait_until='domcontentloaded')
        print(f"{Fore.GREEN}✅ Сторінка перезавантажена{Style.RESET_ALL}")
        
    async def _execute_screenshot(self):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        await self.page.screenshot(path=f"screenshot_{timestamp}.png")
        print(f"{Fore.GREEN}📸 Скріншот збережено{Style.RESET_ALL}")

async def main():
    import argparse
    
    parser = argparse.ArgumentParser()
    parser.add_argument('--headless', action='store_true', help='Фоновий режим')
    args = parser.parse_args()
    
    app = AutoLearningParser(headless=args.headless)
    await app.run()

if __name__ == "__main__":
    asyncio.run(main())
