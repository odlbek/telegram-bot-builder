import asyncio
import logging
from dataclasses import dataclass
from typing import Optional

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand, Update

from app.config import Settings
from app.db import Database
from app.templates.ai_bot import build_ai_dispatcher
from app.templates.movie_bot import build_movie_dispatcher
from app.templates.music_bot import build_music_dispatcher
from app.templates.shop_bot import build_shop_dispatcher

logger = logging.getLogger(__name__)


@dataclass
class RunningBot:
    bot_id: int
    bot: Bot
    dp: Dispatcher
    task: Optional[asyncio.Task] = None


class BotManager:
    def __init__(self, db: Database, settings: Settings) -> None:
        self.db = db
        self.settings = settings
        self.running: dict[int, RunningBot] = {}

    def _build_dispatcher(self, record: dict) -> Dispatcher:
        bot_type = record["bot_type"]
        if bot_type == "shop":
            return build_shop_dispatcher(record, self.db)
        if bot_type == "movie":
            return build_movie_dispatcher(record, self.db)
        if bot_type == "music":
            return build_music_dispatcher(record, self.db, self.settings.webhook_base_url)
        if bot_type == "ai":
            return build_ai_dispatcher(record, self.settings)
        raise ValueError(f"Noma'lum bot turi: {bot_type}")

    async def _configure_bot_profile(self, bot: Bot, record: dict) -> None:
        bot_type = record["bot_type"]
        profiles = {
            "shop": (
                "🛍 Katalog, savatcha va buyurtmalarni bir zumda qabul qiling.\n\n"
                "• Mahsulotlar va narxlar\n• Tezkor buyurtma\n• /admin panel\n\nBoshlash — /start",
                "🛍 Savdo bot — katalog, savatcha va buyurtmalar.",
            ),
            "movie": (
                "🎬 Kino kodini yuboring — kino darhol keladi.\n\n"
                "• Kod yoki nom bo'yicha qidirish\n• Video va fayl (.mkv/.mp4) kinolar\n• Top va yangi kinolar\n\nBoshlash — /start",
                "🎬 Kino bot — kod yoki nom bo'yicha kinolar.",
            ),
            "music": (
                "🎵 Qo'shiqlarni bir necha soniyada toping va tinglang.\n\n"
                "• Qo'shiq nomi bilan qidirish\n• Zamonaviy Music Mini App\n• Guruhlarda ham ishlaydi\n\nBoshlash — /start",
                "🎵 Musiqa bot — qidiruv va Music Mini App.",
            ),
            "ai": (
                "🤖 Aquilli AI yordamchi — istalgan savolingizga darhol javob!\n\n"
                "• Kod, tarjima, g'oya va maslahat\n• 24/7 tezkor javob\n\nBoshlash — /start",
                "🤖 AI Yordamchi bot — savollarga darhol javob.",
            ),
        }
        desc, short_desc = profiles.get(
            bot_type,
            ("✨ Zamonaviy Telegram bot.\n\nBoshlash — /start", "Zamonaviy Telegram bot."),
        )
        try:
            await bot.set_my_description(desc)
            await bot.set_my_short_description(short_desc)
            await bot.set_my_commands(
                [
                    BotCommand(command="start", description="Boshlash / Main menu"),
                    BotCommand(command="admin", description="Admin panel"),
                ]
            )
        except Exception as exc:
            logger.warning("Bot profile sozlanmadi (@%s): %s", record.get("bot_username"), exc)

    async def start_bot(self, record: dict) -> None:
        bot_id = record["id"]
        if bot_id in self.running:
            await self.stop_bot(bot_id)

        bot = Bot(
            token=record["bot_token"],
            default=DefaultBotProperties(parse_mode=ParseMode.HTML),
        )
        dp = self._build_dispatcher(record)
        await self._configure_bot_profile(bot, record)

        if self.settings.run_mode == "polling":
            await bot.delete_webhook(drop_pending_updates=False)
            task = asyncio.create_task(
                self._poll_loop(bot_id, bot, dp), name=f"bot-poll-{bot_id}"
            )
            self.running[bot_id] = RunningBot(bot_id=bot_id, bot=bot, dp=dp, task=task)
            logger.info("Polling ishga tushdi: @%s (id=%s)", record["bot_username"], bot_id)
        else:
            webhook_url = f"{self.settings.webhook_base_url}/webhook/bot/{bot_id}"
            await bot.set_webhook(
                url=webhook_url,
                secret_token=self.settings.webhook_secret,
                drop_pending_updates=False,
            )
            self.running[bot_id] = RunningBot(bot_id=bot_id, bot=bot, dp=dp, task=None)
            logger.info("Webhook o'rnatildi: %s", webhook_url)

    async def _poll_loop(self, bot_id: int, bot: Bot, dp: Dispatcher) -> None:
        try:
            await dp.start_polling(bot, handle_signals=False)
        except asyncio.CancelledError:
            pass
        except Exception as exc:
            logger.exception("Bot id=%s polling xatosi: %s", bot_id, exc)
        finally:
            await bot.session.close()

    async def stop_bot(self, bot_id: int) -> None:
        entry = self.running.pop(bot_id, None)
        if not entry:
            return

        if entry.task:
            entry.task.cancel()
            try:
                await entry.task
            except asyncio.CancelledError:
                pass
        else:
            try:
                await entry.bot.delete_webhook()
            except Exception:
                pass
            await entry.bot.session.close()

        logger.info("Bot to'xtatildi: id=%s", bot_id)

    async def start_all_active(self) -> None:
        bots = await self.db.list_active_bots()
        for record in bots:
            try:
                await self.start_bot(record)
            except Exception as exc:
                logger.exception(
                    "Bot @%s ishga tushmadi: %s", record["bot_username"], exc
                )

    async def stop_all(self) -> None:
        for bot_id in list(self.running.keys()):
            await self.stop_bot(bot_id)

    async def feed_webhook_update(self, bot_id: int, payload: dict) -> bool:
        entry = self.running.get(bot_id)
        if not entry:
            return False
        update = Update.model_validate(payload)
        await entry.dp.feed_update(entry.bot, update)
        return True
