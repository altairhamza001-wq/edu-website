#!/usr/bin/env python3
"""Модуль мониторинга: выгружает реальный журнал активности Nextcloud
(таблица oc_activity в SQLite) в CSV для анализа в Google Sheets.
Запуск: python3 monitor_nextcloud.py <activity_raw.csv | owncloud.db> out_dir
"""
import csv, sqlite3, sys, datetime as dt, collections, pathlib, json
db, out = sys.argv[1], pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
if db.endswith(".csv"):  # выгрузка из PostgreSQL (tools/mac/monitor_export.command)
    rd = csv.reader(open(db, encoding="utf-8")); next(rd)
    rows = [(int(r[0]), r[1], r[2], r[3], r[4]) for r in rd if r]
else:                    # SQLite-установка Nextcloud
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    rows = con.execute("select timestamp,user,type,subject,file from oc_activity "
                       "where subject like '%_self' or type not like 'file_%' order by timestamp").fetchall()
with open(out/"nextcloud_activity_log.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(["Дата_время","Пользователь","Тип_события","Событие","Файл"])
    for ts,u,t,s,fl in rows:
        w.writerow([dt.datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M"),u,t,s,fl])
agg=collections.Counter((dt.datetime.fromtimestamp(ts).strftime("%Y-%m-%d"),u,t) for ts,u,t,_,_ in rows)
with open(out/"nextcloud_activity_summary.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(["Дата","Пользователь","Тип_события","Количество"])
    for (d,u,t),n in sorted(agg.items()): w.writerow([d,u,t,n])
by_type=collections.Counter(t for _,_,t,_,_ in rows)
json.dump({"generated":dt.datetime.now().isoformat(timespec="minutes"),"events":len(rows),
           "by_type":by_type}, open(out/"nextcloud_activity.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
print(f"Событий: {len(rows)}; по типам: {dict(by_type)}")
