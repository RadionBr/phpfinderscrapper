#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
██████╗ ██╗  ██╗██████╗ ███████╗██╗███╗   ██╗██████╗ ███████╗██████╗
██╔══██╗██║  ██║██╔══██╗██╔════╝██║████╗  ██║██╔══██╗██╔════╝██╔══██╗
██████╔╝███████║██████╔╝█████╗  ██║██╔██╗ ██║██║  ██║█████╗  ██████╔╝
██╔═══╝ ██╔══██║██╔═══╝ ██╔══╝  ██║██║╚██╗██║██║  ██║██╔══╝  ██╔══██╗
██║     ██║  ██║██║     ██║     ██║██║ ╚████║██████╔╝███████╗██║  ██║
╚═╝     ╚═╝  ╚═╝╚═╝     ╚═╝     ╚═╝╚═╝  ╚═══╝╚═════╝ ╚══════╝╚═╝  ╚═╝

███████╗ ██████╗██████╗  █████╗ ██████╗ ███████╗██████╗
██╔════╝██╔════╝██╔══██╗██╔══██╗██╔══██╗██╔════╝██╔══██╗
███████╗██║     ██████╔╝███████║██████╔╝█████╗  ██████╔╝
╚════██║██║     ██╔══██╗██╔══██║██╔═══╝ ██╔══╝  ██╔══██╗
███████║╚██████╗██║  ██║██║  ██║██║     ███████╗██║  ██║
╚══════╝ ╚═════╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝     ╚══════╝╚═╝  ╚═╝

[+] СКРИПТ ДЛЯ АНАЛИЗА PHP-САЙТОВ - ТОЛЬКО С РАЗРЕШЕНИЯ!
[+] Версия 2.0 - Полный профессиональный инструмент
"""

import requests
import os
import time
import re
import json
import sys
from urllib.parse import urljoin, urlparse
from datetime import datetime
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# ================================== НАСТРОЙКИ ==================================
TIMEOUT = 15  # Таймаут запроса в секундах
MAX_PAGES = 200  # Максимальное количество страниц для обхода
DELAY = 1  # Задержка между запросами (секунд)
DEEP_SCAN = True  # Глубокий анализ (True/False)
SAVE_LOGS = True  # Сохранять логи найденного


# ===============================================================================

class PHPSiteScanner:
    def __init__(self):
        self.base_url = ""
        self.session = self.create_session()
        self.visited_urls = set()
        self.found_files = {
            'php_files': [],
            'backup_files': [],
            'log_files': [],
            'config_files': [],
            'interesting_files': []
        }
        self.start_time = None
        self.output_folder = ""

    def create_session(self):
        """Создание сессии с правильными заголовками"""
        session = requests.Session()

        # Заголовки как у реального браузера
        session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })

        # Настройка повторных попыток при ошибках
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)

        return session

    def print_banner(self):
        """Красивый баннер при запуске"""
        banner = """
