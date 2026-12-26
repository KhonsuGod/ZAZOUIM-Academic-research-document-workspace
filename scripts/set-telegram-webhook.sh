#!/usr/bin/env bash
set -euo pipefail

webhook_url="${1:?Usage: ./scripts/set-telegram-webhook.sh WEBHOOK_URL SECRET}"
secret="${2:?Usage: ./scripts/set-telegram-webhook.sh WEBHOOK_URL SECRET}"
: "${TELEGRAM_BOT_TOKEN:?Set TELEGRAM_BOT_TOKEN in the environment}"

response="$(curl -fsS -X POST "https://api.telegram.org/bot${TELEGRAM_BOT_TOKEN}/setWebhook" \
  -H 'Content-Type: application/json' \
  -d "{\"url\":\"${webhook_url}\",\"secret_token\":\"${secret}\",\"allowed_updates\":[\"message\"]}")"

case "$response" in
  *'"ok":true'*) echo "Telegram webhook configured: ${webhook_url}" ;;
  *) echo "Telegram menolak konfigurasi webhook." >&2; exit 1 ;;
esac
