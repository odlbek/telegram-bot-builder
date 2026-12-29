from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand, Update
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import HTMLResponse

from app.builder_bot import build_builder_dispatcher
from app.config import get_settings
from app.db import Database
from app.manager import BotManager

app = FastAPI(title="Telegram Bot Builder (Vercel + Turso)")

_initialized = False
_runtime_cache = None


def _get_runtime():
    global _runtime_cache
    if _runtime_cache is None:
        settings = get_settings()
        db = Database(
            db_path=settings.database_path,
            turso_url=settings.turso_database_url,
            turso_auth_token=settings.turso_auth_token,
        )
        manager = BotManager(db, settings)
        builder_dp = build_builder_dispatcher(db, manager)
        _runtime_cache = (settings, db, manager, builder_dp)
    return _runtime_cache


async def _ensure_init(db: Database) -> None:
    global _initialized
    if not _initialized:
        await db.init()
        _initialized = True


@app.get("/")
@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "mode": "vercel-serverless"}


@app.get("/webapp", response_class=HTMLResponse)
async def webapp_page() -> str:
    return """<!DOCTYPE html>
<html lang="uz">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Soluvine Bot Builder</title>
  <script src="https://telegram.org/js/telegram-web-app.js"></script>
  <style>
    :root {
      --bg: var(--tg-theme-bg-color, #0f172a);
      --card: var(--tg-theme-secondary-bg-color, #1e293b);
      --text: var(--tg-theme-text-color, #f8fafc);
      --hint: var(--tg-theme-hint-color, #94a3b8);
      --btn: var(--tg-theme-button-color, #3b82f6);
      --btn-text: var(--tg-theme-button-text-color, #ffffff);
    }
    * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }
    body { background: var(--bg); color: var(--text); padding: 16px; }
    .header { text-align: center; margin-bottom: 20px; }
    .header h1 { font-size: 22px; margin-bottom: 6px; }
    .header p { font-size: 14px; color: var(--hint); }
    .grid { display: grid; grid-template-columns: 1fr; gap: 12px; }
    .card {
      background: var(--card); border-radius: 14px; padding: 14px 16px;
      display: flex; align-items: center; gap: 12px;
      border: 1px solid rgba(255,255,255,0.06);
    }
    .icon { font-size: 28px; }
    .info h3 { font-size: 16px; margin-bottom: 4px; }
    .info p { font-size: 13px; color: var(--hint); line-height: 1.4; }
    .btn {
      margin-top: 20px; width: 100%; padding: 14px; border: none; border-radius: 12px;
      background: var(--btn); color: var(--btn-text); font-size: 15px; font-weight: 600; cursor: pointer;
    }
  </style>
</head>
<body>
  <div class="header">
    <h1>🚀 Soluvine Bot Builder</h1>
    <p>Kod yozmasdan 1 daqiqada Telegram bot yarating</p>
  </div>
  <div class="grid">
    <div class="card">
      <div class="icon">🛍</div>
      <div class="info">
        <h3>Savdo bot</h3>
        <p>Katalog, savatcha, buyurtmalarni adminga yuborish va /admin panel.</p>
      </div>
    </div>
    <div class="card">
      <div class="icon">🎬</div>
      <div class="info">
        <h3>Kino bot</h3>
        <p>Kod orqali tezkor kino qidiruv va /admin orqali video yuklash.</p>
      </div>
    </div>
    <div class="card">
      <div class="icon">🎵</div>
      <div class="info">
        <h3>Musiqa bot</h3>
        <p>Qo'shiq va ijrochi bo'yicha qidiruv, MP3 yuklash.</p>
      </div>
    </div>
    <div class="card">
      <div class="icon">🤖</div>
      <div class="info">
        <h3>AI Yordamchi bot</h3>
        <p>Gemini sun'iy intellekt bilan savol-javob (o'z API kalitingiz bilan).</p>
      </div>
    </div>
  </div>
  <button class="btn" onclick="Telegram.WebApp.close()">Botga qaytish</button>
  <script>
    if (window.Telegram && Telegram.WebApp) {
      Telegram.WebApp.ready();
      Telegram.WebApp.expand();
    }
  </script>
</body>
</html>"""


@app.get("/setup-webhook")
async def setup_webhook() -> dict:
    """Asosiy Builder bot webhookini bir marta bosish bilan o'rnatadi."""
    settings, db, _, _ = _get_runtime()
    await _ensure_init(db)
    if not settings.webhook_base_url:
        raise HTTPException(status_code=400, detail="WEBHOOK_BASE_URL topilmadi.")
    builder_url = f"{settings.webhook_base_url}/webhook/builder"
    bot = Bot(
        token=settings.builder_bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    try:
        await bot.set_webhook(
            url=builder_url,
            secret_token=settings.webhook_secret,
            drop_pending_updates=False,
        )
        await bot.set_my_commands(
            [
                BotCommand(command="start", description="Bosh menyu / Main menu"),
                BotCommand(command="new", description="Yangi bot yaratish / New bot"),
                BotCommand(command="mybots", description="Mening botlarim / My bots"),
                BotCommand(command="lang", description="Til / Language / Язык"),
                BotCommand(command="help", description="Yordam / Help / Помощь"),
            ]
        )
        me = await bot.get_me()
    finally:
        await bot.session.close()
    return {"ok": True, "bot": f"@{me.username}", "webhook_url": builder_url}


@app.post("/webhook/builder")
async def webhook_builder(
    request: Request,
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
) -> dict:
    settings, db, _, builder_dp = _get_runtime()
    if x_telegram_bot_api_secret_token != settings.webhook_secret:
        raise HTTPException(status_code=403, detail="Invalid secret token")

    await _ensure_init(db)
    payload = await request.json()
    update = Update.model_validate(payload)

    bot = Bot(
        token=settings.builder_bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    try:
        await builder_dp.feed_update(bot, update)
    finally:
        await bot.session.close()
    return {"ok": True}


_user_dps: dict[int, object] = {}


@app.post("/webhook/bot/{bot_id}")
async def webhook_user_bot(
    bot_id: int,
    request: Request,
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
) -> dict:
    settings, db, manager, _ = _get_runtime()
    if x_telegram_bot_api_secret_token != settings.webhook_secret:
        raise HTTPException(status_code=403, detail="Invalid secret token")

    await _ensure_init(db)
    record = await db.get_bot(bot_id)
    if not record or not record.get("is_active"):
        return {"ok": False, "detail": "Bot inactive or not found"}

    payload = await request.json()
    update = Update.model_validate(payload)
    bot = Bot(
        token=record["bot_token"],
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = _user_dps.get(bot_id)
    if dp is None:
        dp = manager._build_dispatcher(record)
        _user_dps[bot_id] = dp
    try:
        await dp.feed_update(bot, update)
    finally:
        await bot.session.close()
    return {"ok": True}