╔══════════════════════════════════════════════════════════════╗
║     PHP САЙТ АНАЛИЗАТОР - ПРОФЕССИОНАЛЬНАЯ ВЕРСИЯ            ║
║     ВНИМАНИЕ: Используйте ТОЛЬКО с разрешения владельца!     ║
╚══════════════════════════════════════════════════════════════╝
        """
        print(banner)

    def get_user_input(self):
        """Запрос URL у пользователя"""
        while True:
            url = input("\n🔍 Введите URL сайта для анализа (например: https://example.com): ").strip()

            if not url:
                print("❌ URL не может быть пустым!")
                continue

            # Добавляем протокол если его нет
            if not url.startswith(('http://', 'https://')):
                url = 'http://' + url
                print(f"⚠️ Добавлен протокол: {url}")

            # Проверяем доступность сайта
            print(f"\n🔄 Проверяю доступность {url}...")
            try:
                response = self.session.get(url, timeout=10, allow_redirects=True)
                if response.status_code == 200:
                    print(f"✅ Сайт доступен! Код ответа: {response.status_code}")
                    self.base_url = url
                    return url
                else:
                    print(f"❌ Сайт вернул код: {response.status_code}")
                    retry = input("Продолжить всё равно? (y/n): ").lower()
                    if retry == 'y':
                        self.base_url = url
                        return url
            except Exception as e:
                print(f"❌ Ошибка подключения: {e}")
                retry = input("Продолжить всё равно? (y/n): ").lower()
                if retry == 'y':
                    self.base_url = url
                    return url

    def create_output_folder(self):
        """Создание папки для результатов"""
        # Генерируем имя папки на основе домена и даты
        domain = urlparse(self.base_url).netloc.replace('.', '_')
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.output_folder = f"scan_result_{domain}_{timestamp}"

        try:
            os.makedirs(self.output_folder, exist_ok=True)
            print(f"📁 Результаты будут сохранены в папку: {self.output_folder}")

            # Создаём подпапки
            os.makedirs(os.path.join(self.output_folder, 'pages'), exist_ok=True)
            os.makedirs(os.path.join(self.output_folder, 'found_files'), exist_ok=True)
            os.makedirs(os.path.join(self.output_folder, 'logs'), exist_ok=True)

        except Exception as e:
            print(f"❌ Ошибка создания папки: {e}")
            self.output_folder = "scan_results"
            os.makedirs(self.output_folder, exist_ok=True)

    def save_page(self, url, content, content_type='html'):
        """Сохранение страницы в файл"""
        try:
            # Создаём безопасное имя файла
            parsed = urlparse(url)
            path = parsed.path if parsed.path else 'index'
            if path.endswith('/'):
                path += 'index'

            # Заменяем недопустимые символы
            filename = path.replace('/', '_').replace('?', '_').replace('&', '_')
            filename = re.sub(r'[^a-zA-Z0-9а-яА-Я_-]', '_', filename)

            if len(filename) > 100:
                filename = filename[:100]

            # Добавляем расширение
            if content_type == 'php' or content_type == 'log':
                ext = '.txt'  # Сохраняем как txt для безопасности
            else:
                ext = '.html'

            filepath = os.path.join(self.output_folder, 'pages', filename + ext)

            # Сохраняем файл
            with open(filepath, 'w', encoding='utf-8', errors='ignore') as f:
                f.write(content)

            return filepath
        except Exception as e:
            print(f"    ⚠️ Ошибка сохранения: {e}")
            return None

    def check_php_backups(self, url):
        """Поиск backup-копий PHP файлов"""
        print("\n  🔍 Ищу бэкапы PHP файлов...")

        # Типичные имена бэкапов
        backup_patterns = [
            '', '.bak', '.backup', '.old', '.orig', '~', '.txt',
            '.php.bak', '.php~', '.php.old', '.php.backup',
            '_backup.php', '_old.php', 'copy.php'
        ]

        # Популярные PHP файлы для проверки
        common_php = [
            'config', 'configuration', 'settings', 'database', 'db',
            'admin', 'login', 'auth', 'user', 'users',
            'index', 'main', 'home', 'header', 'footer',
            'functions', 'function', 'include', 'inc',
            'wp-config', 'wp-admin', 'wp-includes'  # для WordPress
        ]

        found = []

        for php_file in common_php:
            for pattern in backup_patterns:
                test_url = urljoin(url, f"{php_file}{pattern}.php")
                if pattern:
                    test_url = urljoin(url, f"{php_file}.php{pattern}")

                try:
                    response = self.session.get(test_url, timeout=5, allow_redirects=False)

                    # Проверяем разные коды ответа
                    if response.status_code == 200:
                        print(f"    ✅ НАЙДЕН: {test_url}")

                        # Проверяем, похоже ли это на PHP код
                        content = response.text[:1000]
                        if '<?php' in content or '<?=' in content or 'define(' in content:
                            print(f"    ⚠️  Содержит PHP код!")
                            filepath = self.save_page(test_url, response.text, 'php')
                            self.found_files['backup_files'].append({
                                'url': test_url,
                                'file': filepath,
                                'size': len(response.text)
                            })
                            found.append(test_url)
                        else:
                            print(f"    📄 Просто HTML страница (не PHP код)")

                    elif response.status_code == 403:
                        print(f"    🔒 ДОСТУП ЗАПРЕЩЁН (403): {test_url} - возможно там что-то есть!")

                except:
                    pass

                time.sleep(0.2)  # Небольшая задержка

        return found

    def check_log_files(self, url):
        """Поиск лог-файлов"""
        print("\n  🔍 Ищу логи...")

        log_files = [
            'error_log', 'error.log', 'access_log', 'access.log',
            'debug.log', 'debug_log', 'php_errors.log', 'php_error.log',
            'mysql.log', 'mysql_error.log', 'apache.log', 'nginx.log',
            'logs/error.log', 'logs/access.log', 'log/error.log', 'log/access.log',
            'wp-content/debug.log',  # WordPress
            'storage/logs/laravel.log',  # Laravel
            'app/logs/prod.log'  # Symfony
        ]

        found = []

        for log_file in log_files:
            test_url = urljoin(url, log_file)

            try:
                response = self.session.get(test_url, timeout=5, allow_redirects=False)

                if response.status_code == 200:
                    # Проверяем, похоже ли на лог
                    content = response.text[:500].lower()
                    log_indicators = ['error', 'warning', 'notice', 'fatal', 'exception',
                                      'stack trace', 'php', '[', ']', '202', '20']

                    score = sum(1 for ind in log_indicators if ind in content)

                    if score >= 3 or len(response.text) > 1000:
                        print(f"    ✅ НАЙДЕН ЛОГ: {test_url} (размер: {len(response.text)} байт)")
                        filepath = self.save_page(test_url, response.text, 'log')
                        self.found_files['log_files'].append({
                            'url': test_url,
                            'file': filepath,
                            'size': len(response.text)
                        })
                        found.append(test_url)
                    else:
                        print(f"    📄 Возможный лог: {test_url}")

            except:
                pass

            time.sleep(0.2)

        return found

    def check_sensitive_files(self, url):
        """Поиск чувствительных файлов"""
        print("\n  🔍 Ищу чувствительные файлы...")

        sensitive = [
            '.git/config', '.git/index', '.git/HEAD',
            '.svn/entries', '.svn/wc.db',
            '.env', '.env.local', '.env.production',
            'composer.json', 'composer.lock',
            'package.json', 'package-lock.json',
            'phpinfo.php', 'info.php', 'test.php',
            'php.ini', '.htaccess', '.htpasswd',
            'robots.txt', 'sitemap.xml',
            'crossdomain.xml', 'clientaccesspolicy.xml',
            'web.config', '.user.ini'
        ]

        found = []

        for sens_file in sensitive:
            test_url = urljoin(url, sens_file)

            try:
                response = self.session.get(test_url, timeout=5, allow_redirects=False)

                if response.status_code == 200:
                    print(f"    ✅ НАЙДЕН: {test_url}")
                    filepath = self.save_page(test_url, response.text, 'config')
                    self.found_files['interesting_files'].append({
                        'url': test_url,
                        'file': filepath,
                        'type': sens_file
                    })
                    found.append(test_url)

            except:
                pass

            time.sleep(0.2)

        return found

    def crawl_site(self, start_url):
        """Основной обход сайта"""
        print(f"\n🕷️ Начинаю обход сайта...")
        print(f"📊 Максимум страниц: {MAX_PAGES}")

        urls_to_visit = [start_url]
        pages_crawled = 0

        while urls_to_visit and pages_crawled < MAX_PAGES:
            current_url = urls_to_visit.pop(0)

            if current_url in self.visited_urls:
                continue

            # Проверяем, что URL в рамках того же домена
            if urlparse(current_url).netloc != urlparse(self.base_url).netloc:
                continue

            try:
                print(f"\n  🌐 [{pages_crawled + 1}/{MAX_PAGES}] {current_url}")

                response = self.session.get(current_url, timeout=TIMEOUT)

                if response.status_code == 200:
                    # Сохраняем страницу
                    saved_path = self.save_page(current_url, response.text)
                    if saved_path:
                        print(f"    💾 Сохранено: {os.path.basename(saved_path)}")

                    self.visited_urls.add(current_url)
                    pages_crawled += 1

                    # Ищем ссылки на странице
                    soup = BeautifulSoup(response.text, 'html.parser')
                    for link in soup.find_all(['a', 'link', 'script', 'iframe'], href=True):
                        href = link['href']
                        full_url = urljoin(current_url, href)

                        # Добавляем только если это тот же домен и не посещали
                        if (urlparse(full_url).netloc == urlparse(self.base_url).netloc
                                and full_url not in self.visited_urls
                                and full_url not in urls_to_visit):
                            urls_to_visit.append(full_url)

                    # Ищем PHP ссылки в параметрах
                    if DEEP_SCAN:
                        php_links = re.findall(r'(["\'])([^"\']*\.php[^"\']*)\1', response.text)
                        for match in php_links:
                            php_url = urljoin(current_url, match[1])
                            if php_url not in self.visited_urls and php_url not in urls_to_visit:
                                urls_to_visit.append(php_url)
                                print(f"    🔍 Найдена PHP ссылка: {match[1]}")

                time.sleep(DELAY)

            except Exception as e:
                print(f"    ❌ Ошибка: {e}")
                continue

        print(f"\n✅ Обход завершён! Просмотрено страниц: {pages_crawled}")

    def generate_report(self):
        """Генерация отчёта"""
        report_file = os.path.join(self.output_folder, 'scan_report.txt')

        with open(report_file, 'w', encoding='utf-8') as f:
            f.write("=" * 60 + "\n")
            f.write("ОТЧЁТ О СКАНИРОВАНИИ PHP САЙТА\n")
            f.write("=" * 60 + "\n\n")

            f.write(f"Сайт: {self.base_url}\n")
            f.write(f"Дата: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Папка результатов: {self.output_folder}\n\n")

            f.write(f"Всего посещено страниц: {len(self.visited_urls)}\n\n")

            # Найденные файлы
            f.write("-" * 40 + "\n")
            f.write("НАЙДЕННЫЕ ФАЙЛЫ:\n")
            f.write("-" * 40 + "\n")

            for category, items in self.found_files.items():
                if items:
                    f.write(f"\n{category.upper()} ({len(items)}):\n")
                    for item in items:
                        f.write(f"  - {item.get('url', '')}\n")
                        if 'file' in item:
                            f.write(f"    Сохранён: {item['file']}\n")

            f.write("\n" + "=" * 60 + "\n")
            f.write("КОНЕЦ ОТЧЁТА\n")
            f.write("=" * 60 + "\n")

        print(f"\n📄 Отчёт сохранён: {report_file}")

        # Выводим статистику
        print("\n📊 СТАТИСТИКА:")
        print(f"  • Страниц сохранено: {len(self.visited_urls)}")
        print(f"  • Найдено PHP файлов: {len(self.found_files['php_files'])}")
        print(f"  • Найдено бэкапов: {len(self.found_files['backup_files'])}")
        print(f"  • Найдено логов: {len(self.found_files['log_files'])}")
        print(f"  • Найдено конфигов: {len(self.found_files['config_files'])}")
        print(f"  • Другие файлы: {len(self.found_files['interesting_files'])}")

    def run(self):
        """Запуск сканера"""
        self.print_banner()

        print("\n⚠️  ВНИМАНИЕ! Используйте этот скрипт ТОЛЬКО на сайтах,")
        print("   где у вас есть РАЗРЕШЕНИЕ владельца!")
        print("   Автор не несёт ответственности за неправомерное использование.\n")

        confirmation = input("У вас есть разрешение? (y/n): ").lower()
        if confirmation != 'y':
            print("❌ Работа скрипта прервана.")
            return

        # Получаем URL
        self.get_user_input()

        # Создаём папку для результатов
        self.create_output_folder()

        print(f"\n🚀 НАЧАЛО АНАЛИЗА: {self.base_url}")
        print("=" * 60)

        # Сохраняем время начала
        self.start_time = time.time()

        # 1. Сначала проверяем очевидные файлы
        print("\n🔍 ЭТАП 1: Поиск конфигурационных файлов...")
        self.check_sensitive_files(self.base_url)

        print("\n🔍 ЭТАП 2: Поиск бэкапов PHP...")
        self.check_php_backups(self.base_url)

        print("\n🔍 ЭТАП 3: Поиск лог-файлов...")
        self.check_log_files(self.base_url)

        # 2. Затем полный обход сайта
        print("\n🔍 ЭТАП 4: Полный обход сайта...")
        self.crawl_site(self.base_url)

        # 3. Генерируем отчёт
        print("\n📊 ЭТАП 5: Генерация отчёта...")
        self.generate_report()

        # Время выполнения
        elapsed_time = time.time() - self.start_time
        print(f"\n⏱️  Время выполнения: {int(elapsed_time // 60)} мин {int(elapsed_time % 60)} сек")

        print("\n✅ АНАЛИЗ ЗАВЕРШЁН!")
        print(f"📁 Все результаты в папке: {self.output_folder}")
        print("\n🔍 Проверь найденные файлы, особенно:")
        print("   • backup_files - могут быть исходники PHP")
        print("   • log_files - могут содержать ошибки и пути")
        print("   • config_files - настройки и пароли")
        print("\n⚠️ НЕ ИСПОЛЬЗУЙ НАЙДЕННУЮ ИНФОРМАЦИЮ ВО ВРЕД!")


# ================================== ЗАПУСК ==================================
if __name__ == "__main__":
    try:
        scanner = PHPSiteScanner()
        scanner.run()
    except KeyboardInterrupt:
        print("\n\n⚠️ Скрипт прерван пользователем!")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Критическая ошибка: {e}")
        sys.exit(1)