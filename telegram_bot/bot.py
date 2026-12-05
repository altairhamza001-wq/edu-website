#!/usr/bin/env python3
"""Telegram-бот уведомлений мини-облачной образовательной среды.

Только присылает уведомления (на сообщения не отвечает):
  • новый материал в 01_Лекции / 02_Лабораторные → чат группы;
  • сдан отчёт в 03_Отчёты_студентов → чат преподавателя (если задан);
  • напоминание о сроке сдачи за N дней и в день срока → чат группы.
Источник событий — журнал активности Nextcloud (таблица oc_activity в PostgreSQL).
Настройки — переменные окружения (файл .env), сроки — deadlines.json.
"""
import datetime as dt
import html
import json
import os
import pathlib
import sys
import time
import urllib.parse
import urllib.request

E = os.environ.get
TOKEN = E("TELEGRAM_TOKEN", "")
GROUP_CHAT = E("GROUP_CHAT_ID", "")
TEACHER_CHAT = E("TEACHER_CHAT_ID", "")
OWNER = E("NC_OWNER", "admin")                 # владелец папки курса в Nextcloud
COURSE = E("COURSE_FOLDER", "Облачные_технологии")
POLL = int(E("POLL_SECONDS", "60"))
REMIND_HOUR = int(E("REMIND_HOUR", "10"))
REMIND_DAYS = [int(x) for x in E("REMIND_DAYS_BEFORE", "1").split(",") if x.strip()]
DATA = pathlib.Path(E("DATA_DIR", "/data"))
STATE = DATA / "state.json"
DEADLINES = pathlib.Path(E("DEADLINES_FILE", "/app/deadlines.json"))

MATERIAL_DIRS = {"01_Лекции": "📚 Новая лекция", "02_Лабораторные": "🧪 Новое задание"}
REPORTS_DIR = "03_Отчёты_студентов"


def log(*a):
    print(dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), *a, flush=True)


# ---------- Telegram ----------
def send(chat_id, text, dry=False):
    if not chat_id:
        return False
    if dry or not TOKEN:
        log(f"[DRY → {chat_id}]", text.replace("\n", " | "))
        return True
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    body = urllib.parse.urlencode({"chat_id": chat_id, "text": text, "parse_mode": "HTML",
                                   "disable_web_page_preview": "true"}).encode()
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, data=body, timeout=20) as r:
                ok = json.load(r).get("ok", False)
                if ok:
                    return True
        except Exception as e:  # сеть, 429, 5xx — повторяем
            log("Telegram error:", type(e).__name__, str(e)[:120])
        time.sleep(5 * (attempt + 1))
    return False


# ---------- состояние ----------
def load_state():
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_state(s):
    DATA.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(STATE)


# ---------- разбор событий ----------
def classify(ev):
    """ev = (activity_id, user, subject, file). Возвращает (куда, текст) или None."""
    _id, user, subject, path = ev
    if not path or "." not in path.rsplit("/", 1)[-1]:
        return None                                 # папка, а не файл
    prefix = f"/{COURSE}/"
    if not path.startswith(prefix):
        return None
    rest = path[len(prefix):]
    folder, _, name = rest.partition("/")
    if not name or "/" in name:
        return None                                 # только файлы прямо в разделе
    if name.startswith(".") or name.startswith("~"):
        return None                                 # временные файлы редакторов
    title = html.escape(name.rsplit(".", 1)[0].replace("_", " "))
    where = html.escape(f"{COURSE} › {folder}")
    if folder in MATERIAL_DIRS and subject in ("created_self", "created_by"):
        return ("group", f"{MATERIAL_DIRS[folder]}: <b>{title}</b>\nNextcloud → {where}")
    if folder == REPORTS_DIR and subject == "created_by" and not name.startswith("Шаблон"):
        return ("teacher", f"📥 Сдан отчёт: <b>{title}</b>\nСтудент: {html.escape(user)}\nNextcloud → {where}")
    return None


