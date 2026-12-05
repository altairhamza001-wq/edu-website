#!/usr/bin/env python3
"""Генерирует страницы сайта курса (GitHub Pages) с общим меню."""
import re, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
NAV = [("index.html", "Главная"), ("materials.html", "Материалы"), ("lessons.html", "Уроки"),
       ("analytics.html", "Аналитика"), ("guide.html", "Инструкция"), ("about.html", "О проекте")]
ACT = ' class="active"'
NC = "http://localhost:8080"
SHEET = "https://docs.google.com/spreadsheets/d/1Tqy1nKU4YArNdV4RUKbGcRB-jOwpMC0ICgL3k3qbifg/edit"
FOOT = ('<footer>\n    <p>Семинар 15 · Мини-облачная образовательная среда · '
        'Nextcloud + Google Sheets + GitHub Pages</p>\n  </footer>')


def nav(active):
    links = [f'      <a href="{h}"{ACT if h == active else ""}>{t}</a>' for h, t in NAV]
    return "<nav>\n" + "\n".join(links) + "\n    </nav>"


def page(fn, title, body, extra=""):
    return f'''<!DOCTYPE html>
<html lang="ru">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title} — Мини-облачная образовательная среда</title>
  <link rel="stylesheet" href="css/style.css">
</head>
<body>
  <header>
    {nav(fn)}
  </header>

  <main>
{body}
  </main>

  {FOOT}
{extra}</body>
</html>
'''


IDX = '''    <h1>Мини-облачная образовательная среда</h1>
    <p>Курс «Облачные технологии». Здесь собраны все сервисы среды: облачное хранилище с материалами,
      совместная работа над документами, мониторинг активности и аналитика успеваемости.</p>

    <section class="cards">
      <article class="card">
        <h2>☁️ Хранилище</h2>
        <p>Nextcloud (Docker): лекции, лабораторные, сдача отчётов. Доступ по группе <code>students</code>.</p>
        <a class="btn" href="materials.html">Материалы</a>
      </article>
      <article class="card">
        <h2>✍️ Совместная работа</h2>
        <p>Одновременное редактирование документов в Nextcloud Text, комментарии и история версий.</p>
        <a class="btn" href="guide.html#collab">Как работать</a>
      </article>
      <article class="card">
        <h2>📈 Мониторинг и аналитика</h2>
        <p>Журнал активности Nextcloud → CSV → Google Sheets: оценки, активность, графики, «Анализ данных».</p>
        <a class="btn" href="analytics.html">Дашборд</a>
      </article>
      <article class="card">
        <h2>🔔 Уведомления</h2>
        <p>Уведомления Nextcloud и Telegram-бот: новые материалы и напоминания о сроках сдачи.</p>
        <a class="btn" href="guide.html#notify">Подробнее</a>
      </article>
      <article class="card">
        <h2>🌐 Публикация</h2>
        <p>Этот сайт: GitHub Pages + GitHub Actions (проверка HTMLHint и автоматический деплой).</p>
        <a class="btn" href="about.html">Как устроено</a>
      </article>
    </section>'''

MAT = f'''    <h1>Учебные материалы</h1>
    <p>Все файлы лежат в облачном хранилище Nextcloud в папке <code>Облачные_технологии</code>.
      Адрес среды на компьютере преподавателя: <code>{NC}</code> (в аудитории — адрес сервера преподавателя).</p>

    <h2>Лекции</h2>
    <ol class="lessons">
      <li><strong>Введение в облачные технологии.</strong> NIST, IaaS/PaaS/SaaS, модели развёртывания.</li>
      <li><strong>Контейнеризация и Docker.</strong> Образ, контейнер, том, порт; запуск Nextcloud.</li>
      <li><strong>Облачное хранилище и совместная работа.</strong> Общий доступ, права, версии.</li>
      <li><strong>Мониторинг и аналитика.</strong> ThingSpeak, Google Sheets, журнал активности.</li>
    </ol>

    <h2>Лабораторные работы</h2>
    <table class="tbl">
      <thead><tr><th>№</th><th>Тема</th><th>Где сдавать</th><th>Баллы</th></tr></thead>
      <tbody>
        <tr><td>1</td><td>Работа с облачным хранилищем</td><td>03_Отчёты_студентов</td><td>10</td></tr>
        <tr><td>2</td><td>Совместное редактирование</td><td>04_Совместные_документы</td><td>10</td></tr>
        <tr><td>3</td><td>Мониторинг (ThingSpeak / Google Sheets)</td><td>03_Отчёты_студентов</td><td>10</td></tr>
        <tr><td>—</td><td>Итоговый тест</td><td>—</td><td>30</td></tr>
      </tbody>
    </table>

    <h2>Структура папки курса</h2>
    <table class="tbl">
      <thead><tr><th>Папка</th><th>Содержимое</th><th>Права студентов</th></tr></thead>
      <tbody>
        <tr><td>01_Лекции</td><td>Конспекты лекций (.md)</td><td>чтение</td></tr>
        <tr><td>02_Лабораторные</td><td>Задания</td><td>чтение</td></tr>
        <tr><td>03_Отчёты_студентов</td><td>Шаблон и сданные отчёты</td><td>чтение и запись</td></tr>
        <tr><td>04_Совместные_документы</td><td>Глоссарий, доска вопросов</td><td>чтение и запись</td></tr>
        <tr><td>05_Аналитика</td><td>Выгрузки мониторинга (CSV)</td><td>чтение</td></tr>
      </tbody>
    </table>
    <p>Таблица аналитики в Google Sheets: <a href="{SHEET}">открыть</a> (доступ выдаёт преподаватель).</p>'''

