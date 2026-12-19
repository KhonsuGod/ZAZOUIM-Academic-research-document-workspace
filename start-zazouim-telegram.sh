#!/usr/bin/env sh
set -eu
export ZAZOUIM_TELEGRAM_BOT_TOKEN_FILE="${ZAZOUIM_TELEGRAM_BOT_TOKEN_FILE:-$HOME/Downloads/zazouim-bot.txt}"
if [ "$#" -gt 0 ]; then export ZAZOUIM_TELEGRAM_ADMIN_IDS="$1"; fi
python3 -m zazouim telegram
