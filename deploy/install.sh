#!/usr/bin/env bash
# Установка и обновление сайта туров на сервере, где работает BERIMO (порты 80/443 держит Caddy Aynes).
# Своих портов наружу нет: контейнер voyz-tours стоит в сети voyz_edge, домен подключает прокси Aynes
# (репозиторий finance-saas, D-306, docs/DEPLOY.md, раздел 12).
#
#   git clone https://github.com/volgintb-arch/voyz-travel-site.git /opt/voyz-tours-src
#   bash /opt/voyz-tours-src/deploy/install.sh              # первый раз спросит ключ бота
#   git -C /opt/voyz-tours-src pull --ff-only && bash /opt/voyz-tours-src/deploy/install.sh   # обновить
#   ASK_TOKEN=yes bash /opt/voyz-tours-src/deploy/install.sh   # сменить бота или чат
set -euo pipefail
cd "$(dirname "$0")/.."
APP=/opt/voyz-tours NET=${VOYZ_EDGE_NETWORK:-voyz_edge} NAME=voyz-tours
die() { echo "ОШИБКА: $*" >&2; exit 1; }
[ "$(id -u)" = 0 ] || die "запустите от root"

echo "→ Сборка"
docker image inspect "$NAME:latest" >/dev/null 2>&1 && docker tag "$NAME:latest" "$NAME:previous"
docker build -q -f server/Dockerfile -t "$NAME:latest" . >/dev/null

# ---- ключ бота и чат: только на сервере, в репозиторий не попадают ----
umask 077; mkdir -p "$APP"
if [ ! -f "$APP/.env" ] || [ "${ASK_TOKEN:-}" = yes ]; then
  read -rsp "Ключ бота от BotFather (на экране не виден): " TOKEN; echo
  [[ "$TOKEN" =~ ^[0-9]+:[A-Za-z0-9_-]{30,}$ ]] || die "это не похоже на ключ бота"
  printf 'BOT_TOKEN=%s\n' "$TOKEN" > "$APP/.env.new"
  CHAT=$(docker run --rm --env-file "$APP/.env.new" "$NAME:latest" node server.js find-chat) || { rm -f "$APP/.env.new"; die "чат не найден"; }
  read -rp "Присылать заявки в этот чат? [да/нет] " OK
  case "$OK" in да|Да|ДА|y|yes) ;; *) rm -f "$APP/.env.new"; die "отменено: нажмите «Старт» у бота в нужном чате и повторите" ;; esac
  printf 'CHAT_ID=%s\n' "$CHAT" >> "$APP/.env.new"; mv "$APP/.env.new" "$APP/.env"
fi

docker network inspect "$NET" >/dev/null 2>&1 || docker network create --driver bridge "$NET" >/dev/null
start() {
  docker rm -f "$NAME" >/dev/null 2>&1 || true
  docker run -d --name "$NAME" --restart unless-stopped --network "$NET" --env-file "$APP/.env" \
    --read-only --cap-drop ALL --security-opt no-new-privileges:true --memory 128m --cpus 0.5 --pids-limit 100 \
    --log-opt max-size=5m --log-opt max-file=2 "$1" >/dev/null
  for _ in 1 2 3 4 5 6 7 8 9 10; do
    docker exec "$NAME" wget -qO /dev/null http://127.0.0.1:3000/ 2>/dev/null && return 0
    sleep 1
  done
  return 1
}
echo "→ Запуск"
if ! start "$NAME:latest"; then
  docker logs --tail 30 "$NAME" >&2 || true
  if docker image inspect "$NAME:previous" >/dev/null 2>&1 && start "$NAME:previous"; then die "новая версия не ответила, работает прежняя"; fi
  die "контейнер не отвечает"
fi
echo "Готово: контейнер $NAME отвечает."
