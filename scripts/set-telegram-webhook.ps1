param(
    [Parameter(Mandatory = $true)]
    [string]$WebhookUrl,
    [string]$Secret = $env:TELEGRAM_WEBHOOK_SECRET,
    [string]$Token = $env:TELEGRAM_BOT_TOKEN
)

if (-not $Token) { throw "TELEGRAM_BOT_TOKEN belum diisi di environment." }
if (-not $Secret) { throw "TELEGRAM_WEBHOOK_SECRET belum diisi di environment atau parameter." }

$body = @{
    url = $WebhookUrl
    secret_token = $Secret
    allowed_updates = @("message")
} | ConvertTo-Json -Compress

$result = Invoke-RestMethod -Method Post -Uri "https://api.telegram.org/bot$Token/setWebhook" -ContentType "application/json" -Body $body
if (-not $result.ok) { throw "Telegram menolak konfigurasi webhook." }
Write-Output "Telegram webhook configured: $WebhookUrl"
