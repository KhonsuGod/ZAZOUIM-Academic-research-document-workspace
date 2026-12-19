param(
    [string]$TokenFile = "$env:USERPROFILE\Downloads\zazouim-bot.txt",
    [string]$AdminIds = ""
)

$env:ZAZOUIM_TELEGRAM_BOT_TOKEN_FILE = $TokenFile
if ($AdminIds) { $env:ZAZOUIM_TELEGRAM_ADMIN_IDS = $AdminIds }
python -m zazouim telegram
