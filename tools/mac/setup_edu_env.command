#!/bin/bash
# Развёртывание мини-облачной образовательной среды в Nextcloud (Docker).
# Лог: setup_log.txt, учётные данные студентов: students_credentials.txt (в git не попадают).
export PATH="$PATH:/usr/local/bin:/opt/homebrew/bin:$HOME/.docker/bin:/Applications/Docker.app/Contents/Resources/bin"
D="$(cd "$(dirname "$0")" && pwd)"; REPO="$(cd "$D/../.." && pwd)"
SRC="$HOME/NextcloudData/data/alta/files/Облачные_технологии"
NC=nextcloud; DB=nextcloud-db
occ(){ docker exec -u www-data "$NC" php occ "$@"; }
exec > >(tee "$D/setup_log.txt") 2>&1
echo "== 1. Запуск базы данных"
docker start "$DB"
for i in $(seq 1 30); do occ status >/dev/null 2>&1 && break; sleep 2; done
occ status
ADMIN=$(occ group:list --output=json | python3 -c 'import json,sys;print(json.load(sys.stdin).get("admin",[""])[0])')
echo "Администратор: $ADMIN"
echo "== 2. Копирование материалов курса"
docker cp "$SRC" "$NC:/var/www/html/data/$ADMIN/files/"
docker exec "$NC" chown -R www-data:www-data "/var/www/html/data/$ADMIN/files/Облачные_технологии"
occ files:scan --path="/$ADMIN/files/Облачные_технологии"
echo "== 3. Группа и учётные записи студентов"
occ group:add students 2>/dev/null; occ group:add teachers 2>/dev/null
occ group:adduser teachers "$ADMIN"
CRED="$D/students_credentials.txt"; [ -f "$CRED" ] || echo "login;password" > "$CRED"
for i in $(seq -w 1 12); do
  U="student$i"
  if occ user:info "$U" >/dev/null 2>&1; then echo "$U уже есть"; else
    P="Edu-$(openssl rand -hex 4)"
    OC_PASS="$P" docker exec -e OC_PASS -u www-data "$NC" php occ user:add --password-from-env --display-name="Студент $i" --group=students "$U" && echo "$U;$P" >> "$CRED"
  fi
done
occ group:list --output=json | python3 -c 'import json,sys;d=json.load(sys.stdin);print({k:len(v) for k,v in d.items()})'
echo "== 4. Уведомления студентам"
for i in $(seq -w 1 12); do
  occ notification:generate -l "Материалы курса «Облачные технологии» доступны в папке Облачные_технологии. Срок сдачи ЛР1 — через неделю." "student$i" "Новые материалы курса" >/dev/null && echo "уведомление → student$i"
done
occ notification:generate -l "Среда развёрнута: 12 студентов, группа students. Откройте общий доступ к папке группе students." "$ADMIN" "Мини-облачная среда готова"
echo "== 5. Выгрузка журнала активности (мониторинг)"
docker exec "$DB" sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "\copy (select timestamp,\"user\",type,subject,file from oc_activity order by timestamp) to stdout with csv header"' > "$D/activity_raw.csv"
wc -l "$D/activity_raw.csv"
occ app:list --enabled --output=json | python3 -c 'import json,sys;print(sorted(json.load(sys.stdin)["enabled"]))'
echo "== ГОТОВО"