def fetch_events(conn, after_id):
    q = ("SELECT activity_id, \"user\", subject, file FROM oc_activity "
         "WHERE activity_id > %s AND affecteduser = %s AND type = 'file_created' "
         "ORDER BY activity_id LIMIT 200")
    with conn.cursor() as cur:
        cur.execute(q, (after_id, OWNER))
        return cur.fetchall()


def max_id(conn):
    with conn.cursor() as cur:
        cur.execute("SELECT COALESCE(MAX(activity_id), 0) FROM oc_activity")
        return cur.fetchone()[0]


# ---------- сроки сдачи ----------
def due_reminders(today, now_hour, deadlines, sent):
    """Возвращает список (ключ, текст) напоминаний, которые пора отправить."""
    out = []
    if now_hour < REMIND_HOUR:
        return out
    for d in deadlines:
        try:
            due = dt.date.fromisoformat(d["due"])
        except Exception:
            continue
        left = (due - today).days
        if left in REMIND_DAYS or left == 0:
            key = f"{d['title']}|{d['due']}|{left}"
            if key in sent:
                continue
            what = html.escape(d["title"])
            where = html.escape(d.get("where", REPORTS_DIR))
            when = "сегодня" if left == 0 else ("завтра" if left == 1 else f"через {left} дн.")
            out.append((key, f"⏰ Срок сдачи <b>{what}</b> — {when}, {due.strftime('%d.%m.%Y')}\n"
                             f"Сдавать в папку {where} в Nextcloud."))
    return out


def load_deadlines():
    try:
        return json.loads(DEADLINES.read_text(encoding="utf-8"))
    except Exception as e:
        log("deadlines.json не прочитан:", e)
        return []


# ---------- основной цикл ----------
def connect():
    import psycopg
    return psycopg.connect(host=E("DB_HOST", "nextcloud-db"), port=int(E("DB_PORT", "5432")),
                           dbname=E("DB_NAME", "nextcloud"), user=E("DB_USER", ""),
                           password=E("DB_PASSWORD", ""), autocommit=True, connect_timeout=10)


def tick(conn, state, dry=False):
    if "last_id" not in state:                      # первый запуск: старые события не рассылаем
        state["last_id"] = max_id(conn)
        log("Первый запуск, начинаю с activity_id", state["last_id"])
    for ev in fetch_events(conn, state["last_id"]):
        msg = classify(ev)
        if msg:
            chat = GROUP_CHAT if msg[0] == "group" else TEACHER_CHAT
            if chat and not send(chat, msg[1], dry):
                return                               # не дошло — повторим со следующей проверкой
            log("Событие", ev[0], "→", msg[0] if chat else "(чат не задан)")
        state["last_id"] = ev[0]
        save_state(state)
    now = dt.datetime.now()
    sent = state.setdefault("reminders_sent", [])
    for key, text in due_reminders(now.date(), now.hour, load_deadlines(), sent):
        if send(GROUP_CHAT, text, dry):
            sent.append(key)
            save_state(state)
            log("Напоминание:", key)


def main():
    if "--test" in sys.argv:                         # пробное сообщение и выход
        ok = send(GROUP_CHAT, "✅ Бот уведомлений курса «Облачные технологии» подключён.\n"
                              "Сюда будут приходить новые материалы и напоминания о сроках сдачи.")
        if TEACHER_CHAT and TEACHER_CHAT != GROUP_CHAT:
            ok = send(TEACHER_CHAT, "✅ Сюда будут приходить уведомления о сданных отчётах.") and ok
        sys.exit(0 if ok else 1)
    if not TOKEN or not GROUP_CHAT:
        log("Нет TELEGRAM_TOKEN или GROUP_CHAT_ID — запустите настройку заново.")
        sys.exit(2)
    state = load_state()
    log("Бот запущен: опрос каждые", POLL, "с, владелец папки", OWNER)
    conn = None
    while True:
        try:
            if conn is None or conn.closed:
                conn = connect()
            tick(conn, state)
        except Exception as e:
            log("Ошибка:", type(e).__name__, str(e)[:200])
            try:
                conn and conn.close()
            except Exception:
                pass
            conn = None
        time.sleep(POLL)


if __name__ == "__main__":
    main()