ANA = '''    <h1>Аналитика среды</h1>
    <p class="muted">Оценки и недельная активность — демонстрационные данные группы из 12 студентов
      (<code>tools/generate_demo_data.py</code>). Блок «Мониторинг Nextcloud» — реальные события из журнала
      сервера (<code>tools/monitor_nextcloud.py</code>).</p>

    <section class="cards kpis">
      <article class="card"><h2 id="k-avg">—</h2><p>средний итог, % от 60</p></article>
      <article class="card"><h2 id="k-act">—</h2><p>действий в среде за 6 недель</p></article>
      <article class="card"><h2 id="k-cor">—</h2><p>корреляция «активность — итог»</p></article>
      <article class="card"><h2 id="k-nc">—</h2><p>событий в журнале Nextcloud</p></article>
    </section>

    <h2>Итоговый балл студентов</h2>
    <div class="chart"><canvas id="c-grades"></canvas></div>
    <h2>Активность группы по неделям</h2>
    <div class="chart"><canvas id="c-weeks"></canvas></div>
    <h2>Активность и успеваемость</h2>
    <div class="chart"><canvas id="c-scatter"></canvas></div>
    <h2>Мониторинг Nextcloud: события по типам</h2>
    <div class="chart"><canvas id="c-nc"></canvas></div>'''

ANA_JS = '''  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
  <script src="js/analytics.js"></script>
'''

