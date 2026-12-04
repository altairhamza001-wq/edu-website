#!/bin/bash
# Модуль мониторинга: выгрузка журнала активности Nextcloud (PostgreSQL) в CSV
# и пересчёт сводок для сайта/Google Sheets. Запускать по расписанию или вручную.
export PATH="$PATH:/usr/local/bin:/opt/homebrew/bin:$HOME/.docker/bin:/Applications/Docker.app/Contents/Resources/bin"
D="$(cd "$(dirname "$0")" && pwd)"; REPO="$(cd "$D/../.." && pwd)"
occ(){ docker exec -u www-data nextcloud php occ "$@"; }
DBU=$(occ config:system:get dbuser); DBN=$(occ config:system:get dbname); PFX=$(occ config:system:get dbtableprefix)
echo "db=$DBN user=$DBU prefix=$PFX"
Q="\\copy (select timestamp,\"user\",type,subject,file from ${PFX:-oc_}activity where subject like '%_self' or type not like 'file_%' order by timestamp) to stdout with csv header"
docker exec nextcloud-db psql -U "$DBU" -d "$DBN" -c "$Q" > "$D/activity_raw.csv"
docker exec nextcloud-db psql -U "$DBU" -d "$DBN" -At -c "select uid from ${PFX:-oc_}users order by uid" > "$D/users.txt"
wc -l "$D/activity_raw.csv" "$D/users.txt"
echo "== ГОТОВО"
