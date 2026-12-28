import asyncio
from aiogram import Dispatcher, F, Router
from aiogram.filters import CommandStart
from aiogram.types import Message
from google import genai

from app.config import Settings


def build_ai_dispatcher(bot_record: dict, settings: Settings) -> Dispatcher:
    title = bot_record["title"]
    user_api_key = (bot_record.get("ai_api_key") or "").strip()
    api_key = user_api_key or settings.default_gemini_api_key

    dp = Dispatcher()
    router = Router()

    @router.message(CommandStart())
    async def cmd_start(message: Message) -> None:
        await message.answer(
            f"🤖 <b>{title}</b> AI yordamchisiga xush kelibsiz!\n\n"
            "Menga istalgan savolingizni yozib yuboring."
        )

    @router.message(F.text)
    async def handle_question(message: Message) -> None:
        if not api_key:
            await message.answer(
                "⚠️ Gemini API kaliti sozlanmagan.\n"
                "Bot egasi asosiy Bot Builder orqali kalit qo'shishi kerak."
            )
            return

        wait_msg = await message.answer("⏳ O'ylayapman...")
        try:
            def _ask() -> str:
                client = genai.Client(api_key=api_key)
                response = client.models.generate_content(
                    model=settings.gemini_model,
                    contents=message.text,
                )
                return response.text or "Javob olinmadi."

            answer = await asyncio.to_thread(_ask)
            # Telegram xabar limiti 4096 belgi
            if len(answer) > 4000:
                for i in range(0, len(answer), 4000):
                    await message.answer(answer[i : i + 4000])
                await wait_msg.delete()
            else:
                await wait_msg.edit_text(answer)
        except Exception as exc:
            await wait_msg.edit_text(f"❌ Xatolik yuz berdi: {exc}")

    dp.include_router(router)
    return dp