GUIDE = f'''    <h1>Инструкция для студентов</h1>

    <h2 id="login">1. Вход в среду</h2>
    <ol class="lessons">
      <li>Откройте адрес Nextcloud, который дал преподаватель (на его компьютере — <code>{NC}</code>).</li>
      <li>Введите логин (<code>student01</code> … <code>student12</code>) и выданный пароль.</li>
      <li>При первом входе смените пароль: аватар → <em>Настройки</em> → <em>Безопасность</em>.</li>
      <li>Мобильный и десктоп-клиент: <a href="https://nextcloud.com/install/">nextcloud.com/install</a>, адрес сервера тот же.</li>
    </ol>

    <h2 id="files">2. Материалы и сдача работ</h2>
    <ol class="lessons">
      <li>Приложение <em>Файлы</em> → папка <code>Облачные_технологии</code> (раздел «Общие со мной»).</li>
      <li>Лекции и задания читайте прямо в браузере (встроенный просмотр Markdown и PDF).</li>
      <li>Для сдачи скопируйте <code>Шаблон_отчёта.md</code> в <code>03_Отчёты_студентов</code> и назовите
        <code>ЛР№_Фамилия.md</code>. Скриншоты загружайте кнопкой «+ Новый» → «Загрузить файл».</li>
      <li>Не удаляйте и не переименовывайте чужие файлы — все действия видны в журнале активности.</li>
    </ol>

    <h2 id="collab">3. Совместное редактирование</h2>
    <ol class="lessons">
      <li>Откройте файл из <code>04_Совместные_документы</code> — редактор Text позволяет работать одновременно,
        правки одногруппников видны в реальном времени.</li>
      <li>Комментарии: «…» у файла → <em>Подробности</em> → вкладка <em>Комментарии</em>.</li>
      <li>История: вкладка <em>Версии</em> — можно посмотреть и восстановить предыдущее состояние.</li>
      <li>Альтернатива: Google Docs / Microsoft 365 по ссылке преподавателя.</li>
    </ol>

    <h2 id="notify">4. Уведомления</h2>
    <ul class="lessons">
      <li>Колокольчик вверху Nextcloud — новые материалы, сроки сдачи, файлы, которыми с вами поделились.</li>
      <li>Почтовые уведомления включаются в <em>Настройки</em> → <em>Уведомления</em>.</li>
      <li><strong>Telegram.</strong> Бот курса пишет в чат группы о новых лекциях и заданиях и напоминает
        о сроке сдачи накануне и в день срока (в 10:00). Чтобы получать сообщения, просто будьте в чате группы.</li>
    </ul>

    <h2 id="lab3">5. Мониторинг (ЛР 3)</h2>
    <ol class="lessons">
      <li>Создайте бесплатный канал на <a href="https://thingspeak.mathworks.com/">ThingSpeak</a> с полями
        <code>temperature</code> и <code>humidity</code>.</li>
      <li>Отправьте данные запросом <code>https://api.thingspeak.com/update?api_key=WRITE_KEY&amp;field1=22.5&amp;field2=40</code>.</li>
      <li>Экспортируйте CSV, импортируйте в Google Sheets, постройте график, нажмите «Анализ данных» (Explore).</li>
    </ol>

    <h2 id="faq">6. Частые вопросы</h2>
    <ul class="lessons">
      <li><strong>Удалил файл.</strong> <em>Файлы</em> → <em>Удалённые файлы</em> → «Восстановить».</li>
      <li><strong>Нет папки курса.</strong> Проверьте «Общие со мной»; если пусто — напишите преподавателю.</li>
      <li><strong>Забыл пароль.</strong> Пароль сбрасывает преподаватель (администратор среды).</li>
    </ul>'''

ABOUT = '''    <h1>О проекте</h1>
    <p>Итоговый проект семинара 15: мини-облачная образовательная среда на бесплатных сервисах.</p>

    <h2>Модули среды</h2>
    <table class="tbl">
      <thead><tr><th>Модуль</th><th>Инструмент</th><th>Функции</th></tr></thead>
      <tbody>
        <tr><td>Хранение данных</td><td>Nextcloud в Docker</td><td>Материалы курса, сдача отчётов, права по группе</td></tr>
        <tr><td>Совместная работа</td><td>Nextcloud Text, комментарии, версии</td><td>Одновременное редактирование</td></tr>
        <tr><td>Мониторинг</td><td>Журнал oc_activity → <code>monitor_nextcloud.py</code></td><td>Фиксация действий пользователей</td></tr>
        <tr><td>Аналитика</td><td>Google Sheets + дашборд Chart.js</td><td>Оценки, активность, корреляция</td></tr>
        <tr><td>Уведомления</td><td>Nextcloud Notifications + Telegram-бот</td><td>Новые материалы, сроки сдачи, сданные отчёты</td></tr>
        <tr><td>Публикация</td><td>GitHub Pages + Actions</td><td>Сайт курса, инструкция</td></tr>
      </tbody>
    </table>

    <h2>Как устроен конвейер публикации</h2>
    <ol class="lessons">
      <li>Преподаватель делает <code>git push</code> в ветку <code>main</code>.</li>
      <li>GitHub Actions запускает job <code>lint</code> — проверку HTML через HTMLHint.</li>
      <li>Если проверка прошла, запускается job <code>deploy</code>.</li>
      <li>Файлы публикуются в ветку <code>gh-pages</code>, откуда их раздаёт GitHub Pages.</li>
    </ol>'''

for fn, title, body, extra in [("index.html", "Главная", IDX, ""), ("materials.html", "Материалы", MAT, ""),
                               ("analytics.html", "Аналитика", ANA, ANA_JS), ("guide.html", "Инструкция", GUIDE, ""),
                               ("about.html", "О проекте", ABOUT, "")]:
    (ROOT / fn).write_text(page(fn, title, body, extra), encoding="utf-8")

les = ROOT / "lessons.html"
s = les.read_text(encoding="utf-8")
s = re.sub(r"<nav>.*?</nav>", nav("lessons.html"), s, flags=re.S)
s = re.sub(r"<footer>.*?</footer>", FOOT, s, flags=re.S)
les.write_text(s, encoding="utf-8")
print("ok")
