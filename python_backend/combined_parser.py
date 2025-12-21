# combined_parser.py - Комбінований підхід: бот + веб парсер
import asyncio
import sqlite3
from datetime import datetime
from telethon import TelegramClient
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import json
from config import *

class CombinedParser:
    def __init__(self):
        self.bot_client = TelegramClient('bot_session', API_ID, API_HASH)
        self.channel_id = CHANNEL_ID
        
    async def step1_collect_all_users(self):
        """Крок 1: Збираємо всіх користувачів через бота"""
        print("\n" + "="*60)
        print("КРОК 1: ЗБІР ВСІХ КОРИСТУВАЧІВ ЧЕРЕЗ БОТА")
        print("="*60)
        
        await self.bot_client.start(phone=PHONE)
        channel = await self.bot_client.get_entity(self.channel_id)
        
        print(f"📡 Канал: {channel.title}")
        print(f"📥 Завантажуємо користувачів...")
        
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        # Збираємо всіх користувачів
        users_collected = 0
        async for user in self.bot_client.iter_participants(channel, limit=None):
            if user.deleted:
                continue
            
            # Зберігаємо в БД
            cursor.execute('''
                INSERT OR REPLACE INTO users 
                (user_id, username, first_name, last_name, is_premium, is_bot, channel_id, join_date)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                user.id,
                user.username or '',
                user.first_name or '',
                user.last_name or '',
                getattr(user, 'premium', False),
                user.bot,
                channel.id,
                datetime.now().isoformat()
            ))
            
            users_collected += 1
            if users_collected % 50 == 0:
                print(f"   Зібрано: {users_collected}")
        
        conn.commit()
        conn.close()
        
        await self.bot_client.disconnect()
        
        print(f"✅ Зібрано {users_collected} користувачів")
        return users_collected
    
    def step2_parse_web_telegram(self):
        """Крок 2: Парсимо розподіл через веб"""
        print("\n" + "="*60)
        print("КРОК 2: ПАРСИНГ РОЗПОДІЛУ ЧЕРЕЗ ВЕБ TELEGRAM")
        print("="*60)
        
        # Спробуємо з webdriver-manager
        driver = None
        try:
            from webdriver_manager.chrome import ChromeDriverManager
            from selenium.webdriver.chrome.service import Service
            
            options = webdriver.ChromeOptions()
            options.add_argument('--user-data-dir=./telegram_chrome_profile')
            
            # ОБОВ'ЯЗКОВІ ОПЦІЇ ДЛЯ WINDOWS
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-gpu')
            options.add_argument('--remote-debugging-port=9222')
            options.add_argument('--disable-extensions')
            options.add_argument('--disable-blink-features=AutomationControlled')
            options.add_experimental_option("excludeSwitches", ["enable-automation"])
            options.add_experimental_option('useAutomationExtension', False)
            options.add_argument('--disable-web-security')
            options.add_argument('--allow-running-insecure-content')
            options.add_argument('--window-size=1920,1080')
            options.add_argument('--disable-features=VizDisplayCompositor')
            options.add_argument('--disable-software-rasterizer')
            options.add_argument('--log-level=3')
            options.add_argument('--disable-logging')
            options.add_argument('--disable-notifications')
            options.add_argument('--disable-popup-blocking')
            
            service = Service(ChromeDriverManager().install())
            driver = webdriver.Chrome(service=service, options=options)
            
            # Приховати webdriver
            driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
        except Exception as e:
            print(f"⚠️ Помилка з webdriver-manager: {e}")
            print("Спробуємо звичайний Chrome...")
            
            # Fallback на звичайний Chrome
            try:
                options = webdriver.ChromeOptions()
                options.add_argument('--user-data-dir=./telegram_chrome_profile')
                
                # Ті ж опції
                options.add_argument('--no-sandbox')
                options.add_argument('--disable-dev-shm-usage')
                options.add_argument('--disable-gpu')
                options.add_argument('--remote-debugging-port=9222')
                options.add_argument('--disable-extensions')
                options.add_argument('--disable-blink-features=AutomationControlled')
                options.add_experimental_option("excludeSwitches", ["enable-automation"])
                options.add_experimental_option('useAutomationExtension', False)
                options.add_argument('--disable-web-security')
                options.add_argument('--allow-running-insecure-content')
                options.add_argument('--window-size=1920,1080')
                options.add_argument('--disable-features=VizDisplayCompositor')
                options.add_argument('--disable-software-rasterizer')
                options.add_argument('--log-level=3')
                options.add_argument('--disable-logging')
                
                driver = webdriver.Chrome(options=options)
                
                # Приховати webdriver
                driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
                
            except Exception as e2:
                print(f"❌ Критична помилка: {e2}")
                print("😞 Не вдалося запустити ChromeDriver")
                print("💡 Спробуйте:")
                print("   1. Запустити від імені адміністратора")
                print("   2. Перевірити антивірус")
                print("   3. Оновити Chrome браузер")
                return {}
        
        try:
            # Відкриваємо Telegram
            print("🌐 Відкриваємо Telegram Web...")
            driver.get('https://web.telegram.org/k/')
            
            # Чекаємо авторизацію
            print("📱 Авторизуйтесь в Telegram Web")
            print("   - Увійдіть в свій акаунт")
            print("   - Переконайтесь, що ви в каналі")
            input("Натисніть Enter після входу...")
            
            # Вводимо назву каналу
            channel_name = input("Введіть назву каналу (як в списку чатів): ")
            
            # Шукаємо канал через пошук
            time.sleep(3)  # Даємо завантажитись
            
            # Знаходимо поле пошуку
            try:
                # Пробуємо різні селектори для пошуку
                search = None
                selectors_to_try = [
                    'input.input-search',
                    'input[type="text"]', 
                    'input[placeholder*="Search"]',
                    'input[placeholder*="Пошук"]',
                    'input[placeholder*="Поиск"]',
                    '.search-input input'
                ]
                
                for selector in selectors_to_try:
                    try:
                        search = WebDriverWait(driver, 10).until(
                            EC.presence_of_element_located((By.CSS_SELECTOR, selector))
                        )
                        break
                    except:
                        continue
                
                if search:
                    print(f"🔍 Шукаємо канал '{channel_name}'...")
                    search.click()
                    search.clear()
                    search.send_keys(channel_name)
                    time.sleep(3)  # Чекаємо результати
                    
                    # Клікаємо на результат пошуку
                    clicked = False
                    
                    # Спосіб 1: По тексту в результатах пошуку
                    try:
                        result = driver.find_element(By.XPATH, f"//div[contains(@class, 'search-result')]//span[contains(text(), '{channel_name}')]")
                        result.click()
                        clicked = True
                        print("✅ Канал знайдено через пошук")
                    except:
                        pass
                    
                    # Спосіб 2: Перший результат пошуку
                    if not clicked:
                        try:
                            first_result = driver.find_element(By.CSS_SELECTOR, '.search-result, .chatlist-chat')
                            first_result.click()
                            clicked = True
                            print("✅ Канал знайдено (перший результат)")
                        except:
                            pass
                    
                    # Спосіб 3: По частковому тексту
                    if not clicked:
                        try:
                            partial_name = channel_name.split()[0]  # Перше слово
                            result = driver.find_element(By.XPATH, f"//*[contains(text(), '{partial_name}')]")
                            result.click()
                            clicked = True
                            print("✅ Канал знайдено (частковий збіг)")
                        except:
                            pass
                    
                    if not clicked:
                        print(f"❌ Не вдалось знайти канал '{channel_name}' автоматично")
                        print("💡 Спробуйте вручну відкрити канал")
                        input("Відкрийте канал вручну і натисніть Enter...")
                else:
                    print("❌ Не знайдено поле пошуку")
                    print("💡 Відкрийте канал вручну")
                    input("Відкрийте канал вручну і натисніть Enter...")
                    
            except Exception as e:
                print(f"⚠️ Помилка пошуку: {e}")
                print("💡 Відкрийте канал вручну")
                input("Відкрийте канал вручну і натисніть Enter...")
            
            time.sleep(2)
            
            # Відкриваємо інфо каналу
            info_opened = False
            
            # Спосіб 1: Клік на заголовок
            header_selectors = ['.topbar-title', '.chat-info-button', '.peer-title', '.ChatHeader']
            for selector in header_selectors:
                try:
                    WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, selector))
                    ).click()
                    info_opened = True
                    print("✅ Інформацію про канал відкрито")
                    break
                except:
                    continue
            
            # Спосіб 2: Праве меню
            if not info_opened:
                try:
                    menu_button = WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((By.CSS_SELECTOR, '.btn-menu-toggle'))
                    )
                    menu_button.click()
                    time.sleep(1)
                    
                    # Шукаємо кнопку інформації
                    info_texts = ['View Info', 'Інформація', 'Информация', 'Info']
                    for text in info_texts:
                        try:
                            driver.find_element(By.XPATH, f"//div[contains(text(), '{text}')]").click()
                            info_opened = True
                            print("✅ Інформацію про канал відкрито через меню")
                            break
                        except:
                            continue
                except:
                    pass
            
            if not info_opened:
                print("💡 Відкрийте інформацію про канал вручну")
                print("   - Клікніть на назву каналу зверху")
                print("   - Або відкрийте меню каналу")
                input("Натисніть Enter після відкриття інформації...")
            
            time.sleep(2)
            
            # Шукаємо Invite Links
            invite_links_found = False
            
            # Різні варіанти тексту залежно від мови
            texts_to_try = [
                'Invite Links', 
                'Invite links',
                'invite links',
                'Запрошувальні посилання',
                'Пригласительные ссылки',
                'Посилання',
                'Links'
            ]
            
            for text in texts_to_try:
                try:
                    # Спосіб 1: По тексту
                    element = WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((By.XPATH, f"//*[contains(text(), '{text}')]"))
                    )
                    element.click()
                    invite_links_found = True
                    print(f"✅ Розділ '{text}' знайдено")
                    break
                except:
                    pass
                
                try:
                    # Спосіб 2: По класу row з текстом
                    element = WebDriverWait(driver, 5).until(
                        EC.element_to_be_clickable((By.XPATH, f"//div[@class='row']//span[contains(text(), '{text}')]"))
                    )
                    element.click()
                    invite_links_found = True
                    print(f"✅ Розділ '{text}' знайдено (через row)")
                    break
                except:
                    pass
            
            if not invite_links_found:
                print("❌ Не знайдено розділ з посиланнями")
                print("💡 Можливо у вас немає прав адміністратора")
                print("   або потрібно відкрити вручну")
                
                manual = input("Відкрити розділ посилань вручну? (y/n): ")
                if manual.lower() == 'y':
                    input("Відкройте розділ з посиланнями і натисніть Enter...")
                else:
                    return {}
            
            time.sleep(2)
            
            # Парсимо посилання
            links_data = self._parse_invite_links(driver)
            
            return links_data
            
        except Exception as e:
            print(f"❌ Помилка під час роботи з веб-інтерфейсом: {e}")
            return {}
        finally:
            if driver:
                driver.quit()
                print("🚗 ChromeDriver закрито")
    
    def _parse_invite_links(self, driver):
        """Парсинг кожного посилання (перейменований метод)"""
        links_data = {}
        
        try:
            # Додаємо очікування перед пошуком елементів
            time.sleep(3)
            
            # Знаходимо всі посилання
            link_elements = WebDriverWait(driver, 10).until(
                EC.presence_of_all_elements_located((By.CSS_SELECTOR, '.row'))
            )
            
            # Фільтруємо тільки посилання (не заголовки)
            actual_links = []
            for elem in link_elements:
                try:
                    # Перевіряємо чи є title (ознака посилання)
                    title = elem.find_element(By.CSS_SELECTOR, '.row-title').text
                    if title and 'invite' not in title.lower():  # Пропускаємо заголовок розділу
                        actual_links.append(elem)
                except:
                    continue
            
            total_links = len(actual_links)
            print(f"📋 Знайдено {total_links} посилань")
            
            if total_links == 0:
                print("⚠️ Не знайдено жодного посилання")
                return {}
            
            for i in range(min(total_links, 10)):  # Максимум 10 посилань
                try:
                    # Оновлюємо список елементів
                    link_elements = WebDriverWait(driver, 10).until(
                        EC.presence_of_all_elements_located((By.CSS_SELECTOR, '.row'))
                    )
                    
                    # Знаходимо конкретний елемент
                    link_elem = None
                    for elem in link_elements:
                        try:
                            title = elem.find_element(By.CSS_SELECTOR, '.row-title').text
                            if title and 'invite' not in title.lower():
                                link_elem = elem
                                break
                        except:
                            continue
                    
                    if not link_elem:
                        continue
                    
                    title = link_elem.find_element(By.CSS_SELECTOR, '.row-title').text
                    print(f"\n📎 Парсимо посилання {i+1}/{total_links}: {title}")
                    
                    # Прокручуємо до елемента перед кліком
                    driver.execute_script("arguments[0].scrollIntoView(true);", link_elem)
                    time.sleep(1)
                    
                    # Клікаємо через JavaScript (обхід перекриття)
                    driver.execute_script("arguments[0].click();", link_elem)
                    time.sleep(3)
                    
                    # Перевіряємо, чи не відкрите поле вводу
                    try:
                        input_field = driver.find_elements(By.CSS_SELECTOR, '.input-message-input')
                        if input_field:
                            # Якщо поле вводу активне, закриваємо його
                            driver.find_element(By.CSS_SELECTOR, '.chat-info-button').click()
                            time.sleep(1)
                    except:
                        pass
                    
                    # Отримуємо URL посилання
                    link_url = self._extract_link_url(driver)
                    print(f"   URL: {link_url}")
                    
                    # Парсимо користувачів
                    users = self._parse_users_from_link(driver)
                    
                    links_data[link_url] = {
                        'title': title,
                        'users': users
                    }
                    
                    print(f"   ✅ Знайдено користувачів: {len(users)}")
                    
                    # Повертаємось назад
                    self._go_back(driver)
                    time.sleep(2)
                    
                except Exception as e:
                    print(f"   ❌ Помилка обробки посилання: {e}")
                    # Спробуємо повернутись і продовжити
                    try:
                        self._go_back(driver)
                        time.sleep(2)
                    except:
                        pass
                    continue
        
        except Exception as e:
            print(f"❌ Критична помилка парсингу: {e}")
        
        return links_data

    def _extract_link_url(self, driver):
        """Отримання URL посилання"""
        try:
            # Спосіб 1: з input поля
            return driver.find_element(By.CSS_SELECTOR, '.copy-field input').get_attribute('value')
        except:
            try:
                # Спосіб 2: з тексту
                return driver.find_element(By.CSS_SELECTOR, '.invite-link-url').text
            except:
                return f"link_{int(time.time())}"

    def _parse_users_from_link(self, driver):
        """Парсинг користувачів з посилання"""
        users = []
        try:
            user_elements = WebDriverWait(driver, 5).until(
                EC.presence_of_all_elements_located((By.CSS_SELECTOR, '.chatlist-chat'))
            )
            
            for user_elem in user_elements[:50]:  # Максимум 50 користувачів
                try:
                    name = user_elem.find_element(By.CSS_SELECTOR, '.row-title').text
                    subtitle = user_elem.find_element(By.CSS_SELECTOR, '.row-subtitle').text
                    
                    # Витягуємо username якщо є
                    username = ''
                    if '@' in subtitle:
                        username = subtitle.split('@')[1].split()[0]
                    
                    users.append({
                        'name': name,
                        'username': username,
                        'subtitle': subtitle
                    })
                    
                except:
                    continue
        except Exception as e:
            print(f"   ⚠️ Помилка парсингу користувачів: {e}")
        
        return users

    def _go_back(self, driver):
        """Повернення назад"""
        back_found = False
        for selector in ['.back', '.btn-icon.tgico-back', '.sidebar-close-button']:
            try:
                driver.find_element(By.CSS_SELECTOR, selector).click()
                back_found = True
                break
            except:
                continue
        
        if not back_found:
            driver.back()  # Браузер back
    
    def step3_match_and_update(self, links_data):
        """Крок 3: Зіставляємо дані та оновлюємо БД"""
        print("\n" + "="*60)
        print("КРОК 3: ЗІСТАВЛЕННЯ ТА ОНОВЛЕННЯ")
        print("="*60)
        
        conn = sqlite3.connect(DATABASE_PATH)
        cursor = conn.cursor()
        
        total_matched = 0
        
        for link_url, data in links_data.items():
            print(f"\n📎 {data['title']}:")
            matched_in_link = 0
            
            for web_user in data['users']:
                # Стратегія зіставлення
                matched = False
                
                # 1. По username (найточніше)
                if web_user['username']:
                    cursor.execute('''
                        UPDATE users 
                        SET invite_link = ?
                        WHERE username = ? AND channel_id = ?
                        AND (invite_link IS NULL OR invite_link = '')
                    ''', (link_url, web_user['username'], self.channel_id))
                    
                    if cursor.rowcount > 0:
                        matched = True
                        matched_in_link += 1
                
                # 2. По точному імені
                if not matched:
                    # Розбиваємо ім'я
                    name_parts = web_user['name'].split()
                    if len(name_parts) >= 2:
                        first_name = name_parts[0]
                        last_name = ' '.join(name_parts[1:])
                        
                        cursor.execute('''
                            UPDATE users 
                            SET invite_link = ?
                            WHERE first_name = ? AND last_name = ? AND channel_id = ?
                            AND (invite_link IS NULL OR invite_link = '')
                        ''', (link_url, first_name, last_name, self.channel_id))
                        
                        if cursor.rowcount > 0:
                            matched = True
                            matched_in_link += 1
                    elif len(name_parts) == 1:
                        # Тільки ім'я
                        cursor.execute('''
                            UPDATE users 
                            SET invite_link = ?
                            WHERE first_name = ? AND channel_id = ?
                            AND (invite_link IS NULL OR invite_link = '')
                        ''', (link_url, name_parts[0], self.channel_id))
                        
                        if cursor.rowcount > 0:
                            matched = True
                            matched_in_link += 1
            
            print(f"   ✅ Зіставлено: {matched_in_link}/{len(data['users'])}")
            total_matched += matched_in_link
        
        conn.commit()
        
        # Фінальна статистика
        cursor.execute('''
            SELECT 
                COUNT(*) as total,
                COUNT(CASE WHEN invite_link IS NOT NULL AND invite_link != '' THEN 1 END) as assigned
            FROM users
            WHERE channel_id = ?
        ''', (self.channel_id,))
        
        stats = cursor.fetchone()
        
        print(f"\n📊 ФІНАЛЬНА СТАТИСТИКА:")
        print(f"   Всього користувачів: {stats[0]}")
        print(f"   Розподілено: {stats[1]} ({stats[1]*100//stats[0]}%)")
        print(f"   Не розподілено: {stats[0]-stats[1]}")
        
        # Детальний розподіл
        cursor.execute('''
            SELECT il.title, u.invite_link, COUNT(*) as count
            FROM users u
            LEFT JOIN invite_links il ON u.invite_link = il.link
            WHERE u.channel_id = ? AND u.invite_link IS NOT NULL
            GROUP BY u.invite_link
            ORDER BY count DESC
        ''', (self.channel_id,))
        
        print(f"\n📎 РОЗПОДІЛ ПО ПОСИЛАННЯХ:")
        for title, link, count in cursor.fetchall():
            print(f"   {title or 'Без назви'}: {count} користувачів")
        
        conn.close()
        
        # Зберігаємо результат
        with open('combined_parse_result.json', 'w', encoding='utf-8') as f:
            json.dump({
                'timestamp': datetime.now().isoformat(),
                'channel_id': self.channel_id,
                'total_matched': total_matched,
                'links_data': links_data
            }, f, ensure_ascii=False, indent=2)
        
        print(f"\n💾 Результат збережено в combined_parse_result.json")

async def main():
    """Головна функція"""
    parser = CombinedParser()
    
    print("🚀 КОМБІНОВАНИЙ ПАРСЕР")
    print("="*60)
    print("Цей скрипт:")
    print("1. Збере всіх користувачів через бота")
    print("2. Спарсить розподіл через веб")
    print("3. Зіставить дані по іменах/username")
    print("")
    
    # Перевіряємо чи вже є користувачі
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM users WHERE channel_id = ?", (CHANNEL_ID,))
    existing_users = cursor.fetchone()[0]
    conn.close()
    
    if existing_users > 0:
        print(f"ℹ️ В базі вже є {existing_users} користувачів")
        skip = input("Пропустити крок 1 (збір користувачів)? (y/n): ")
        if skip.lower() != 'y':
            await parser.step1_collect_all_users()
    else:
        await parser.step1_collect_all_users()
    
    # Крок 2
    links_data = parser.step2_parse_web_telegram()
    
    if links_data:
        # Крок 3
        parser.step3_match_and_update(links_data)
    else:
        print("❌ Не вдалось отримати дані з веб")

def manual_fix():
    """Ручне виправлення нерозподілених"""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()
    
    print("\n🔧 РУЧНЕ ВИПРАВЛЕННЯ")
    print("="*60)
    
    # Показуємо нерозподілених
    cursor.execute('''
        SELECT user_id, first_name, last_name, username
        FROM users
        WHERE channel_id = ? 
        AND (invite_link IS NULL OR invite_link = '')
        LIMIT 20
    ''', (CHANNEL_ID,))
    
    unassigned = cursor.fetchall()
    
    if not unassigned:
        print("✅ Всі користувачі розподілені!")
        return
    
    print(f"❓ Нерозподілені користувачі ({len(unassigned)} показано):")
    for uid, fname, lname, uname in unassigned:
        name = f"{fname or ''} {lname or ''}".strip()
        username_str = f"@{uname}" if uname else ""
        print(f"   {uid}: {name} {username_str}")
    
    print("\nВи можете вручну перевірити їх у веб Telegram")
    print("і призначити через manual_assign_from_web.py")
    
    conn.close()

if __name__ == "__main__":
    print("Встановіть залежності:")
    print("   pip install selenium telethon")
    
    # Перевіряємо ChromeDriver
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.service import Service
        from webdriver_manager.chrome import ChromeDriverManager
        print("   pip install webdriver-manager  (для автоматичного ChromeDriver)")
    except ImportError:
        print("   ⚠️ Встановіть: pip install webdriver-manager")
    
    print("")
    
    choice = input("1. Запустити повний парсинг\n2. Ручне виправлення\nВиберіть: ")
    
    if choice == "1":
        asyncio.run(main())
    elif choice == "2":
        manual_fix()