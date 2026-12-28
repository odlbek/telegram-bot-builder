# Telegram Bot Builder (Vercel + Turso)

Kompyuterga Python o'rnatmasdan, **Vercel** (bepul hosting) va **Turso** (bepul bulutli SQLite) orqali **24/7** ishlaydigan **Telegram Bot Yasaydigan Bot**.

## 4 ta tayyor shablon
1. **Savdo bot** — katalog, mahsulot qo'shish/o'chirish (`/admin`), savatcha, buyurtma yuborish.
2. **Kino bot** — kod bo'yicha kino qidirish, `/admin` orqali kino qo'shish.
3. **Musiqa bot** — nom/ijrochi bo'yicha qidirish, `/admin` orqali MP3 qo'shish.
4. **AI yordamchi bot** — Gemini API bilan savol-javob (o'z API kaliti yoki umumiy kalit).

---

## Vercel + Turso da ishga tushirish (qadamma-qadam)

### 1. Turso'da baza yaratish
1. Turso profilingizga kiring → **Create Database** bosing (nomi masalan: `bot-builder`).
2. Olingan 2 ta ma'lumotni saqlab qo'ying:
   - **`TURSO_DATABASE_URL`** (`libsql://...turso.io`)
   - **`TURSO_AUTH_TOKEN`** (Create Token bosib olasiz)

### 2. Loyihani GitHub'ga yuklash
1. GitHub'da yangi repository yarating (masalan: `telegram-bot-builder`).
2. `C:\Users\User\.gemini\antigravity\scratch\telegram-bot-builder` ichidagi fayllarni yuklang.
   *(**MUHIM:** `.env` faylini GitHub'ga yuklamang!)*

### 3. Vercel'ga deploy qilish
1. Vercel profilingizga kiring → **Add New Project** → GitHub repo'ni tanlang.
2. **Environment Variables** bo'limiga quyidagilarni qo'shing:
   - `BUILDER_BOT_TOKEN` = `@BotFather` dan olgan asosiy bot tokeningiz
   - `RUN_MODE` = `webhook`
   - `WEBHOOK_SECRET` = istalgan maxfiy so'z (masalan: `mening_maxfiy_sozim_123`)
   - `TURSO_DATABASE_URL` = Turso URL
   - `TURSO_AUTH_TOKEN` = Turso Token
   - `DEFAULT_GEMINI_API_KEY` = *(ixtiyoriy)* Gemini API kaliti
3. **Deploy** tugmasini bosing.

### 4. Webhook'ni yoqish (1 marta)
Deploy tugagach, Vercel sizga domen beradi (masalan: `https://sizning-loyiha.vercel.app`).
Brauzerda shu manzilni bir marta oching:
```text
https://sizning-loyiha.vercel.app/setup-webhook
```
`{"ok": true, "bot": "@sizning_botingiz", ...}` chiqsa — **TAYYOR!** 🎉
Endi Telegram'da asosiy botingizga **`/start`** bosib, yangi botlar yarataverishingiz mumkin.
