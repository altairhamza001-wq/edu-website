#!/bin/bash
# Убирает лишний файл журнала из коммита, подтягивает изменения с GitHub и публикует
D="$(cd "$(dirname "$0")" && pwd)"; cd "$D/../.."
exec > >(tee "$D/publish_log.txt") 2>&1
echo "== 1. Убираю журнал активности из коммита"
git rm --cached -q tools/nextcloud_activity_log.csv 2>/dev/null
git add .gitignore
git commit -q --amend --no-edit && git show --stat --oneline HEAD | tail -3
echo "== 2. Подтягиваю изменения с GitHub (rebase)"
git fetch origin
if ! git rebase origin/main; then
  for f in $(git diff --name-only --diff-filter=U); do
    echo "конфликт: $f → оставляю новую версию"
    git checkout --theirs -- "$f" && git add -- "$f"
  done
  GIT_EDITOR=true git rebase --continue || { echo "== REBASE FAILED"; git rebase --abort; exit 1; }
fi
echo "== 3. Публикация"
git push origin main && echo "== PUSH OK" || echo "== PUSH FAILED"
git log --oneline -5
git status --short | head
