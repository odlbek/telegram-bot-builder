from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)


class ReplyState(StatesGroup):
    text = State()


def build_feedback_dispatcher(bot_record: dict) -> Dispatcher:
    owner_id = bot_record["owner_id"]
    title = bot_record["title"]

    dp = Dispatcher()
    router = Router()

    @router.message(CommandStart())
    async def cmd_start(message: Message, state: FSMContext) -> None:
        await state.clear()
        await message.answer(
            f"💬 <b>{title}</b> — anonim savol va aloqa botiga xush kelibsiz!\n\n"
            "✍️ Istalgan savol, taklif yoki xabaringizni shu yerga yozib yuboring.\n"
            "📩 Xabaringiz bot egasiga yetkaziladi va tez orada javob olasiz!"
        )

    @router.message(Command("admin"))
    async def cmd_admin(message: Message) -> None:
        if message.from_user.id != owner_id:
            await message.answer("Bu bo'lim faqat bot egasi uchun.")
            return
        await message.answer(
            f"⚙️ <b>{title} — Admin panel</b>\n\n"
            "📩 Foydalanuvchilardan kelgan barcha anonim xabarlar shu yerga tushadi.\n"
            "Javob berish uchun xabar ostidagi <b>↩️ Javob berish</b> tugmasini bosing."
        )

    @router.callback_query(F.data.startswith("fb:reply:"))
    async def cb_reply_start(call: CallbackQuery, state: FSMContext) -> None:
        if call.from_user.id != owner_id:
            await call.answer("Ruxsat yo'q", show_alert=True)
            return
        target_id = int(call.data.split(":")[2])
        await state.update_data(reply_target=target_id)
        await state.set_state(ReplyState.text)
        await call.message.answer("✍️ Javobingizni yozib yuboring:")
        await call.answer()

    @router.message(ReplyState.text, F.text)
    async def send_reply(message: Message, state: FSMContext, bot: Bot) -> None:
        if message.from_user.id != owner_id:
            await state.clear()
            return
        data = await state.get_data()
        target_id = data.get("reply_target")
        await state.clear()
        if not target_id:
            return
        try:
            await bot.send_message(
                target_id,
                f"📩 <b>Bot egasidan javob:</b>\n\n{message.text}",
            )
            await message.answer("✅ Javobingiz yuborildi!")
        except Exception as exc:
            await message.answer(f"❌ Javob yuborilmadi: {exc}")

    @router.message(F.text)
    async def receive_feedback(message: Message, bot: Bot) -> None:
        if message.from_user.id == owner_id:
            await message.answer(
                "💡 Bu sizning anonim xabarlar qabul qiluvchi botingiz.\n"
                "Javob berish uchun kelgan xabar ostidagi <b>↩️ Javob berish</b> tugmasini bosing."
            )
            return

        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="↩️ Javob berish",
                        callback_data=f"fb:reply:{message.from_user.id}",
                    )
                ]
            ]
        )
        try:
            await bot.send_message(
                owner_id,
                f"📩 <b>Yangi anonim xabar!</b>\n\n{message.text}",
                reply_markup=kb,
            )
            await message.answer("✅ Xabaringiz yuborildi! Tez orada javob olasiz.")
        except Exception:
            await message.answer("❌ Hozircha xabar yuborib bo'lmadi.")

    dp.include_router(router)
    return dp
