import { NextRequest, NextResponse } from "next/server";
import { adminSupabase } from "@/lib/supabase";

async function reply(chatId: number, text: string) {
  const token = process.env.TELEGRAM_BOT_TOKEN;
  if (!token) return;
  await fetch(`https://api.telegram.org/bot${token}/sendMessage`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ chat_id: chatId, text }),
  });
}

export async function POST(request: NextRequest) {
  const secret = process.env.TELEGRAM_WEBHOOK_SECRET;
  if (!secret || request.headers.get("x-telegram-bot-api-secret-token") !== secret) {
    return NextResponse.json({ error: "unauthorized" }, { status: 401 });
  }
  const update = await request.json();
  const message = update?.message;
  const chatId = Number(message?.chat?.id);
  const text = String(message?.text ?? "").trim();
  if (!chatId || !text) return NextResponse.json({ ok: true });
  const command = text.split(/\s+/)[0].toLowerCase().split("@")[0];
  const allowed = (process.env.TELEGRAM_OWNER_IDS ?? "").split(",").map((id) => id.trim()).filter(Boolean).includes(String(chatId));
  if (command === "/whoami") {
    await reply(chatId, `Telegram ID kamu: ${chatId}`);
  } else if (!allowed) {
    await reply(chatId, "Akun ini belum terhubung sebagai user Zazouim.");
  } else if (command === "/start" || command === "/help") {
    await reply(chatId, "Zazouim cloud aktif.\n/status\n/projects\n/doctor");
  } else if (command === "/status") {
    const supabase = adminSupabase();
    let projectLine = "Database belum dikonfigurasi.";
    if (supabase) {
      const { count } = await supabase.from("projects").select("id", { count: "exact", head: true });
      projectLine = `Project terdaftar: ${count ?? 0}`;
    }
    await reply(chatId, `Zazouim online.\n${projectLine}`);
  } else if (command === "/projects") {
    const supabase = adminSupabase();
    if (!supabase) await reply(chatId, "Database cloud belum dikonfigurasi.");
    else {
      const { data } = await supabase.from("projects").select("title,current_step,status").order("updated_at", { ascending: false }).limit(10);
      await reply(chatId, data?.length ? data.map((project) => `${project.title}\n${project.current_step} · ${project.status}`).join("\n\n") : "Belum ada project.");
    }
  } else if (command === "/doctor") {
    await reply(chatId, `Web: online\nDatabase: ${process.env.SUPABASE_URL ? "configured" : "not configured"}\nWorker: dipasang pada tahap berikutnya`);
  } else {
    await reply(chatId, "Command belum tersedia. Pakai /help.");
  }
  return NextResponse.json({ ok: true });
}
