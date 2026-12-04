#!/bin/bash
# Публикация сайта курса: commit + push в main → GitHub Actions → GitHub Pages
D="$(cd "$(dirname "$0")" && pwd)"; cd "$D/../.."
exec > >(tee "$D/publish_log.txt") 2>&1
echo "== Мониторинг: свежая выгрузка журнала Nextcloud"
bash "$D/monitor_export.command"
if [ -s "$D/activity_raw.csv" ]; then
  python3 tools/monitor_nextcloud.py "$D/activity_raw.csv" data && mv -f data/nextcloud_activity_log.csv "$D/" 2>/dev/null
fi
echo "== Публикация"
git add -A
git -c user.name="$(git config user.name || echo altair)" commit -m "Семинар 15: мини-облачная образовательная среда (материалы, аналитика, инструкция)

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01WQpskVvr44vMM1uE8XoWoc"
git push origin main && echo "== PUSH OK" || echo "== PUSH FAILED"
git log --oneline -3
