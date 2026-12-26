import { NextResponse } from "next/server";

export async function GET() {
  return NextResponse.json({
    service: "zazouim-cloud",
    status: "online",
    database: Boolean(process.env.SUPABASE_URL && process.env.SUPABASE_SERVICE_ROLE_KEY) ? "configured" : "not-configured",
    telegram: Boolean(process.env.TELEGRAM_BOT_TOKEN && process.env.TELEGRAM_WEBHOOK_SECRET) ? "configured" : "not-configured",
    timestamp: new Date().toISOString(),
  });
}
