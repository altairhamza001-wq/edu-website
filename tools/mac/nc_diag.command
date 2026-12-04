#!/bin/bash
# Диагностика контейнера Nextcloud (результат пишется в nc_diag.txt рядом)
export PATH="$PATH:/usr/local/bin:/opt/homebrew/bin:$HOME/.docker/bin:/Applications/Docker.app/Contents/Resources/bin:$HOME/.orbstack/bin"
OUT="$(dirname "$0")/nc_diag.txt"
{
echo "== docker ps"; docker ps -a --format '{{.Names}}|{{.Image}}|{{.Status}}|{{.Ports}}|{{.Mounts}}'
C=$(docker ps --format '{{.Names}} {{.Ports}}' | grep 8080 | awk '{print $1}' | head -1)
echo "== container: $C"
echo "== logs"; docker logs --tail 40 "$C" 2>&1
echo "== occ status"; docker exec -u www-data "$C" php occ status 2>&1 | head -30
echo "== perms"; docker exec "$C" ls -ld /var/www/html /var/www/html/config /var/www/html/data /var/www/html/config/config.php 2>&1
docker exec "$C" id www-data 2>&1
} > "$OUT" 2>&1
echo "Готово: $OUT"
