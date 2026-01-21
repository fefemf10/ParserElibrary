from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time
import csv
import re
import os
from datetime import datetime
from urllib.parse import urljoin
from bs4 import BeautifulSoup

class ElibrarySeleniumParser:
    def __init__(self, headless=False, delay=3):
        self.base_url = "https://elibrary.ru"
        self.delay = delay
        
        options = webdriver.ChromeOptions()
        
        if headless:
            options.add_argument('--headless=new')
        
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--window-size=1920,1080')
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        
        options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        
        self.driver = webdriver.Chrome(options=options)
        self.wait = WebDriverWait(self.driver, 15)
        
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    
    def setup_search_form(self):
        print("Настраиваем форму поиска...")
        
        try:
            print("\n1. Устанавливаем чекбоксы типов публикаций:")
            type_checkboxes = [
                'type_article',
                'type_conf',
                'type_book',
                'type_disser',
                'type_report',
                'type_preprint'
            ]
            
            self.set_checkboxes(type_checkboxes, "тип публикации")
            
            print("\n2. Устанавливаем чекбоксы где искать:")
            where_checkboxes = [
                'where_name',
                'where_abstract',
                'where_keywords'
            ]
            
            self.set_checkboxes(where_checkboxes, "где искать")
            
            print("\n3. Выбираем опцию поиска:")
            self.select_search_option()
            
            print("\n✓ Настройка формы поиска завершена")
            
        except Exception as e:
            print(f"Ошибка при настройке формы поиска: {e}")
    
    def set_checkboxes(self, checkbox_names, description):
        selected_count = 0
        for checkbox_name in checkbox_names:
            try:
                checkbox = self.driver.find_element(By.NAME, checkbox_name)
                
                if not checkbox.is_selected():
                    self.driver.execute_script("arguments[0].scrollIntoView(true);", checkbox)
                    time.sleep(0.2)
                    
                    checkbox.click()
                    selected_count += 1
                    print(f"  ✓ Установлен чекбокс {description}: {checkbox_name}")
                else:
                    print(f"  ✓ Чекбокс {description} {checkbox_name} уже выбран")
                    
            except Exception as e:
                print(f"  ✗ Чекбокс {description} {checkbox_name} не найден: {e}")
        
        print(f"  Всего установлено чекбоксов {description}: {selected_count}")
        return selected_count
    
    def select_search_option(self):
        try:
            try:
                radio = self.driver.find_element(By.XPATH, "//input[@type='radio' and @name='option' and @value='1']")
                if not radio.is_selected():
                    radio.click()
                    print("  ✓ Выбрана опция поиска по всем полям (option=1)")
            except:
                pass
            
            try:
                radio = self.driver.find_element(By.XPATH, "//input[@type='radio' and @name='search_type' and @value='1']")
                if not radio.is_selected():
                    radio.click()
                    print("  ✓ Выбрана опция поиска по всем полям (search_type=1)")
            except:
                pass
            
            try:
                select_elem = self.driver.find_element(By.NAME, "search_type")
                from selenium.webdriver.support.select import Select
                select = Select(select_elem)
                select.select_by_value("1")
                print("  ✓ Выбрана опция поиска через select")
            except:
                pass
            
            try:
                radios = self.driver.find_elements(By.XPATH, "//input[@type='radio' and @value='1']")
                for radio in radios:
                    try:
                        if not radio.is_selected():
                            radio.click()
                            print("  ✓ Выбрана радиокнопка с value='1'")
                            break
                    except:
                        continue
            except:
                pass
            
        except Exception as e:
            print(f"Ошибка при выборе опции поиска: {e}")
    
    def search_articles(self, query, max_results=10):
        print(f"Поиск статей по запросу: '{query}'")
        articles = []
        
        try:
            print("Переходим на страницу поиска...")
            search_url = f"{self.base_url}/querybox.asp"
            self.driver.get(search_url)
            time.sleep(self.delay * 2)
            
            self.setup_search_form()
            
            print("Находим поле поиска...")
            search_input = self.wait.until(
                EC.presence_of_element_located((By.NAME, "ftext"))
            )
            
            print("Вводим запрос...")
            search_input.clear()
            search_input.send_keys(query)
            time.sleep(0.5)
            
            print("Ищем кнопку поиска...")
            
            search_button = None
            button_selectors = [
                ("//a[contains(text(), 'Поиск')]", "ссылка Поиск"),
                ("//input[@type='submit' and @value='Поиск']", "кнопка Поиск"),
                ("//input[@type='submit']", "любая submit кнопка"),
                ("//a[contains(@href, 'javascript:query_message()')]", "javascript ссылка поиска"),
                ("//td[@class='menus']/a[contains(text(), 'Поиск')]", "Поиск в меню")
            ]
            
            for selector, desc in button_selectors:
                try:
                    search_button = self.driver.find_element(By.XPATH, selector)
                    print(f"Найдена кнопка поиска: {desc}")
                    break
                except:
                    continue
            
            if search_button:
                print("Нажимаем кнопку поиска...")
                self.driver.execute_script("arguments[0].scrollIntoView(true);", search_button)
                time.sleep(1)
                
                try:
                    search_button.click()
                except:
                    try:
                        self.driver.execute_script("arguments[0].click();", search_button)
                    except:
                        from selenium.webdriver.common.action_chains import ActionChains
                        actions = ActionChains(self.driver)
                        actions.move_to_element(search_button).click().perform()
                
                time.sleep(self.delay * 3)
            else:
                print("Кнопка поиска не найдена, отправляем через Enter")
                search_input.send_keys(Keys.RETURN)
                time.sleep(self.delay * 3)
            
            try:
                alert = self.driver.switch_to.alert
                alert_text = alert.text
                print(f"Alert текст: {alert_text}")
                
                if any(keyword in alert_text.lower() for keyword in ['укажите', 'выберите', 'select', 'choose']):
                    print("Alert о необходимости выбора опций, принимаем...")
                    alert.accept()
                    time.sleep(1)
                    
                    self.setup_search_form()
                    time.sleep(1)
                    
                    if search_button:
                        search_button.click()
                    else:
                        search_input.send_keys(Keys.RETURN)
                    
                    time.sleep(self.delay * 3)
                
            except:
                pass
            
            print("Обрабатываем результаты поиска...")
            page_num = 1
            
            while len(articles) < max_results:
                print(f"\nСтраница {page_num}...")
                
                page_articles = self.extract_articles_from_results_page()
                print(f"Найдено статей на странице: {len(page_articles)}")
                
                for i, article_info in enumerate(page_articles, 1):
                    if len(articles) >= max_results:
                        break
                    
                    try:
                        print(f"\nОбработка статьи {i} из {len(page_articles)}...")
                        detailed_info = self.get_article_details(article_info['url'])
                        if detailed_info and detailed_info['title']:
                            articles.append(detailed_info)
                            print(f"  ✓ Добавлена: {detailed_info['title'][:80]}...")
                        else:
                            print("  ✗ Не удалось получить информацию")
                    except Exception as e:
                        print(f"  ✗ Ошибка при обработке статьи: {e}")
                        continue
                
                if len(articles) < max_results and self.go_to_next_page():
                    page_num += 1
                    time.sleep(self.delay * 2)
                else:
                    break
            
            print(f"\nВсего найдено статей: {len(articles)}")
            
        except Exception as e:
            print(f"Ошибка при поиске: {e}")
            import traceback
            traceback.print_exc()
        
        return articles
    
    def extract_articles_from_results_page(self):
        articles = []
        
        try:
            time.sleep(self.delay)
            
            article_links = self.driver.find_elements(
                By.XPATH, "//a[contains(@href, 'item.asp?id=')]"
            )
            
            print(f"Всего ссылок на статьи: {len(article_links)}")
            
            filtered_links = []
            for link in article_links:
                try:
                    title = link.text.strip()
                    
                    if (len(title) < 10 or 
                        title.isdigit() or
                        'elibrary id:' in title.lower() or
                        'edn:' in title.lower() or
                        'id:' in title.lower() or
                        title in ['Подробнее', 'читать', 'скачать', 'Смотреть', 'читать дальше'] or
                        '#' in title or
                        title.startswith('http')):
                        continue
                    
                    href = link.get_attribute('href')
                    
                    if not href or 'id=' not in href:
                        continue
                    
                    filtered_links.append((title, href, link))
                    
                except:
                    continue
            
            print(f"Отфильтровано ссылок: {len(filtered_links)}")
            
            for title, href, link in filtered_links[:20]:
                try:
                    authors = ''
                    journal = ''
                    year = ''
                    
                    try:
                        row = link.find_element(By.XPATH, "./ancestor::tr[1]")
                        row_text = row.text
                        
                        authors = self.extract_authors_from_text(row_text)
                        journal, year = self.extract_journal_year_from_text(row_text)
                        
                    except:
                        pass
                    
                    articles.append({
                        'title': title,
                        'url': href,
                        'authors': authors,
                        'journal': journal,
                        'year': year
                    })
                    
                    print(f"  Найдена статья: {title[:60]}...")
                        
                except Exception as e:
                    continue
            
        except Exception as e:
            print(f"Ошибка при извлечении статей: {e}")
        
        return articles
    
    def extract_authors_from_text(self, text):
        pattern = r'([А-ЯЁ][а-яё]+\s+[А-ЯЁ]\.[А-ЯЁ]\.)'
        authors = re.findall(pattern, text)
        
        eng_pattern = r'([A-Z][a-z]+\s+[A-Z]\.\s*[A-Z]\.?)'
        eng_authors = re.findall(eng_pattern, text)
        authors.extend(eng_authors)
        
        return ', '.join(authors) if authors else ''
    
    def extract_journal_year_from_text(self, text):
        journal = ''
        year = ''
        
        year_match = re.search(r'\b(19|20)\d{2}\b', text)
        if year_match:
            year = year_match.group(0)
        
        if '//' in text:
            parts = text.split('//')
            if len(parts) > 1:
                journal_part = parts[1].strip()
                
                if year:
                    journal_part = journal_part.replace(year, '')
                
                journal_part = re.sub(r'[А-ЯЁ][а-яё]+\s+[А-ЯЁ]\.[А-ЯЁ]\.', '', journal_part)
                journal_part = re.sub(r'[A-Z][a-z]+\s+[A-Z]\.\s*[A-Z]\.?', '', journal_part)
                
                if ',' in journal_part:
                    journal = journal_part.split(',')[0].strip()
                else:
                    journal = journal_part.strip()
        
        return journal, year
    
    def get_article_details(self, article_url):
        try:
            print(f"  Загружаем страницу: {article_url}")
            
            self.driver.execute_script(f"window.open('{article_url}');")
            
            self.driver.switch_to.window(self.driver.window_handles[-1])
            time.sleep(self.delay * 2)
            
            self.wait.until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            details = self.parse_article_page()
            details['url'] = article_url
            
            self.driver.close()
            self.driver.switch_to.window(self.driver.window_handles[0])
            time.sleep(1)
            
            return details
            
        except Exception as e:
            print(f"  Ошибка при получении деталей: {e}")
            try:
                if len(self.driver.window_handles) > 1:
                    self.driver.close()
                self.driver.switch_to.window(self.driver.window_handles[0])
            except:
                pass
            
            return None
    
    def parse_article_page(self):
        details = {
            'title': '',
            'url': '',
            'authors': '',
            'journal': '',
            'year': '',
            'keywords': '',
            'abstract': '',
            'pages': '',
            'doi': '',
            'download_url': ''
        }
    
        try:
            soup = BeautifulSoup(self.driver.page_source, "html.parser")
    
            # ---------- ЗАГОЛОВОК ----------
            title_tag = soup.find("p", class_="bigtext")
            if title_tag:
                details["title"] = title_tag.get_text(strip=True)
    
            # ---------- АВТОРЫ ----------
            authors = []
            for span in soup.select("td div span b font"):
                text = span.get_text(strip=True)
                if text:
                    authors.append(text.replace("\xa0", " "))
            details["authors"] = ", ".join(authors)
    
            # ---------- ИСТОЧНИК / ГОД ----------
            meta_desc = soup.find("meta", {"name": "description"})
            if meta_desc:
                content = meta_desc.get("content", "")
                # пример: "Макаров Д.А., Шибанова А.Д. Теория и практика современной науки, 2021"
                year_match = re.search(r"\b(19|20)\d{2}\b", content)
                if year_match:
                    details["year"] = year_match.group()
    
                if "," in content:
                    parts = content.split(",")
                    if len(parts) >= 2:
                        details["journal"] = parts[-2].strip()
    
            # ---------- СТРАНИЦЫ ----------
            pages_td = soup.find("td", string=lambda t: t and "Страницы:" in t)
            if pages_td:
                pages_font = pages_td.find_next("font")
                if pages_font:
                    details["pages"] = pages_font.get_text(strip=True)
    
            # ---------- КЛЮЧЕВЫЕ СЛОВА ----------
            kw_td = soup.find("td", string=lambda t: t and "КЛЮЧЕВЫЕ СЛОВА:" in t)
            if kw_td:
                kws = [a.get_text(strip=True) for a in kw_td.find_all("a")]
                details["keywords"] = ", ".join(kws)
    
            # ---------- АННОТАЦИЯ ----------
            abstract_div = soup.find("div", id="abstract1")
            if abstract_div:
                details["abstract"] = abstract_div.get_text(" ", strip=True)
    
            # ---------- DOI ----------
            doi_td = soup.find("td", string=lambda t: t and "DOI:" in t)
            if doi_td:
                doi_font = doi_td.find_next("font")
                if doi_font:
                    details["doi"] = doi_font.get_text(strip=True)
    
            # ---------- PDF ----------
            pdf_link = soup.find("a", href=lambda h: h and "pdf" in h.lower())
            if pdf_link:
                details["download_url"] = urljoin(self.base_url, pdf_link["href"])
    
        except Exception as e:
            print("❌ Ошибка парсинга страницы:", e)
    
        return details
    
    def go_to_next_page(self):
        try:
            next_buttons = self.driver.find_elements(
                By.XPATH, 
                "//a[contains(text(), 'далее') or contains(text(), 'следующ') or contains(text(), 'next') or text()='→' or text()='»']"
            )
            
            for button in next_buttons:
                try:
                    if button.is_displayed() and button.is_enabled():
                        print("Найдена кнопка перехода, нажимаем...")
                        self.driver.execute_script("arguments[0].scrollIntoView(true);", button)
                        time.sleep(1)
                        button.click()
                        time.sleep(self.delay * 2)
                        return True
                except:
                    continue
            
            return False
            
        except Exception as e:
            print(f"Ошибка при переходе: {e}")
            return False
    
    def save_to_csv(self, articles, query):
        if not articles:
            print("Нет статей для сохранения")
            return
        
        desktop_path = os.path.join(os.path.expanduser('~'), 'Desktop')
        if os.path.exists(desktop_path):
            os.chdir(desktop_path)
        else:
            print(f"Рабочий стол не найден: {desktop_path}")
            print("Сохранение в текущую директорию")
        
        safe_query = re.sub(r'[^\w\s-]', '', query)[:30].replace(' ', '_')
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"elibrary_{safe_query}_{timestamp}.csv"
        
        fieldnames = [
            'title', 'url', 'authors', 'journal', 'year', 
            'keywords', 'abstract', 'pages', 'doi', 'download_url'
        ]
        
        try:
            with open(filename, 'w', newline='', encoding='utf-8-sig') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()
                
                for article in articles:
                    cleaned = {}
                    for key in fieldnames:
                        value = article.get(key, '')
                        if isinstance(value, str):
                            value = ' '.join(value.split())
                            value = value.replace('\n', ' ').replace('\r', '')
                        cleaned[key] = value
                    writer.writerow(cleaned)
            
            print(f"\n✓ Сохранено в: {filename}")
            print(f"✓ Статей: {len(articles)}")
            print(f"✓ Полный путь: {os.path.abspath(filename)}")
            
        except Exception as e:
            print(f"Ошибка сохранения: {e}")
    
    def print_results(self, articles):
        if not articles:
            print("\nСтатьи не найдены")
            return
        
        print(f"\n{'='*80}")
        print(f"НАЙДЕНО СТАТЕЙ: {len(articles)}")
        print(f"{'='*80}")
        
        for i, article in enumerate(articles, 1):
            print(f"\n{i}. {article.get('title', 'Нет заголовка')[:100]}...")
            if article.get('authors'):
                print(f"   Авторы: {article['authors']}")
            if article.get('journal'):
                print(f"   Журнал: {article['journal'][:80]}...")
            if article.get('year'):
                print(f"   Год: {article['year']}")
            if article.get('keywords'):
                print(f"   Ключевые слова: {article['keywords'][:100]}...")
            if article.get('abstract'):
                print(f"   Аннотация: {article['abstract'][:150]}...")
            if article.get('pages'):
                print(f"   Страницы: {article['pages']}")
            if article.get('doi'):
                print(f"   DOI: {article['doi']}")
            print(f"   Ссылка: {article['url']}")
            if article.get('download_url'):
                print(f"   Полный текст: {article['download_url']}")
            print("-" * 40)
    
    def close(self):
        try:
            self.driver.quit()
            print("\nБраузер закрыт")
        except:
            pass


