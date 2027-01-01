import asyncio
from aiogram import Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message
from google import genai

from app.config import Settings


def build_ai_dispatcher(bot_record: dict, settings: Settings) -> Dispatcher:
    owner_id = bot_record["owner_id"]
    title = bot_record["title"]
    user_api_key = (bot_record.get("ai_api_key") or "").strip()
    api_key = user_api_key or settings.default_gemini_api_key

    dp = Dispatcher()
    router = Router()

    @router.message(CommandStart())
    async def cmd_start(message: Message) -> None:
        await message.answer(
            f"✨ <b>Assalomu alaykum!</b>\n"
            f"🤖 <b>{title}</b> — sizning aqlli AI yordamchingiz!\n\n"
            f"💡 Menga istalgan savolingizni yozing: kod, tarjima, g'oya, matn yoki maslahat.\n"
            f"⚡ Darhol javob beraman!"
        )

    @router.message(Command("admin"))
    async def cmd_admin(message: Message) -> None:
        if message.from_user.id != owner_id:
            await message.answer("Bu bo'lim faqat bot egasi uchun.")
            return
        key_status = "✅ O'rnatilgan" if api_key else "❌ O'rnatilmagan"
        await message.answer(
            f"⚙️ <b>{title} — Admin panel</b>\n\n"
            f"🤖 Model: <code>{settings.gemini_model}</code>\n"
            f"🔑 Gemini API: {key_status}\n\n"
            "API kalitni almashtirish uchun asosiy <b>Bot Builder</b> dagi "
            "<i>Mening botlarim</i> bo'limidan foydalaning."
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
