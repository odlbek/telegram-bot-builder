import asyncio
import logging
from contextlib import asynccontextmanager

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import Update
from fastapi import FastAPI, Header, HTTPException, Request
import uvicorn

from app.builder_bot import build_builder_dispatcher
from app.config import get_settings
from app.db import Database
from app.manager import BotManager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


async def run_polling() -> None:
    settings = get_settings()
    db = Database(settings.database_path)
    await db.init()

    manager = BotManager(db, settings)
    builder_bot = Bot(
        token=settings.builder_bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    builder_dp = build_builder_dispatcher(db, manager)

    await builder_bot.delete_webhook(drop_pending_updates=False)
    await manager.start_all_active()

    logger.info("Bot Builder POLLING rejimida ishga tushdi.")
    try:
        await builder_dp.start_polling(builder_bot)
    finally:
        await manager.stop_all()
        await builder_bot.session.close()


def create_webhook_app() -> FastAPI:
    settings = get_settings()
    if not settings.webhook_base_url:
        raise ValueError("RUN_MODE=webhook bo'lganda WEBHOOK_BASE_URL ko'rsatilishi shart.")

    db = Database(settings.database_path)
    manager = BotManager(db, settings)
    builder_bot = Bot(
        token=settings.builder_bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    builder_dp = build_builder_dispatcher(db, manager)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        await db.init()
        builder_url = f"{settings.webhook_base_url}/webhook/builder"
        await builder_bot.set_webhook(
            url=builder_url,
            secret_token=settings.webhook_secret,
            drop_pending_updates=False,
        )
        await manager.start_all_active()
        logger.info("Bot Builder WEBHOOK rejimida ishga tushdi: %s", builder_url)
        try:
            yield
        finally:
            await manager.stop_all()
            await builder_bot.delete_webhook()
            await builder_bot.session.close()

    app = FastAPI(title="Telegram Bot Builder", lifespan=lifespan)

    @app.get("/health")
    async def health() -> dict:
        return {"status": "ok", "running_bots": len(manager.running)}

    @app.post("/webhook/builder")
    async def webhook_builder(
        request: Request,
        x_telegram_bot_api_secret_token: str | None = Header(default=None),
    ) -> dict:
        if x_telegram_bot_api_secret_token != settings.webhook_secret:
            raise HTTPException(status_code=403, detail="Invalid secret token")
        payload = await request.json()
        update = Update.model_validate(payload)
        await builder_dp.feed_update(builder_bot, update)
        return {"ok": True}

    @app.post("/webhook/bot/{bot_id}")
    async def webhook_user_bot(
        bot_id: int,
        request: Request,
        x_telegram_bot_api_secret_token: str | None = Header(default=None),
    ) -> dict:
        if x_telegram_bot_api_secret_token != settings.webhook_secret:
            raise HTTPException(status_code=403, detail="Invalid secret token")
        payload = await request.json()
        found = await manager.feed_webhook_update(bot_id, payload)
        if not found:
            raise HTTPException(status_code=404, detail="Bot not running")
        return {"ok": True}

    return app


if __name__ == "__main__":
    cfg = get_settings()
    if cfg.run_mode == "polling":
        asyncio.run(run_polling())
    else:
        uvicorn.run(
            create_webhook_app(),
            host=cfg.webhook_host,
            port=cfg.webhook_port,
        )