def main():
    print("="*60)
    print("ПАРСЕР eLIBRARY.RU ПАРСИНГ ПОЛЕЙ")
    print("="*60)
    
    HEADLESS = False
    DELAY = 3
    MAX_RESULTS = 5
    
    # Запрос
    query = input("\nВведите тему для поиска: ").strip()
    if not query:
        print("Ошибка: запрос не может быть пустым!")
        return
    
    print("\nИнициализация...")
    parser = ElibrarySeleniumParser(headless=HEADLESS, delay=DELAY)
    
    try:
        print(f"\nНачинаем поиск по запросу: '{query}'")
        print("Это может занять некоторое время...")
        
        articles = parser.search_articles(query, max_results=MAX_RESULTS)
        
        if articles:
            parser.print_results(articles)
            
            save = input(f"\nСохранить {len(articles)} статей в CSV? (y/n): ").strip().lower()
            if save == 'y':
                parser.save_to_csv(articles, query)
            else:
                print("Сохранение отменено")
        else:
            print("\nСтатьи не найдены!")
            
    except KeyboardInterrupt:
        print("\n\nПарсинг прерван пользователем")
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()
    finally:
        parser.close()


if __name__ == "__main__":
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        print("Установите BeautifulSoup: pip install beautifulsoup4")
        exit(1)
    
    main()