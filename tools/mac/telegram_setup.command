#!/bin/bash
# Настройка и запуск Telegram-бота уведомлений (контейнер edu-telegram-bot).
# Токен вводите сами; он сохраняется только в telegram_bot/.env (не попадает в git и в лог).
export PATH="$PATH:/usr/local/bin:/opt/homebrew/bin:$HOME/.docker/bin:/Applications/Docker.app/Contents/Resources/bin"
D="$(cd "$(dirname "$0")" && pwd)"; B="$(cd "$D/../../telegram_bot" && pwd)"; LOG="$D/telegram_setup_log.txt"
say(){ echo "$@" | tee -a "$LOG"; }
: > "$LOG"
api(){ curl -s --max-time 20 "https://api.telegram.org/bot${TOKEN}/$1"; }
jget(){ python3 -c "import json,sys;d=json.load(sys.stdin);print($1)"; }

say "== 1. Токен бота"
if [ -f "$B/.env" ] && grep -q '^TELEGRAM_TOKEN=.' "$B/.env"; then
  TOKEN=$(grep '^TELEGRAM_TOKEN=' "$B/.env" | cut -d= -f2-); say "токен уже сохранён в telegram_bot/.env"
else
  echo "Вставьте токен от @BotFather (символы не отображаются) и нажмите Enter:"
  read -rs TOKEN; echo
fi
NAME=$(api getMe | jget 'd["result"]["username"] if d.get("ok") else ""' 2>/dev/null)
[ -z "$NAME" ] && { say "!! Telegram не принял токен. Запустите скрипт ещё раз."; rm -f "$B/.env"; read -n1 -p "Enter — закрыть"; exit 1; }
api deleteWebhook >/dev/null   # на случай, если у бота был webhook: иначе getUpdates пуст
say "бот: @$NAME"
umask 077; printf 'TELEGRAM_TOKEN=%s\n' "$TOKEN" > "$B/.env"   # сохраняем сразу: повторно вводить не нужно

say "== 2. Чаты"
echo
echo "Сделайте в Telegram:"
echo "  1) Откройте чат группы → название → «Добавить участника» → @$NAME"
echo "  2) Напишите в группе:  /start@$NAME"
echo "  3) Для уведомлений о сданных отчётах напишите боту в личку:  /start"
echo "Скрипт ждёт сообщение в группе до 3 минут…"
GROUP=$(grep '^GROUP_CHAT_ID=' "$B/.env.chats" 2>/dev/null | cut -d= -f2); TEACH=$(grep '^TEACHER_CHAT_ID=' "$B/.env.chats" 2>/dev/null | cut -d= -f2)
[ -n "$GROUP" ] && echo "Чаты уже известны с прошлого запуска."
for i in $(seq 1 36); do
  [ -n "$GROUP" ] && [ -f "$B/.env.chats" ] && { CHATS="$GROUP	group	(сохранён)"; break; }
  CHATS=$(api getUpdates | python3 -c '
import json,sys
d=json.load(sys.stdin); seen={}
for u in d.get("result",[]):
    for k in ("message","my_chat_member","channel_post"):
        c=(u.get(k) or {}).get("chat")
        if c: seen[c["id"]]=(c["type"], c.get("title") or c.get("first_name",""))
for i,(t,n) in seen.items(): print(f"{i}\t{t}\t{n}")')
  GROUP=$(echo "$CHATS" | awk -F'\t' '$2=="group"||$2=="supergroup"{print $1}' | tail -1)
  TEACH=$(echo "$CHATS" | awk -F'\t' '$2=="private"{print $1}' | tail -1)
  if [ -n "$GROUP" ]; then
    [ -z "$TEACH" ] && [ "$i" -lt 36 ] && [ -z "$WAITED_PM" ] && { echo "Группа найдена. Жду ещё 30 с личного /start (можно пропустить)…"; WAITED_PM=1; sleep 30; continue; }
    break
  fi
  sleep 5
done
say "найдены чаты:"; echo "$CHATS" | sed 's/^/   /' | tee -a "$LOG"
[ -z "$GROUP" ] && { say "!! Групповой чат не найден за 3 минуты. Проверьте, что бот добавлен в группу и в ней написано /start@$NAME, и запустите скрипт снова (токен уже сохранён)."; read -n1 -p "Enter — закрыть"; exit 1; }
printf 'GROUP_CHAT_ID=%s\nTEACHER_CHAT_ID=%s\n' "$GROUP" "$TEACH" > "$B/.env.chats"
say "чат группы: $GROUP · чат преподавателя: ${TEACH:-не задан}"

say "== 3. Подключение к базе Nextcloud"
occ(){ docker exec -u www-data nextcloud php occ "$@"; }
if ! docker info >/dev/null 2>&1; then
  say "Docker не запущен — запускаю Docker Desktop…"
  open -a Docker 2>/dev/null || open -a "Docker Desktop" 2>/dev/null || open -a OrbStack 2>/dev/null
  for i in $(seq 1 60); do docker info >/dev/null 2>&1 && break; sleep 3; done
fi
docker info >/dev/null 2>&1 || { say "!! Docker так и не запустился. Откройте Docker Desktop вручную и запустите скрипт снова."; read -n1 -p "Enter — закрыть"; exit 1; }
docker start nextcloud-db nextcloud >/dev/null
for i in $(seq 1 30); do occ status >/dev/null 2>&1 && break; sleep 2; done
NET=$(docker inspect nextcloud-db --format '{{range $k,$v := .NetworkSettings.Networks}}{{$k}} {{end}}' | awk '{print $1}')
DBHOST=$(occ config:system:get dbhost | cut -d: -f1)
say "сеть: $NET · хост БД: $DBHOST"
DBN=$(occ config:system:get dbname); DBU=$(occ config:system:get dbuser); DBP=$(occ config:system:get dbpassword)
[ -z "$NET" ] || [ -z "$DBU" ] || [ -z "$DBP" ] && { say "!! Не удалось прочитать настройки базы Nextcloud."; read -n1 -p "Enter — закрыть"; exit 1; }
umask 077
cat > "$B/.env" <<ENV
TELEGRAM_TOKEN=$TOKEN
GROUP_CHAT_ID=$GROUP
TEACHER_CHAT_ID=$TEACH
DB_HOST=${DBHOST:-nextcloud-db}
DB_NAME=$DBN
DB_USER=$DBU
DB_PASSWORD=$DBP
NC_OWNER=admin
POLL_SECONDS=60
REMIND_HOUR=10
REMIND_DAYS_BEFORE=1
ENV
say "настройки записаны в telegram_bot/.env"

say "== 4. Сборка и запуск контейнера"
docker rm -f edu-telegram-bot >/dev/null 2>&1
docker build -q -t edu-telegram-bot "$B" >/dev/null || { say "!! Сборка образа не удалась"; read -n1 -p "Enter — закрыть"; exit 1; }
docker run -d --name edu-telegram-bot --restart unless-stopped --network "$NET" \
  --env-file "$B/.env" -v "$B/deadlines.json:/app/deadlines.json:ro" -v edu_bot_data:/data \
  edu-telegram-bot | tee -a "$LOG"

say "== 5. Тестовое сообщение"
docker run --rm --env-file "$B/.env" edu-telegram-bot python /app/bot.py --test && say "тест: отправлено" || say "!! тест не прошёл"
sleep 5; docker logs --tail 5 edu-telegram-bot 2>&1 | tee -a "$LOG"
docker ps --filter name=edu-telegram-bot --format '{{.Names}} {{.Status}}' | tee -a "$LOG"
say "== ГОТОВО"
read -n1 -p "Enter — закрыть"
