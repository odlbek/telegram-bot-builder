from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import Update
from fastapi import FastAPI, Header, HTTPException, Request

from app.builder_bot import build_builder_dispatcher
from app.config import get_settings
from app.db import Database
from app.manager import BotManager

app = FastAPI(title="Telegram Bot Builder (Vercel + Turso)")

_initialized = False


def _get_runtime():
    settings = get_settings()
    db = Database(
        db_path=settings.database_path,
        turso_url=settings.turso_database_url,
        turso_auth_token=settings.turso_auth_token,
    )
    manager = BotManager(db, settings)
    return settings, db, manager


async def _ensure_init(db: Database) -> None:
    global _initialized
    if not _initialized:
        await db.init()
        _initialized = True


@app.get("/")
@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "mode": "vercel-serverless"}


@app.get("/setup-webhook")
async def setup_webhook() -> dict:
    """Asosiy Builder bot webhookini bir marta bosish bilan o'rnatadi."""
    settings, db, _ = _get_runtime()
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
        me = await bot.get_me()
    finally:
        await bot.session.close()
    return {"ok": True, "bot": f"@{me.username}", "webhook_url": builder_url}


@app.post("/webhook/builder")
async def webhook_builder(
    request: Request,
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
) -> dict:
    settings, db, manager = _get_runtime()
    if x_telegram_bot_api_secret_token != settings.webhook_secret:
        raise HTTPException(status_code=403, detail="Invalid secret token")

    await _ensure_init(db)
    payload = await request.json()
    update = Update.model_validate(payload)

    bot = Bot(
        token=settings.builder_bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = build_builder_dispatcher(db, manager)
    try:
        await dp.feed_update(bot, update)
    finally:
        await bot.session.close()
    return {"ok": True}


@app.post("/webhook/bot/{bot_id}")
async def webhook_user_bot(
    bot_id: int,
    request: Request,
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
) -> dict:
    settings, db, manager = _get_runtime()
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
    dp = manager._build_dispatcher(record)
    try:
        await dp.feed_update(bot, update)
    finally:
        await bot.session.close()
    return {"ok": True}
